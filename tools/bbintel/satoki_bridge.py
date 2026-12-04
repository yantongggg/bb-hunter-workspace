"""Bounded SATOKI2 planning bridge; BB Hunter retains execution authority."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import signal
import shutil
import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .agent_runner import CodexFailure, classify_codex_failure
from .core import read_json, utc_now, write_json
from .experiment import ExperimentExecutor
from .generic_validation import IndependentComparisonValidator

PROPOSAL_SCHEMA = "satoki2.bb.experiment-proposal.v1"
RESULT_SCHEMA = "satoki2.bb.experiment-result.v1"
PLANNER_REQUEST_SCHEMA = "satoki2.bb.planner-request.v1"
PLANNER_RESPONSE_SCHEMA = "satoki2.bb.planner-response.v2"
SESSION_SCHEMA = "satoki2.bb.bridge-session.v1"
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
PROVENANCE = {"OBSERVED", "DOCUMENTED", "INFERRED", "ANALOGY", "UNKNOWN"}
_SENSITIVE_KEY_PARTS = {"token", "secret", "password", "cookie", "authorization",
                        "credential", "bearer"}
_PUBLIC_TOKEN_METADATA = {"tokens", "token_count", "input_tokens", "output_tokens",
                          "remaining_tokens", "max_planner_call_tokens",
                          "estimated_token_overhead"}


def _run_planner_command(command: list[str], *, payload: str, cwd: Path,
                         env: dict[str, str], timeout: int) -> subprocess.CompletedProcess[str]:
    process = subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, cwd=cwd, env=env, start_new_session=(os.name == "posix"))
    try:
        stdout, stderr = process.communicate(input=payload, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        if os.name == "posix":
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        else:
            process.terminate()
        try:
            stdout, stderr = process.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                process.kill()
            stdout, stderr = process.communicate()
        exc.stdout, exc.stderr = stdout, stderr
        raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


class BridgeContractError(ValueError):
    """A planner message failed the public bridge contract."""


class PlannerUnavailable(RuntimeError):
    """The external planner could not return a valid bounded decision."""


def _stable(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_stable(value).encode("utf-8")).hexdigest()


def _contains_sensitive_key(value: Any) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).lower().replace("-", "_")
            if normalized == "credential_group" or normalized in _PUBLIC_TOKEN_METADATA:
                if _contains_sensitive_key(child):
                    return True
                continue
            if normalized in {"token", "access_token", "refresh_token", "secret",
                              "password", "cookie", "authorization", "api_key",
                              "session_cookie"} or any(
                                  part in _SENSITIVE_KEY_PARTS
                                  for part in re.split(r"_+", normalized)):
                return True
            if _contains_sensitive_key(child):
                return True
    elif isinstance(value, list):
        return any(_contains_sensitive_key(child) for child in value)
    return False


def _text(value: Any, label: str, *, limit: int = 1000, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()) or len(value) > limit:
        raise BridgeContractError(f"{label} must be a bounded string")
    if any(character in value for character in "\x00\r"):
        raise BridgeContractError(f"{label} contains unsafe characters")
    return value


def _exact(value: dict[str, Any], fields: set[str], label: str) -> None:
    if not isinstance(value, dict) or set(value) != fields:
        raise BridgeContractError(f"{label} fields do not match the v1 contract")


def validate_proposal(value: Any) -> dict[str, Any]:
    fields = {
        "schema", "mission_id", "experiment_id", "target", "scope_ref",
        "security_invariant", "hypothesis", "provenance", "actor_ref",
        "endpoint_ref", "method", "resource_ref", "parameter_bindings",
        "expected_observation", "negative_control", "prerequisites", "budgets",
        "cleanup",
    }
    if not isinstance(value, dict):
        raise BridgeContractError("proposal must be an object")
    _exact(value, fields, "proposal")
    if value["schema"] != PROPOSAL_SCHEMA:
        raise BridgeContractError("unsupported proposal schema")
    for name in ("mission_id", "experiment_id", "scope_ref", "security_invariant",
                 "hypothesis", "actor_ref", "endpoint_ref", "expected_observation"):
        _text(value[name], name)
    _text(value["resource_ref"], "resource_ref", allow_empty=True)
    target = value["target"]
    _exact(target, {"platform", "name"}, "target")
    _text(target["platform"], "target.platform", limit=40)
    _text(target["name"], "target.name", limit=80)
    if value["provenance"] not in PROVENANCE:
        raise BridgeContractError("invalid provenance")
    method = _text(value["method"], "method", limit=10).upper()
    value = {**value, "method": method}
    bindings = value["parameter_bindings"]
    if not isinstance(bindings, list) or len(bindings) > 16:
        raise BridgeContractError("parameter_bindings must contain at most 16 entries")
    binding_fields = {"location", "name", "value_ref", "literal", "value_type"}
    for binding in bindings:
        _exact(binding, binding_fields, "parameter binding")
        for name in binding_fields:
            _text(binding[name], f"binding.{name}", limit=200, allow_empty=True)
    control = value["negative_control"]
    _exact(control, {"description", "actor_ref", "resource_ref"}, "negative_control")
    for name in control:
        _text(control[name], f"negative_control.{name}", allow_empty=name == "resource_ref")
    prerequisites = value["prerequisites"]
    if (not isinstance(prerequisites, list) or len(prerequisites) > 32 or
            any(not isinstance(item, str) or not item or len(item) > 240 for item in prerequisites)):
        raise BridgeContractError("invalid prerequisites")
    budgets = value["budgets"]
    _exact(budgets, {"requests", "time_seconds", "tokens"}, "budgets")
    for name, maximum in (("requests", 1000), ("time_seconds", 86400), ("tokens", 10_000_000)):
        if not isinstance(budgets[name], int) or isinstance(budgets[name], bool) or not 0 <= budgets[name] <= maximum:
            raise BridgeContractError(f"invalid {name} budget")
    cleanup = value["cleanup"]
    _exact(cleanup, {"required", "steps", "verification"}, "cleanup")
    if not isinstance(cleanup["required"], bool):
        raise BridgeContractError("cleanup.required must be boolean")
    if (not isinstance(cleanup["steps"], list) or len(cleanup["steps"]) > 16 or
            any(not isinstance(item, str) or not item or len(item) > 240 for item in cleanup["steps"])):
        raise BridgeContractError("invalid cleanup steps")
    _text(cleanup["verification"], "cleanup.verification", allow_empty=not cleanup["required"])
    return value


def validate_plan_state(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise BridgeContractError("plan_state must be an object")
    _exact(value, {"revision", "active_path", "queued_paths", "decision_basis"},
           "plan_state")
    if (not isinstance(value["revision"], int) or isinstance(value["revision"], bool) or
            not 0 <= value["revision"] <= 1000):
        raise BridgeContractError("invalid plan_state revision")
    _text(value["active_path"], "plan_state.active_path", limit=120,
          allow_empty=True)
    _text(value["decision_basis"], "plan_state.decision_basis")
    items = value["queued_paths"]
    if not isinstance(items, list) or len(items) > 20:
        raise BridgeContractError("plan_state queued_paths is invalid")
    for item in items:
        _exact(item, {"id", "lane", "status", "summary", "prerequisites"},
               "plan item")
        _text(item["id"], "plan item id", limit=120)
        _text(item["summary"], "plan item summary", limit=500)
        if item["lane"] not in {"exploit", "explore", "backlog"}:
            raise BridgeContractError("invalid plan item lane")
        if item["status"] not in {"active", "queued", "blocked", "completed", "abandoned"}:
            raise BridgeContractError("invalid plan item status")
        prerequisites = item["prerequisites"]
        if (not isinstance(prerequisites, list) or len(prerequisites) > 16 or
                any(not isinstance(entry, str) or not entry or len(entry) > 240
                    for entry in prerequisites)):
            raise BridgeContractError("invalid plan item prerequisites")
    return value


@dataclass(frozen=True)
class BridgeBudget:
    requests: int
    time_seconds: int
    tokens: int


_PROVIDER_FAILURE_FIELDS = {
    "error_class", "exit_code", "retry_eligible", "recovery", "duration_ms",
    "stdout_bytes", "stderr_bytes", "output_produced", "answer_parsed",
    "usage_known", "canceled", "model", "adapter_version", "correlation_id",
}


def _structured_provider_failure(stderr: str) -> dict[str, Any] | None:
    for line in stderr.splitlines():
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(value, dict) or value.get("schema") != "satoki2.bb.provider-failure.v1":
            continue
        if set(value) != _PROVIDER_FAILURE_FIELDS | {"schema"}:
            continue
        if (value.get("error_class") not in {
                "policy_denied", "authentication_required", "hardware_key_required",
                "rate_limited", "model_unavailable", "transport_failure",
                "server_failure", "schema_failure", "internal_tool_failure",
                "configuration_failure", "timeout", "process_exit_unknown"} or
                value.get("recovery") not in {
                    "terminal", "operator_action", "diagnostic_retry"} or
                not isinstance(value.get("retry_eligible"), bool) or
                not isinstance(value.get("correlation_id"), str) or
                not value["correlation_id"]):
            continue
        return {key: value[key] for key in _PROVIDER_FAILURE_FIELDS}
    return None


class StdioSatokiPlanner:
    """Invoke one pinned external planner command without a shell or BB credentials."""

    def __init__(self, command: list[str], *, satoki2_commit: str, cwd: Path,
                 timeout: int = 120, allowed_environment: tuple[str, ...] = (),
                 blocked_environment: set[str] | None = None,
                 blocked_values: set[str] | None = None):
        if not command or any(not isinstance(part, str) or not part for part in command):
            raise ValueError("planner command must be a non-empty argv list")
        if not cwd.is_dir():
            raise ValueError("SATOKI2 checkout is missing")
        self.command = list(command)
        self.satoki2_commit = satoki2_commit
        self.cwd = cwd
        self.timeout = timeout
        self.allowed_environment = tuple(allowed_environment)
        self.blocked_environment = blocked_environment or set()
        self.blocked_values = {value for value in (blocked_values or set()) if value}
        self.last_failure: dict[str, Any] | None = None
        try:
            head = subprocess.run(
                ["git", "-C", str(cwd), "rev-parse", "HEAD"], text=True,
                capture_output=True, timeout=10, check=True).stdout.strip()
            dirty = subprocess.run(
                ["git", "-C", str(cwd), "status", "--porcelain", "--untracked-files=no"],
                text=True, capture_output=True, timeout=10, check=True).stdout.strip()
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("SATOKI2 checkout commit cannot be verified") from exc
        if head != satoki2_commit or dirty:
            raise ValueError("SATOKI2 checkout does not exactly match the pinned clean commit")
        command_files: list[dict[str, str]] = []
        for index, part in enumerate(self.command):
            candidate = Path(part)
            if index == 0 and not candidate.is_absolute():
                resolved = shutil.which(part)
                candidate = Path(resolved) if resolved else candidate
            elif not candidate.is_absolute():
                candidate = cwd / candidate
            if candidate.is_file():
                command_files.append({
                    "argument": str(index), "path": str(candidate.resolve()),
                    "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(),
                })
        if not command_files:
            raise ValueError("SATOKI2 planner executable cannot be attested")
        self.attestation = {
            "checkout_commit": head,
            "command_sha256": _digest({"argv": self.command, "files": command_files}),
            "files": command_files,
        }

    def _environment(self) -> dict[str, str]:
        safe: dict[str, str] = {}
        for name in ("PATH", "LANG", "LC_ALL", "TMPDIR", *self.allowed_environment):
            value = os.environ.get(name)
            if (value is not None and name not in self.blocked_environment and
                    value not in self.blocked_values):
                safe[name] = value
        safe["SATOKI2_BB_BRIDGE_MODE"] = "planning-only"
        return safe

    def decide(self, state: dict[str, Any]) -> dict[str, Any]:
        self.last_failure = None
        request = {"schema": PLANNER_REQUEST_SCHEMA, "satoki2_commit": self.satoki2_commit,
                   "research_state": state}
        payload = _stable(request)
        if any(secret in payload for secret in self.blocked_values):
            raise PlannerUnavailable("planner request contains credential material")
        started = time.monotonic()
        try:
            remaining_time = int((state.get("remaining_budget") or {}).get(
                "time_seconds", self.timeout))
            completed = _run_planner_command(
                self.command, payload=payload + "\n", cwd=self.cwd,
                env=self._environment(),
                timeout=max(1, min(self.timeout, remaining_time)))
        except (OSError, subprocess.TimeoutExpired) as exc:
            error_class = "timeout" if isinstance(exc, subprocess.TimeoutExpired) \
                else "process_exit_unknown"
            retry = isinstance(exc, subprocess.TimeoutExpired)
            self.last_failure = CodexFailure(
                error_class, retry, "diagnostic_retry" if retry else "operator_action",
                duration_ms=int((time.monotonic() - started) * 1000),
                model=os.environ.get("ARTEX_LLM_MODEL", ""),
                adapter_version="bb-hunter-satoki-stdio/v2",
                correlation_id=str(uuid.uuid4()), canceled=retry).metadata()
            raise PlannerUnavailable(f"SATOKI2 planner unavailable: {type(exc).__name__}") from exc
        if completed.returncode != 0:
            structured = _structured_provider_failure(completed.stderr)
            if structured is not None:
                self.last_failure = structured
                self.last_failure["exit_code"] = completed.returncode
            else:
                classified = classify_codex_failure(completed.stdout, completed.stderr)
                self.last_failure = CodexFailure(
                    classified.error_class, classified.retry_eligible, classified.recovery,
                    exit_code=completed.returncode,
                    duration_ms=int((time.monotonic() - started) * 1000),
                    stdout_bytes=len(completed.stdout.encode()),
                    stderr_bytes=len(completed.stderr.encode()),
                    output_produced=bool(completed.stdout), answer_parsed=False,
                    usage_known=False, model=os.environ.get("ARTEX_LLM_MODEL", ""),
                    adapter_version="bb-hunter-satoki-stdio/v2",
                    correlation_id=str(uuid.uuid4())).metadata()
            raise PlannerUnavailable(
                f"SATOKI2 planner failed ({self.last_failure['error_class']}; "
                f"correlation_id={self.last_failure['correlation_id']})")
        try:
            response = json.loads(completed.stdout)
            _exact(response, {"schema", "satoki2_commit", "action", "proposal", "reason", "usage", "plan_state"},
                   "planner response")
            if response["schema"] != PLANNER_RESPONSE_SCHEMA or response["satoki2_commit"] != self.satoki2_commit:
                raise BridgeContractError("planner response does not match the pinned SATOKI2 contract")
            if response["action"] not in {"experiment", "pause", "stop"}:
                raise BridgeContractError("invalid planner action")
            if response["action"] == "experiment":
                response["proposal"] = validate_proposal(response["proposal"])
            elif response["proposal"] is not None:
                raise BridgeContractError("non-experiment action included a proposal")
            _text(response["reason"], "planner reason")
            _exact(response["usage"], {"input_tokens", "output_tokens"}, "planner usage")
            if any(not isinstance(response["usage"][name], int) or response["usage"][name] < 0
                   for name in response["usage"]):
                raise BridgeContractError("invalid planner token usage")
            response["plan_state"] = validate_plan_state(response["plan_state"])
            return response
        except (json.JSONDecodeError, BridgeContractError, KeyError, TypeError) as exc:
            self.last_failure = CodexFailure(
                "schema_failure", False, "operator_action", exit_code=0,
                duration_ms=int((time.monotonic() - started) * 1000),
                stdout_bytes=len(completed.stdout.encode()),
                stderr_bytes=len(completed.stderr.encode()),
                output_produced=bool(completed.stdout), answer_parsed=False,
                usage_known=False, model=os.environ.get("ARTEX_LLM_MODEL", ""),
                adapter_version="bb-hunter-satoki-stdio/v2",
                correlation_id=str(uuid.uuid4())).metadata()
            raise PlannerUnavailable(
                "SATOKI2 planner response failed validation "
                f"(correlation_id={self.last_failure['correlation_id']})") from exc


class RequestRecoveryJournal:
    """Private write-ahead log for every bridge-owned HTTP attempt."""

    SCHEMA = "satoki2.bb.request-journal.v1"

    def __init__(self, path: Path):
        self.path = path
        if path.is_file():
            value = read_json(path)
            if (not isinstance(value, dict) or value.get("schema") != self.SCHEMA or
                    not isinstance(value.get("entries"), list)):
                raise BridgeContractError("invalid bridge request journal")
            self.entries = value["entries"]
        else:
            self.entries: list[dict[str, Any]] = []

    def _save(self) -> None:
        write_json(self.path, {"schema": self.SCHEMA, "updated_utc": utc_now(),
                               "entries": self.entries})
        os.chmod(self.path, 0o600)

    def begin(self, request: dict[str, Any], *, experiment_id: str,
              proposal_sha256: str, phase: str, replay: bool,
              cleanup_required: bool) -> str:
        if len(self.entries) >= 10000:
            raise BridgeContractError("bridge request journal is full")
        method = str(request.get("method") or "").upper()
        request_key = str(request.get("key") or "")
        if method not in READ_METHODS and any(
                row.get("request_key") == request_key and row.get("method") not in READ_METHODS
                for row in self.entries):
            raise BridgeContractError(
                "state-changing request was already journaled and cannot be replayed")
        ticket = f"BR-{len(self.entries) + 1:06d}"
        self.entries.append({
            "ticket": ticket, "experiment_id": experiment_id,
            "proposal_sha256": proposal_sha256, "phase": phase,
            "status": "started", "started_utc": utc_now(), "replay": bool(replay),
            "request_key": request_key, "method": method,
            "actor": request.get("actor"), "endpoint": request.get("endpoint"),
            "resource_refs": list(request.get("resource_refs") or []),
            "path_sha256": hashlib.sha256(str(request.get("path") or "").encode()).hexdigest(),
            "body_sha256": _digest(request.get("body")),
            "cleanup_required": bool(cleanup_required),
        })
        self._save()
        return ticket

    def finish(self, ticket: str, *, execution: dict[str, Any] | None,
               error: BaseException | None) -> None:
        row = next((item for item in self.entries if item.get("ticket") == ticket), None)
        if row is None or row.get("status") != "started":
            raise BridgeContractError("request completion does not match a journal entry")
        if error is not None:
            row.update({"status": "failure_observed", "failure_class": type(error).__name__,
                        "finished_utc": utc_now()})
        else:
            sanitized = {key: value for key, value in (execution or {}).items()
                         if key != "_response_text"}
            row.update({"status": "response_observed", "execution": sanitized,
                        "finished_utc": utc_now()})
        self._save()

    def complete_experiment(self, experiment_id: str, *, cleanup_verified: bool) -> None:
        changed = False
        for row in self.entries:
            if row.get("experiment_id") != experiment_id:
                continue
            if row.get("method") not in READ_METHODS and not cleanup_verified:
                continue
            if row.get("status") in {"response_observed", "failure_observed"}:
                row["status"] = "completed"
                row["completed_utc"] = utc_now()
                changed = True
        if changed:
            self._save()

    def reconcile_experiment(self, experiment_id: str, *, cleanup_verified: bool) -> None:
        """Close an ambiguous write only after explicit host reconciliation."""
        if not cleanup_verified:
            return
        changed = False
        for row in self.entries:
            if (row.get("experiment_id") == experiment_id and
                    row.get("method") not in READ_METHODS and
                    row.get("status") != "completed"):
                row["status"] = "completed"
                row["completed_utc"] = utc_now()
                row["completion_basis"] = "explicit_cleanup_reconciliation"
                changed = True
        if changed:
            self._save()

    def unresolved(self) -> list[dict[str, Any]]:
        return [row for row in self.entries if row.get("status") != "completed"]

    def public_unresolved(self) -> list[dict[str, Any]]:
        return [{key: row.get(key) for key in (
            "ticket", "experiment_id", "phase", "status", "method", "actor",
            "endpoint", "cleanup_required")}
            for row in self.unresolved()]


class ResearchBridge:
    """Run a sequential planning loop while keeping SATOKI2 outside the executor."""

    def __init__(self, *, planner: Any, executor: ExperimentExecutor,
                 validator: IndependentComparisonValidator,
                 mission_id: str, platform: str, target: str, scope_ref: str,
                 satoki2_commit: str, bb_hunter_commit: str, state_path: Path,
                 budget: BridgeBudget, max_no_progress: int = 3,
                 cleanup_handler: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]] | None = None,
                 crash_injector: Callable[[str], None] | None = None,
                 planner_context: dict[str, Any] | None = None,
                 knowledge_context: dict[str, Any] | None = None):
        self.planner = planner
        self.executor = executor
        self.validator = validator
        self.mission_id = _text(mission_id, "mission_id")
        self.platform = platform
        self.target = target
        self.scope_ref = scope_ref
        self.satoki2_commit = satoki2_commit
        self.bb_hunter_commit = bb_hunter_commit
        self.state_path = state_path
        self.budget = budget
        self.max_no_progress = max_no_progress
        self.cleanup_handler = cleanup_handler
        self.crash_injector = crash_injector
        context = planner_context or {}
        if (not isinstance(context, dict) or len(_stable(context).encode()) > 32768 or
                _contains_sensitive_key(context)):
            raise BridgeContractError("planner_context is unsafe")
        self.planner_context = json.loads(_stable(context))
        knowledge = knowledge_context or {}
        if (not isinstance(knowledge, dict) or len(_stable(knowledge).encode()) > 32768 or
                _contains_sensitive_key(knowledge)):
            raise BridgeContractError("knowledge_context is unsafe")
        self.knowledge_context = json.loads(_stable(knowledge))
        self.knowledge_context_sha256 = _digest(self.knowledge_context)
        self.private_path = state_path.with_name(state_path.stem + "-private.json")
        self.journal = RequestRecoveryJournal(
            state_path.with_name(state_path.stem + "-journal.json"))
        self._active_experiment = ""
        self._active_proposal_sha256 = ""
        self._active_phase = "execution"
        self._active_request_limit = 0
        self._active_requests = 0
        self._active_cleanup_required = False
        self.started = time.monotonic()
        self.state = self._load()
        self._restore_private()
        self._elapsed_base = float(self.state.get("elapsed_seconds") or 0)
        self.started = time.monotonic()
        self.executor.before_request = self._before_request
        self.executor.after_request = self._after_request
        self._reconcile_recovery()

    def _load(self) -> dict[str, Any]:
        if self.state_path.is_file():
            state = read_json(self.state_path)
            if (state.get("schema") != SESSION_SCHEMA or state.get("mission_id") != self.mission_id or
                    state.get("satoki2_commit") != self.satoki2_commit or
                    state.get("bb_hunter_commit") != self.bb_hunter_commit or
                    state.get("knowledge_context_sha256", _digest({})) !=
                    self.knowledge_context_sha256):
                raise BridgeContractError("saved bridge state does not match the pinned session")
            state.setdefault("elapsed_seconds", 0.0)
            state.setdefault("incomplete_validation", [])
            state.setdefault("cleanup_outstanding", [])
            state.setdefault("planner_call_inflight", None)
            state.setdefault("max_planner_call_tokens", 0)
            state.setdefault("max_planner_call_seconds", 0)
            state.setdefault("provider_failures", [])
            state.setdefault("planner_plan", {
                "revision": 0, "active_path": "", "queued_paths": [],
                "decision_basis": "No durable planner decision has been recorded."})
            return state
        return {
            "schema": SESSION_SCHEMA, "mission_id": self.mission_id,
            "satoki2_commit": self.satoki2_commit, "bb_hunter_commit": self.bb_hunter_commit,
            "knowledge_context_sha256": self.knowledge_context_sha256,
            "created_utc": utc_now(), "updated_utc": utc_now(), "status": "running",
            "experiments": {}, "results": [], "request_count": 0, "token_count": 0,
            "planner_calls": 0, "no_progress_count": 0, "last_progress_fingerprint": "",
            "stop_reason": "", "cleanup_outstanding": [],
            "incomplete_validation": [], "planner_call_inflight": None,
            "provider_failures": [],
            "max_planner_call_tokens": 0,
            "max_planner_call_seconds": 0,
            "planner_plan": {"revision": 0, "active_path": "", "queued_paths": [],
                             "decision_basis": "No durable planner decision has been recorded."},
            "elapsed_seconds": 0.0,
        }

    def _elapsed(self) -> float:
        return self._elapsed_base + max(0.0, time.monotonic() - self.started)

    def _save_private(self) -> None:
        value = {
            "schema": "satoki2.bb.private-checkpoint.v1",
            "mission_id": self.mission_id,
            "satoki2_commit": self.satoki2_commit,
            "bb_hunter_commit": self.bb_hunter_commit,
            "updated_utc": utc_now(),
            "elapsed_seconds": self._elapsed(),
            "graph": self.executor.graph.private_checkpoint(),
            "catalog": self.executor.catalog.to_dict(),
            "executor": {
                "attempted": sorted(self.executor.attempted),
                "request_count": self.executor.request_count,
                "state_epoch": self.executor.state_epoch,
            },
        }
        write_json(self.private_path, value)
        os.chmod(self.private_path, 0o600)

    def _restore_private(self) -> None:
        if not self.private_path.is_file():
            if self.state.get("request_count") or self.state.get("results"):
                self.state["status"] = "paused"
                self.state["stop_reason"] = "private recovery checkpoint is missing"
            return
        value = read_json(self.private_path)
        if (not isinstance(value, dict) or
                value.get("schema") != "satoki2.bb.private-checkpoint.v1" or
                value.get("mission_id") != self.mission_id or
                value.get("satoki2_commit") != self.satoki2_commit or
                value.get("bb_hunter_commit") != self.bb_hunter_commit):
            raise BridgeContractError("private recovery checkpoint does not match the session")
        self.executor.graph.restore_private_checkpoint(value.get("graph") or {})
        self.executor.catalog.restore_checkpoint(value.get("catalog") or {})
        executor_state = value.get("executor") or {}
        attempted = executor_state.get("attempted") or []
        if not isinstance(attempted, list) or any(not isinstance(item, str) for item in attempted):
            raise BridgeContractError("invalid executor recovery checkpoint")
        self.executor.attempted = set(attempted)
        restored_requests = int(executor_state.get("request_count") or 0)
        self.executor.request_count = max(
            restored_requests, int(self.state.get("request_count") or 0))
        restored_epoch = int(executor_state.get("state_epoch") or 0)
        if restored_epoch < 0 or restored_epoch > restored_requests:
            raise BridgeContractError("invalid executor state epoch")
        self.executor.state_epoch = restored_epoch
        self.state["request_count"] = max(
            int(self.state.get("request_count") or 0), restored_requests)
        self.state["elapsed_seconds"] = max(
            float(self.state.get("elapsed_seconds") or 0),
            float(value.get("elapsed_seconds") or 0))

    def _save(self) -> None:
        self.state["elapsed_seconds"] = self._elapsed()
        self.state["updated_utc"] = utc_now()
        self._save_private()
        write_json(self.state_path, self.state)
        os.chmod(self.state_path, 0o600)

    def _remaining(self) -> dict[str, int]:
        elapsed = int(self._elapsed())
        return {
            "requests": max(0, self.budget.requests - self.state["request_count"]),
            "time_seconds": max(0, self.budget.time_seconds - elapsed),
            "tokens": max(0, self.budget.tokens - self.state["token_count"]),
        }

    def _inject(self, point: str) -> None:
        if self.crash_injector:
            self.crash_injector(point)

    def _cleanup_obligation(self, experiment_id: str, status: str) -> None:
        current = next((row for row in self.state["cleanup_outstanding"]
                        if isinstance(row, dict) and
                        row.get("experiment_id") == experiment_id), None)
        if current is None:
            current = {"experiment_id": experiment_id}
            self.state["cleanup_outstanding"].append(current)
        current.update({"status": status, "updated_utc": utc_now()})

    def _before_request(self, request: dict[str, Any], replay: bool) -> str:
        if not self._active_experiment:
            raise BridgeContractError("HTTP request has no active bridge experiment")
        if self._remaining()["requests"] <= 0:
            raise BridgeContractError("bridge request budget exhausted")
        if self._active_request_limit and self._active_requests >= self._active_request_limit:
            raise BridgeContractError("experiment request budget exhausted")
        ticket = self.journal.begin(
            request, experiment_id=self._active_experiment,
            proposal_sha256=self._active_proposal_sha256,
            phase=self._active_phase, replay=replay,
            cleanup_required=self._active_cleanup_required)
        self._active_requests += 1
        self.state["request_count"] += 1
        if request["method"] not in READ_METHODS:
            self._cleanup_obligation(self._active_experiment, "request_ambiguous")
        self._save()
        self._inject("after_request_reserved")
        return ticket

    def _after_request(self, ticket: str, request: dict[str, Any],
                       execution: dict[str, Any] | None,
                       error: BaseException | None) -> None:
        self._inject("after_http_before_journal")
        self.journal.finish(ticket, execution=execution, error=error)
        if request["method"] not in READ_METHODS and execution is not None:
            self._cleanup_obligation(self._active_experiment, "pending_cleanup")
        self._save()
        self._inject("after_response_journaled")

    @staticmethod
    def _compact_result(result: dict[str, Any]) -> dict[str, Any]:
        return {
            "experiment_id": result["experiment_id"],
            "disposition": result["disposition"],
            "observation": result["observations"],
            "contradictions": result["contradicting_observations"],
            "proof_gaps": result["remaining_proof_gaps"],
            "cleanup": result["cleanup"],
            "independent_validation": result["independent_validation"],
        }

    def _recovery_result(self, row: dict[str, Any]) -> dict[str, Any]:
        execution = row.get("execution") if isinstance(row.get("execution"), dict) else {}
        observation = execution.get("observation") if isinstance(execution, dict) else {}
        is_write = row.get("method") not in READ_METHODS
        if row.get("status") == "started":
            classification = (
                "ambiguous_state_change_after_crash" if is_write else "interrupted_request")
        elif row.get("status") == "failure_observed":
            classification = "request_failure_before_checkpoint"
        else:
            classification = "response_observed_before_experiment_checkpoint"
        cleanup = (
            {"status": "pending_manual_reconciliation", "verified": False}
            if is_write else {"status": "not_required", "verified": True})
        return {
            "schema": RESULT_SCHEMA, "mission_id": self.mission_id,
            "experiment_id": row.get("experiment_id"), "disposition": "inconclusive",
            "observations": observation or {}, "response_metadata": {},
            "evidence_artifacts": [], "state_changes": [],
            "contradicting_observations": [],
            "remaining_proof_gaps": [
                "experiment interrupted before durable completion",
                "independent validation remains incomplete",
            ],
            "cleanup": cleanup,
            "independent_validation": {
                "status": "incomplete", "independently_validated": False},
            "recoverable_failure": {
                "classification": classification, "recoverable": not is_write,
                "detail": "request journal preserved the interrupted boundary"},
            "budget_usage": {
                "requests": 1, "tokens": 0, "time_seconds": int(self._elapsed())},
        }

    def _reconcile_recovery(self) -> None:
        changed = False
        recovered_read_experiments: set[str] = set()
        for row in self.journal.unresolved():
            experiment_id = str(row.get("experiment_id") or "")
            if not experiment_id:
                continue
            if (row.get("phase") == "validation" and
                    experiment_id not in self.state["incomplete_validation"]):
                self.state["incomplete_validation"].append(experiment_id)
                changed = True
            if row.get("method") not in READ_METHODS:
                self._cleanup_obligation(experiment_id, "recovery_required")
                changed = True
            else:
                recovered_read_experiments.add(experiment_id)
            if experiment_id not in self.state["experiments"]:
                result = self._recovery_result(row)
                self.state["experiments"][experiment_id] = {
                    "proposal_sha256": row.get("proposal_sha256"), "result": result}
                self.state["results"].append(self._compact_result(result))
                changed = True
        for experiment_id in recovered_read_experiments:
            self.journal.complete_experiment(experiment_id, cleanup_verified=True)
        if self.state.get("planner_call_inflight"):
            self.state["status"] = "paused"
            self.state["stop_reason"] = "planner call interrupted with unknown token usage"
            changed = True
        elif self.journal.unresolved():
            self.state["status"] = "paused"
            self.state["stop_reason"] = "request recovery reconciliation required"
            changed = True
        elif self.state["incomplete_validation"]:
            self.state["status"] = "paused"
            self.state["stop_reason"] = "independent validation was interrupted"
            changed = True
        if changed:
            self._save()

    def _planner_state(self) -> dict[str, Any]:
        pins = {"satoki2": self.satoki2_commit, "bb_hunter": self.bb_hunter_commit}
        attestation = getattr(self.planner, "attestation", None)
        if isinstance(attestation, dict):
            pins["planner_command_sha256"] = str(attestation.get("command_sha256") or "")
        return {
            "mission": {"id": self.mission_id,
                        "target": {"platform": self.platform, "name": self.target},
                        "scope_ref": self.scope_ref},
            "pins": pins,
            "remaining_budget": self._remaining(),
            "surface_catalog": self.executor.catalog.prompt_view(),
            "actors": self.executor.auth.public_context(),
            "observation_graph": self.executor.graph.prompt_view(),
            "recent_results": self.state["results"][-12:],
            "cleanup_outstanding": self.state["cleanup_outstanding"],
            "incomplete_validation": self.state["incomplete_validation"],
            "request_journal_unresolved": self.journal.public_unresolved(),
            "planner_plan": self.state["planner_plan"],
            "documented_context": self.planner_context,
            "context_kb": self.knowledge_context,
            "rules": {"planner_cannot_execute": True, "planner_cannot_confirm": True,
                      "provenance_labels": sorted(PROVENANCE),
                      "confirmation_owner": "BB Hunter canonical evidence gate"},
        }

    def _check_budget(self, proposal: dict[str, Any]) -> None:
        remaining = self._remaining()
        # Planner tokens were already charged before this proposal existed. The
        # proposal token allocation is advisory for subsequent planning, while
        # request/time allocations bound the execution that follows now.
        for name in ("requests", "time_seconds"):
            if proposal["budgets"][name] > remaining[name]:
                raise BridgeContractError(f"proposal exceeds remaining {name} budget")
        if remaining["requests"] < 1 or remaining["time_seconds"] < 1:
            raise BridgeContractError("bridge budget exhausted")

    @staticmethod
    def _intention(proposal: dict[str, Any]) -> dict[str, Any]:
        return {"endpoint": proposal["endpoint_ref"], "method": proposal["method"],
                "actor": proposal["actor_ref"], "bindings": proposal["parameter_bindings"]}

    def _candidate(self, proposal: dict[str, Any]) -> dict[str, Any] | None:
        ref = proposal["resource_ref"]
        if not ref or proposal["method"] not in {"GET", "HEAD"}:
            return None
        try:
            resource = self.executor.graph.resource(ref)
        except ValueError:
            return None
        owners = [actor for actor in resource.get("associated_actors") or []
                  if actor != proposal["actor_ref"]]
        if not owners:
            return None
        return {"resource_ref": ref, "owner_actor": owners[0],
                "reader_actor": proposal["actor_ref"]}

    def _artifact(self, experiment_id: str, execution: dict[str, Any]) -> dict[str, str]:
        artifact_dir = self.state_path.parent / "bridge-artifacts"
        artifact_dir.mkdir(parents=True, exist_ok=True)
        safe_id = "".join(character for character in experiment_id
                          if character.isalnum() or character in "-_")[:80]
        path = artifact_dir / f"{safe_id}.json"
        write_json(path, execution)
        os.chmod(path, 0o600)
        return {"kind": "sanitized_execution",
                "ref": str(path.relative_to(self.state_path.parent)),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def _execute(self, proposal: dict[str, Any]) -> dict[str, Any]:
        if proposal["mission_id"] != self.mission_id:
            raise BridgeContractError("proposal mission does not match session")
        if proposal["target"] != {"platform": self.platform, "name": self.target}:
            raise BridgeContractError("proposal target does not match session")
        if proposal["scope_ref"] != self.scope_ref:
            raise BridgeContractError("proposal scope does not match session")
        self._check_budget(proposal)
        if proposal["method"] not in READ_METHODS and not proposal["cleanup"]["required"]:
            raise BridgeContractError("state-changing experiment requires cleanup")
        if proposal["method"] not in READ_METHODS and self.cleanup_handler is None:
            raise BridgeContractError("state-changing experiment requires a configured cleanup handler")
        intention = self._intention(proposal)
        before_requests = self.state["request_count"]
        self._active_experiment = proposal["experiment_id"]
        self._active_proposal_sha256 = _digest(proposal)
        self._active_phase = "execution"
        self._active_request_limit = proposal["budgets"]["requests"]
        self._active_requests = 0
        self._active_cleanup_required = bool(proposal["cleanup"]["required"])
        prior_handles = set(self.executor.graph.resources)
        try:
            execution = self.executor.execute(intention)
            disposition, failure = "observed", None
        except (OSError, TimeoutError) as exc:
            execution = {"error": type(exc).__name__}
            disposition = "failed"
            failure = {"classification": "infrastructure_failure", "recoverable": True,
                       "detail": type(exc).__name__}
        except ValueError as exc:
            execution = {"error": str(exc)}
            disposition = "blocked"
            failure = {"classification": "invalid_or_unauthorized_experiment",
                       "recoverable": False, "detail": str(exc)[:500]}
        validation: dict[str, Any] = {
            "status": "not_run", "independently_validated": False,
            "canonical_confirmation": "required",
        }
        candidate = self._candidate(proposal) if disposition == "observed" else None
        remaining_for_controls = self._remaining()["requests"]
        if candidate and remaining_for_controls >= 6 and proposal["budgets"]["requests"] >= 7:
            if proposal["experiment_id"] not in self.state["incomplete_validation"]:
                self.state["incomplete_validation"].append(proposal["experiment_id"])
            self._active_phase = "validation"
            self._save()
            self._inject("before_independent_validation")
            validation = self.validator.validate(candidate, intention)
            self.state["incomplete_validation"] = [
                item for item in self.state["incomplete_validation"]
                if item != proposal["experiment_id"]]
            self._save()
        elif candidate:
            validation = {"status": "inconclusive", "independently_validated": False,
                          "missing": ["independent_control_request_budget"],
                          "canonical_confirmation": "required"}
        cleanup = {"status": "not_required", "verified": True}
        state_changes: list[dict[str, Any]] = []
        if disposition == "observed" and proposal["method"] not in READ_METHODS:
            request = execution.get("request") or {}
            observation = execution.get("observation") or {}
            for handle in observation.get("resource_handles") or []:
                if handle not in prior_handles:
                    self.executor.graph.mark_created(
                        handle, actor=proposal["actor_ref"],
                        action_id=proposal["experiment_id"],
                        request_key=str(request.get("key") or ""),
                        basis_kind="observed_write_response",
                        dependencies=list(request.get("resource_refs") or []))
            cleanup = self.cleanup_handler(proposal, execution)  # type: ignore[misc]
            if not cleanup.get("verified"):
                self._cleanup_obligation(proposal["experiment_id"], "cleanup_unverified")
            else:
                self.state["cleanup_outstanding"] = [
                    row for row in self.state["cleanup_outstanding"]
                    if not isinstance(row, dict) or
                    row.get("experiment_id") != proposal["experiment_id"]]
            state_changes.append({"kind": "bounded_write",
                                  "cleanup_status": cleanup.get("status")})
        sanitized_execution = {key: value for key, value in execution.items()
                               if key != "_response_text"}
        evidence = [self._artifact(proposal["experiment_id"], sanitized_execution)]
        used_requests = self.state["request_count"] - before_requests
        observations = sanitized_execution.get("observation", {}) if disposition == "observed" else {}
        contradictions = []
        if disposition == "observed" and observations.get("status", 0) >= 400:
            contradictions.append("observed response did not match the proposed positive expectation")
        proof_gaps = list(validation.get("missing") or [])
        if not validation.get("independently_validated"):
            proof_gaps.append("canonical independent confirmation remains incomplete")
        return {
            "schema": RESULT_SCHEMA, "mission_id": self.mission_id,
            "experiment_id": proposal["experiment_id"], "disposition": disposition,
            "observations": observations,
            "response_metadata": {key: observations.get(key) for key in
                                  ("status", "duration_ms", "response_bytes_capped",
                                   "response_sha256", "response_header_names")
                                  if key in observations},
            "evidence_artifacts": evidence, "state_changes": state_changes,
            "contradicting_observations": contradictions,
            "remaining_proof_gaps": sorted(set(proof_gaps)), "cleanup": cleanup,
            "independent_validation": validation, "recoverable_failure": failure,
            "budget_usage": {"requests": used_requests, "tokens": 0,
                             "time_seconds": int(self._elapsed())},
        }

    def resolve_cleanup(self, experiment_id: str, *, status: str,
                        verified: bool) -> None:
        """Durably reconcile a host-executed cleanup without replaying the experiment."""
        _text(experiment_id, "experiment_id")
        _text(status, "cleanup status", limit=120)
        record = self.state["experiments"].get(experiment_id)
        if not record or not isinstance(record.get("result"), dict):
            raise BridgeContractError("cleanup experiment is unknown")
        cleanup = {"status": status, "verified": bool(verified)}
        record["result"]["cleanup"] = cleanup
        for compact in self.state["results"]:
            if compact.get("experiment_id") == experiment_id:
                compact["cleanup"] = cleanup
        if verified:
            self.state["cleanup_outstanding"] = [
                row for row in self.state["cleanup_outstanding"]
                if not isinstance(row, dict) or row.get("experiment_id") != experiment_id]
        else:
            self._cleanup_obligation(experiment_id, "cleanup_unverified")
        self.journal.reconcile_experiment(
            experiment_id, cleanup_verified=bool(verified))
        self._save()

    def run(self, *, max_steps: int = 20, resume: bool = False) -> dict[str, Any]:
        if resume and self.state["status"] == "paused":
            if (self.state.get("planner_call_inflight") or
                    any(row.get("method") not in READ_METHODS
                        for row in self.journal.unresolved())):
                self.state["stop_reason"] = "manual recovery is required before resume"
                self._save()
                return self.state
            self.state["status"] = "running"
            self.state["stop_reason"] = ""
        if self.state["status"] != "running":
            return self.state
        for _ in range(max_steps):
            remaining = self._remaining()
            if min(remaining["requests"], remaining["time_seconds"]) <= 0 or remaining["tokens"] <= 0:
                self.state["status"] = "budget_exhausted"
                self.state["stop_reason"] = "explicit bridge budget exhausted"
                break
            reserve = int(self.state.get("max_planner_call_tokens") or 0)
            if self.state["planner_calls"] and remaining["tokens"] < reserve:
                self.state["status"] = "budget_exhausted"
                self.state["stop_reason"] = (
                    "remaining token budget is below the largest observed planner call")
                break
            time_reserve = int(self.state.get("max_planner_call_seconds") or 0)
            if self.state["planner_calls"] and remaining["time_seconds"] < time_reserve:
                self.state["status"] = "budget_exhausted"
                self.state["stop_reason"] = (
                    "remaining wall-clock budget is below the longest observed planner call")
                break
            self.state["planner_call_inflight"] = {
                "sequence": self.state["planner_calls"] + 1,
                "started_utc": utc_now(),
                "remaining_tokens": remaining["tokens"],
            }
            self._save()
            self._inject("after_planner_reserved")
            planner_started = time.monotonic()
            try:
                decision = self.planner.decide(self._planner_state())
            except (PlannerUnavailable, BridgeContractError) as exc:
                failure = getattr(self.planner, "last_failure", None)
                if isinstance(failure, dict):
                    safe_failure = {
                        key: failure[key] for key in _PROVIDER_FAILURE_FIELDS
                        if key in failure
                    }
                else:
                    safe_failure = CodexFailure(
                        "schema_failure", False, "operator_action",
                        adapter_version="bb-hunter-bridge/v2",
                        correlation_id=str(uuid.uuid4())).metadata()
                safe_failure["sequence"] = self.state["planner_calls"] + 1
                safe_failure["recorded_utc"] = utc_now()
                self.state["provider_failures"] = (
                    list(self.state.get("provider_failures") or []) + [safe_failure])[-20:]
                self.state["status"] = "paused"
                self.state["stop_reason"] = (
                    "planner failed with unknown final token usage "
                    f"(class={safe_failure['error_class']} "
                    f"correlation_id={safe_failure['correlation_id']})")
                self._save()
                break
            planner_seconds = max(1, int(math.ceil(time.monotonic() - planner_started)))
            decision_plan = validate_plan_state(decision.get("plan_state"))
            self.state["planner_calls"] += 1
            usage = decision["usage"]
            decision_tokens = usage["input_tokens"] + usage["output_tokens"]
            self.state["token_count"] += decision_tokens
            self.state["max_planner_call_tokens"] = max(
                int(self.state.get("max_planner_call_tokens") or 0), decision_tokens)
            self.state["max_planner_call_seconds"] = max(
                int(self.state.get("max_planner_call_seconds") or 0), planner_seconds)
            self.state["planner_plan"] = decision_plan
            self.state["planner_call_inflight"] = None
            self._save()
            self._inject("after_planner_usage_checkpoint")
            if self.state["token_count"] > self.budget.tokens:
                self.state["status"] = "budget_exhausted"
                self.state["stop_reason"] = "planner token budget exhausted"
                break
            if decision["action"] != "experiment":
                self.state["status"] = "paused" if decision["action"] == "pause" else "stopped"
                self.state["stop_reason"] = decision["reason"]
                break
            proposal = validate_proposal(decision["proposal"])
            proposal_digest = _digest(proposal)
            prior = self.state["experiments"].get(proposal["experiment_id"])
            if prior:
                if prior["proposal_sha256"] != proposal_digest:
                    self.state["status"] = "paused"
                    self.state["stop_reason"] = "experiment id reused with different content"
                    break
                result = prior["result"]
            else:
                try:
                    result = self._execute(proposal)
                except BridgeContractError as exc:
                    result = {
                        "schema": RESULT_SCHEMA, "mission_id": self.mission_id,
                        "experiment_id": proposal["experiment_id"], "disposition": "blocked",
                        "observations": {}, "response_metadata": {}, "evidence_artifacts": [],
                        "state_changes": [], "contradicting_observations": [],
                        "remaining_proof_gaps": [str(exc)],
                        "cleanup": {"status": "not_started", "verified": False},
                        "independent_validation": {"status": "not_run",
                                                   "independently_validated": False},
                        "recoverable_failure": {"classification": "invalid_experiment",
                                                "recoverable": False, "detail": str(exc)},
                        "budget_usage": {"requests": 0, "tokens": 0, "time_seconds": 0},
                    }
                self.state["experiments"][proposal["experiment_id"]] = {
                    "proposal_sha256": proposal_digest, "result": result}
            compact = self._compact_result(result)
            self.state["results"].append(compact)
            fingerprint = _digest({"observation": compact["observation"],
                                   "proof_gaps": compact["proof_gaps"]})
            if fingerprint == self.state["last_progress_fingerprint"]:
                self.state["no_progress_count"] += 1
            else:
                self.state["last_progress_fingerprint"] = fingerprint
                self.state["no_progress_count"] = 0
            self._inject("before_session_checkpoint")
            self._save()
            cleanup_still_open = any(
                isinstance(row, dict) and
                row.get("experiment_id") == result["experiment_id"]
                for row in self.state["cleanup_outstanding"])
            self.journal.complete_experiment(
                result["experiment_id"],
                cleanup_verified=bool(result["cleanup"].get("verified")) and
                not cleanup_still_open)
            self._save()
            if self.state["no_progress_count"] >= self.max_no_progress:
                self.state["status"] = "paused"
                self.state["stop_reason"] = "no-progress threshold reached"
                break
        else:
            self.state["status"] = "paused"
            self.state["stop_reason"] = "per-invocation step limit reached"
        self._save()
        return self.state
