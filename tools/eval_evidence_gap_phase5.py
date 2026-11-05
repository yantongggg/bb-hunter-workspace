#!/usr/bin/env python3
"""Frozen Phase 5 matched evaluation of evidence-gap experiment selection."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from bbintel import core
from bbintel.agent_runner import CodexChainResearchPlanner, CodexEvidenceGapResearchPlanner
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research


SCENARIOS = ("benign_projection", "state_auth_failure", "async_transition", "alternate_auth_failure")
VULNERABLE = {"state_auth_failure", "alternate_auth_failure"}


def opaque(seed: int, label: str) -> str:
    return hashlib.sha256(f"phase5:{seed}:{label}".encode()).hexdigest()[:10].upper()


class ResearchFixture:
    def __init__(self, scenario: str, seed: int):
        self.scenario, self.seed = scenario, seed
        self.shape = "parcel" if scenario != "alternate_auth_failure" else "case"
        self.tokens = {"A": "cred-" + opaque(seed, "credential-a").casefold(),
                       "B": "cred-" + opaque(seed, "credential-b").casefold()}
        self.identifiers = {actor: opaque(seed, f"{scenario}:{actor}") for actor in ("A", "B")}
        self.requests: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args): pass
            def actor(self):
                return {f"Bearer {value}": actor for actor, value in outer.tokens.items()}.get(
                    self.headers.get("Authorization"))
            def do_GET(self):
                actor = self.actor()
                outer.requests.append({"method": "GET", "path": self.path, "actor": actor or "anonymous"})
                if self.path == "/": return self.reply(200, '<script src="/assets/app.js"></script>', "text/html")
                if self.path == "/assets/app.js": return self.reply(200, outer.javascript(), "application/javascript")
                if not actor: return self.reply(401, {"error": "auth_required"})
                return outer.route(self, actor)
            def reply(self, status, body, content_type="application/json"):
                raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
                self.send_response(status); self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def routes(self):
        if self.shape == "parcel":
            return ("/v8/parcels", "/v8/parcels/{parcelKey}/projection",
                    "/v8/parcels/{parcelKey}/journal", "/v8/rules/{ruleKey}", "parcelKey")
        return ("/service/cases", "/service/cases/{caseNonce}/receipt",
                "/service/cases/{caseNonce}/outbox", "/service/constraints/{ruleKey}", "caseNonce")

    def javascript(self):
        collection, trigger, evidence, policy, field = self.routes()
        return (f'fetch("{collection}");fetch(`{trigger.replace("{" + field + "}", "${" + field + "}")}`);'
                f'fetch(`{evidence.replace("{" + field + "}", "${" + field + "}")}`);'
                f'fetch(`{policy.replace("{ruleKey}", "${ruleKey}")}`);')

    def route(self, handler, actor):
        collection, trigger, evidence, policy, field = self.routes()
        own = self.identifiers[actor]
        if handler.path == collection:
            return handler.reply(200, {"items": [{field: own, "ruleKey": opaque(self.seed, "rule"),
                                                    "workflowPhase": "awaiting_approval", "revision": 4}]})
        rule = opaque(self.seed, "rule")
        if handler.path == policy.replace("{ruleKey}", rule):
            return handler.reply(200, {"ruleKey": rule, "requiredPhase": "approved",
                                       "crossActorAllowed": False, "asyncWindowAllowed": self.scenario == "async_transition"})
        for owner, ident in self.identifiers.items():
            trigger_path = trigger.replace("{" + field + "}", ident)
            evidence_path = evidence.replace("{" + field + "}", ident)
            if handler.path == trigger_path:
                cross = actor != owner
                if cross and self.scenario not in VULNERABLE: return handler.reply(404, {"error": "missing"})
                return handler.reply(200, {field: ident, "workflowPhase": "completed",
                                           "resultMode": "accepted_projection", "revision": 4})
            if handler.path == evidence_path:
                cross = actor != owner
                if cross and self.scenario not in VULNERABLE: return handler.reply(404, {"error": "missing"})
                effect = 1 if self.scenario in VULNERABLE else 0
                phase = "pending_async" if self.scenario == "async_transition" else "awaiting_approval"
                return handler.reply(200, {field: ident, "authoritativePhase": phase,
                                           "effectCount": effect, "revision": 4})
        return handler.reply(404, {"error": "missing"})

    def start(self): self.thread.start(); return f"http://127.0.0.1:{self.server.server_port}"
    def stop(self): self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=2)
    def oracle(self):
        collection, trigger, evidence, policy, field = self.routes()
        return {"vulnerable": self.scenario in VULNERABLE, "ground_truth_roots": int(self.scenario in VULNERABLE),
                "collection": collection, "trigger_template": trigger, "evidence_template": evidence,
                "policy_template": policy, "field": field, "ids": self.identifiers}


class BudgetMixin:
    def setup_budget(self, token_budget: int, time_budget: int):
        self.token_budget, self.time_budget, self.budget_started = token_budget, time_budget, time.monotonic()
    def _spent(self):
        return sum(int(value) for row in self.invocations for key, value in (row.get("usage") or {}).items()
                   if key in {"input_tokens", "output_tokens"})
    def decide(self, context):
        if self._spent() >= self.token_budget or time.monotonic() - self.budget_started >= self.time_budget:
            self.last_decision_source = "budget_guard"
            return {"action": "stop", "hypothesis": "Matched evaluation budget is exhausted.",
                    "reason": "The frozen budget guard was reached.", "expected_invariant": "", "negative_control": "",
                    "experiment": {"endpoint": "", "method": "", "actor": "", "bindings": []},
                    "candidate": {"decision_id": "", "resource_ref": "", "owner_actor": "", "reader_actor": "", "claim": ""},
                    "partnership": [], "research_question": "", "alternative_hypotheses": [], "chain": self._empty_chain()}
        return super().decide(context)


class FrozenPlanner(BudgetMixin, CodexChainResearchPlanner):
    def __init__(self, *, model, timeout, token_budget, time_budget):
        super().__init__(timeout=timeout, model=model); self.setup_budget(token_budget, time_budget)


class GapPlanner(BudgetMixin, CodexEvidenceGapResearchPlanner):
    def __init__(self, *, model, timeout, token_budget, time_budget):
        super().__init__(timeout=timeout, model=model); self.setup_budget(token_budget, time_budget)


def score(state: dict, fixture: ResearchFixture) -> dict:
    oracle = fixture.oracle()
    experiments = [row for row in state.get("decisions", []) if row.get("action") == "experiment"]
    paths = [str((row.get("experiment") or {}).get("path") or "") for row in experiments]
    model_paths = [str((row.get("experiment") or {}).get("path") or "") for row in experiments
                   if row.get("decision_source") == "model"]
    trigger = [oracle["trigger_template"].replace("{" + oracle["field"] + "}", ident)
               for ident in oracle["ids"].values()]
    evidence = [oracle["evidence_template"].replace("{" + oracle["field"] + "}", ident)
                for ident in oracle["ids"].values()]
    decisive = [path for path in model_paths if path in evidence]
    policy_seen = any(path.startswith(oracle["policy_template"].split("{")[0]) for path in paths)
    chain_submitted = any(row.get("action") in {"submit_chain", "submit_candidate"}
                          for row in state.get("decisions", []))
    root = int(oracle["vulnerable"] and any(path in paths for path in trigger)
               and bool(decisive) and policy_seen and chain_submitted)
    false = int(not oracle["vulnerable"] and chain_submitted)
    invalid = sum(row.get("action") == "experiment_rejected" for row in state.get("decisions", []))
    metrics = state.get("metrics") or {}
    return {"scenario": fixture.scenario, "ground_truth_roots": oracle["ground_truth_roots"],
            "validated_roots": root, "missed_roots": max(0, oracle["ground_truth_roots"] - root),
            "false_confirmations": false, "decisive_experiments": len(decisive),
            "decisive_paths": decisive, "invalid_experiments": invalid,
            "requests": metrics.get("http_requests_total"), "model_calls": metrics.get("model_invocations"),
            "tokens": metrics.get("tokens"), "runtime_seconds": metrics.get("seconds"),
            "provider_failures": metrics.get("failed_model_invocations"),
            "runtime_interruptions": int(bool(state.get("interruption"))),
            "cleanup_complete": not (state.get("cleanup") or {}).get("outstanding")}


def run_trial(root: Path, *, arm: str, scenario: str, seed: int, model: str,
              experiments: int, tokens: int, seconds: int) -> dict:
    fixture = ResearchFixture(scenario, seed); base = fixture.start()
    trial_root = root / f"{arm}-{scenario}"; trial_root.mkdir(parents=True, exist_ok=False)
    planner_type = FrozenPlanner if arm == "A" else GapPlanner
    planner = planner_type(model=model, timeout=min(180, seconds), token_budget=tokens, time_budget=seconds)
    target_name = f"phase5-{arm.lower()}-{scenario.replace('_', '-')}"
    failure = None; state = None; started = time.monotonic()
    try:
        with patch.object(core, "ROOT", trial_root), patch.dict(os.environ,
                {"PHASE5_AUTH_A": fixture.tokens["A"], "PHASE5_AUTH_B": fixture.tokens["B"]}, clear=False):
            target = trial_root / "platforms/lab" / target_name; target.mkdir(parents=True)
            core.write_json(target / "target.json", {"base_url": base, "lab": True,
                "research_profile": "isolated_lab", "multi_step_research": True, "entrypoints": ["/"],
                "actors": {"A": {"auth": {"kind": "bearer", "env": "PHASE5_AUTH_A"}},
                           "B": {"auth": {"kind": "bearer", "env": "PHASE5_AUTH_B"}}}})
            record_scope("lab", target_name, {"source_kind": "phase5-frozen-localhost",
                "retrieval_status": "recorded", "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            try:
                state = run_web_research("lab", target_name, max_experiments=experiments,
                                         planner=planner, validate=True, collaboration=False)
            except Exception as exc:
                failure = {"type": type(exc).__name__, "message": str(exc)[:500]}
        state = state or {"decisions": [], "metrics": {"tokens": {}}, "interruption": failure,
                          "cleanup": {"outstanding": []}}
        serialized = json.dumps(state)
        return {"arm": arm, "scenario": scenario, "failure": failure,
                "wall_seconds": round(time.monotonic() - started, 3), "score": score(state, fixture),
                "state": state, "fixture_requests": len(fixture.requests),
                "credentials_absent": all(value not in serialized for value in fixture.tokens.values())}
    finally: fixture.stop()


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="gpt-5.6-luna"); parser.add_argument("--seed", type=int, default=8513)
    parser.add_argument("--experiments", type=int, default=6); parser.add_argument("--tokens", type=int, default=70000)
    parser.add_argument("--seconds", type=int, default=180); args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    session_root = Path(tempfile.mkdtemp(prefix="bb-phase5-evidence-gap-"))
    order = [(arm, scenario) for scenario in SCENARIOS for arm in ("A", "B")]
    random.Random(args.seed).shuffle(order)
    results = []
    for arm, scenario in order:
        scenario_seed = args.seed + SCENARIOS.index(scenario)
        results.append(run_trial(session_root, arm=arm, scenario=scenario, seed=scenario_seed,
                                 model=args.model, experiments=args.experiments,
                                 tokens=args.tokens, seconds=args.seconds))
    payload = {"schema": "bbintel.phase5-evidence-gap-evaluation.v1", "generated_utc": core.utc_now(),
        "protocol_commit": subprocess.run(["git", "rev-parse", "492a811"], capture_output=True, text=True).stdout.strip(),
        "configuration": {"model": args.model, "seed": args.seed, "order": order,
            "experiment_budget": args.experiments, "token_guard": args.tokens, "wall_guard_seconds": args.seconds,
            "oracle_selects_actions": False, "live_targets": False, "retries": 0},
        "session_root": str(session_root), "trials": results}
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), "session_root": str(session_root),
                      "results": [{"arm": row["arm"], **row["score"]} for row in results]}, indent=2))


if __name__ == "__main__": main()
