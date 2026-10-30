"""Evaluation-only admission limits; delegates every HTTP call to the original gate.

A model adapter without an enforceable total-token cap is rejected before inference.
Counting usage after generation is not a hard token limit.
"""
from __future__ import annotations
import signal
import time
from contextlib import contextmanager
from dataclasses import dataclass
from unittest.mock import patch

import libbb


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class Limits:
    http_requests: int = 40
    model_calls: int = 14
    tokens: int = 20000
    seconds: float = 60

    def __post_init__(self):
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 1
               for v in (self.http_requests, self.model_calls, self.tokens)):
            raise ValueError('Count budgets must be positive integers')
        if isinstance(self.seconds, bool) or not 0 < self.seconds <= 600:
            raise ValueError('Time budget must be in (0, 600]')


class Budget:
    def __init__(self, limits: Limits):
        self.limits = limits
        self.started = time.monotonic()
        self.http = 0
        self.calls = 0
        self.tokens = 0
        self.rejections = []

    def reject(self, reason):
        self.rejections.append(reason)
        raise BudgetExceeded(reason)

    def remaining(self):
        value = self.limits.seconds - (time.monotonic() - self.started)
        if value <= 0:
            self.reject('wall_time_cap')
        return value

    def snapshot(self):
        return {'limits': vars(self.limits), 'http_attempts_admitted': self.http,
                'model_calls_admitted': self.calls, 'tokens_observed': self.tokens,
                'elapsed_seconds': round(time.monotonic() - self.started, 4),
                'rejections': self.rejections}

    @contextmanager
    def transport(self):
        original = libbb.http_exchange
        def bounded(base, method, path, headers, body_obj, timeout, **kwargs):
            remaining = self.remaining()
            if self.http >= self.limits.http_requests:
                self.reject('http_request_cap')
            self.http += 1
            return original(base, method, path, headers, body_obj, min(timeout, remaining), **kwargs)
        def expire(_signum, _frame):
            self.reject('wall_time_cap')
        previous = signal.getsignal(signal.SIGALRM)
        old_timer = signal.getitimer(signal.ITIMER_REAL)
        if old_timer[0]:
            raise RuntimeError('Evaluation cannot replace an existing process timer')
        signal.signal(signal.SIGALRM, expire)
        signal.setitimer(signal.ITIMER_REAL, self.remaining())
        try:
            # Instrumentation delegates to the real transport; it never fabricates a response.
            with patch.object(libbb, 'http_exchange', bounded):
                yield
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)


class BoundedPlanner:
    def __init__(self, planner, budget):
        self.planner, self.budget = planner, budget
        self.decision_source = planner.decision_source

    @property
    def invocations(self): return self.planner.invocations

    def configure_isolation(self, **kwargs):
        self.planner.configure_isolation(**kwargs)

    def decide(self, context):
        remaining = self.budget.remaining()
        if self.decision_source == 'deterministic':
            return self.planner.decide(context)
        if self.budget.calls >= self.budget.limits.model_calls:
            self.budget.reject('model_call_cap')
        tokens = self.budget.limits.tokens - self.budget.tokens
        if tokens <= 0:
            self.budget.reject('token_cap')
        bounded = getattr(self.planner, 'decide_with_total_token_cap', None)
        if not callable(bounded):
            self.budget.reject('adapter_has_no_enforceable_total_token_cap')
        self.budget.calls += 1
        # The adapter must enforce both limits server-side/process-side, not estimate them.
        decision, usage = bounded(context, total_token_cap=tokens, timeout=remaining)
        if not isinstance(usage, int) or isinstance(usage, bool) or not 0 <= usage <= tokens:
            self.budget.reject('adapter_violated_token_contract')
        self.budget.tokens += usage
        return decision
