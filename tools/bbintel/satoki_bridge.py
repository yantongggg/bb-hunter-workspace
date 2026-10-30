"""Bounded SATOKI2 planning bridge; BB Hunter retains execution authority."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .core import read_json, utc_now, write_json
from .experiment import ExperimentExecutor
from .generic_validation import IndependentComparisonValidator

PROPOSAL_SCHEMA = "satoki2.bb.experiment-proposal.v1"
RESULT_SCHEMA = "satoki2.bb.experiment-result.v1"
PLANNER_REQUEST_SCHEMA = "satoki2.bb.planner-request.v1"
PLANNER_RESPONSE_SCHEMA = "satoki2.bb.planner-response.v1"
SESSION_SCHEMA = "satoki2.bb.bridge-session.v1"
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
PROVENANCE = {"OBSERVED", "DOCUMENTED", "INFERRED", "ANALOGY", "UNKNOWN"}


class BridgeContractError(ValueError):
    """A planner message failed the public bridge contract."""


class PlannerUnavailable(RuntimeError):
    """The external planner could not return a valid bounded decision."""


def _stable(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_stable(value).encode("utf-8")).hexdigest()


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


@dataclass(frozen=True)
class BridgeBudget:
    requests: int
    time_seconds: int
    tokens: int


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
        request = {"schema": PLANNER_REQUEST_SCHEMA, "satoki2_commit": self.satoki2_commit,
                   "research_state": state}
        payload = _stable(request)
        if any(secret in payload for secret in self.blocked_values):
            raise PlannerUnavailable("planner request contains credential material")
        try:
            remaining_time = int((state.get("remaining_budget") or {}).get(
                "time_seconds", self.timeout))
            completed = subprocess.run(
                self.command, input=payload + "\n", text=True, capture_output=True,
                cwd=self.cwd, env=self._environment(),
                timeout=max(1, min(self.timeout, remaining_time)), check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise PlannerUnavailable(f"SATOKI2 planner unavailable: {type(exc).__name__}") from exc
        if completed.returncode != 0:
            raise PlannerUnavailable(f"SATOKI2 planner exited with status {completed.returncode}")
        try:
            response = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            raise PlannerUnavailable("SATOKI2 planner did not return one JSON response") from exc
        _exact(response, {"schema", "satoki2_commit", "action", "proposal", "reason", "usage"},
               "planner response")
        if response["schema"] != PLANNER_RESPONSE_SCHEMA or response["satoki2_commit"] != self.satoki2_commit:
            raise PlannerUnavailable("planner response does not match the pinned SATOKI2 contract")
        if response["action"] not in {"experiment", "pause", "stop"}:
            raise PlannerUnavailable("invalid planner action")
        if response["action"] == "experiment":
            response["proposal"] = validate_proposal(response["proposal"])
        elif response["proposal"] is not None:
            raise PlannerUnavailable("non-experiment action included a proposal")
        _text(response["reason"], "planner reason")
        _exact(response["usage"], {"input_tokens", "output_tokens"}, "planner usage")
        if any(not isinstance(response["usage"][name], int) or response["usage"][name] < 0
               for name in response["usage"]):
            raise PlannerUnavailable("invalid planner token usage")
        return response


class ResearchBridge:
    """Run a sequential planning loop while keeping SATOKI2 outside the executor."""

    def __init__(self, *, planner: Any, executor: ExperimentExecutor,
                 validator: IndependentComparisonValidator,
                 mission_id: str, platform: str, target: str, scope_ref: str,
                 satoki2_commit: str, bb_hunter_commit: str, state_path: Path,
                 budget: BridgeBudget, max_no_progress: int = 3,
                 cleanup_handler: Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]] | None = None):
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
        self.started = time.monotonic()
        self.state = self._load()

    def _load(self) -> dict[str, Any]:
        if self.state_path.is_file():
            state = read_json(self.state_path)
            if (state.get("schema") != SESSION_SCHEMA or state.get("mission_id") != self.mission_id or
                    state.get("satoki2_commit") != self.satoki2_commit or
                    state.get("bb_hunter_commit") != self.bb_hunter_commit):
                raise BridgeContractError("saved bridge state does not match the pinned session")
            return state
        return {
            "schema": SESSION_SCHEMA, "mission_id": self.mission_id,
            "satoki2_commit": self.satoki2_commit, "bb_hunter_commit": self.bb_hunter_commit,
            "created_utc": utc_now(), "updated_utc": utc_now(), "status": "running",
            "experiments": {}, "results": [], "request_count": 0, "token_count": 0,
            "planner_calls": 0, "no_progress_count": 0, "last_progress_fingerprint": "",
            "stop_reason": "", "cleanup_outstanding": [],
        }

    def _save(self) -> None:
        self.state["updated_utc"] = utc_now()
        write_json(self.state_path, self.state)
        os.chmod(self.state_path, 0o600)

    def _remaining(self) -> dict[str, int]:
        elapsed = int(time.monotonic() - self.started)
        return {
            "requests": max(0, self.budget.requests - self.state["request_count"]),
            "time_seconds": max(0, self.budget.time_seconds - elapsed),
            "tokens": max(0, self.budget.tokens - self.state["token_count"]),
        }

    def _planner_state(self) -> dict[str, Any]:
        return {
            "mission": {"id": self.mission_id,
                        "target": {"platform": self.platform, "name": self.target},
                        "scope_ref": self.scope_ref},
            "pins": {"satoki2": self.satoki2_commit, "bb_hunter": self.bb_hunter_commit},
            "remaining_budget": self._remaining(),
            "surface_catalog": self.executor.catalog.prompt_view(),
            "actors": self.executor.auth.public_context(),
            "observation_graph": self.executor.graph.prompt_view(),
            "recent_results": self.state["results"][-12:],
            "cleanup_outstanding": self.state["cleanup_outstanding"],
            "rules": {"planner_cannot_execute": True, "planner_cannot_confirm": True,
                      "provenance_labels": sorted(PROVENANCE),
                      "confirmation_owner": "BB Hunter canonical evidence gate"},
        }

    def _check_budget(self, proposal: dict[str, Any]) -> None:
        remaining = self._remaining()
        for name in remaining:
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
        before_requests = self.executor.request_count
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
        consumed = self.executor.request_count - before_requests
        remaining_for_controls = self._remaining()["requests"] - consumed
        if candidate and remaining_for_controls >= 6 and proposal["budgets"]["requests"] >= 7:
            validation = self.validator.validate(candidate, intention)
        elif candidate:
            validation = {"status": "inconclusive", "independently_validated": False,
                          "missing": ["independent_control_request_budget"],
                          "canonical_confirmation": "required"}
        cleanup = {"status": "not_required", "verified": True}
        state_changes: list[dict[str, Any]] = []
        if disposition == "observed" and proposal["method"] not in READ_METHODS:
            cleanup = self.cleanup_handler(proposal, execution)  # type: ignore[misc]
            if not cleanup.get("verified"):
                self.state["cleanup_outstanding"].append(proposal["experiment_id"])
            state_changes.append({"kind": "bounded_write",
                                  "cleanup_status": cleanup.get("status")})
        sanitized_execution = {key: value for key, value in execution.items()
                               if key != "_response_text"}
        evidence = [self._artifact(proposal["experiment_id"], sanitized_execution)]
        used_requests = self.executor.request_count - before_requests
        self.state["request_count"] += used_requests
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
                             "time_seconds": int(time.monotonic() - self.started)},
        }

    def run(self, *, max_steps: int = 20, resume: bool = False) -> dict[str, Any]:
        if resume and self.state["status"] == "paused":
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
            try:
                decision = self.planner.decide(self._planner_state())
            except (PlannerUnavailable, BridgeContractError) as exc:
                self.state["status"] = "paused"
                self.state["stop_reason"] = "planner contract failure: " + str(exc)
                break
            self.state["planner_calls"] += 1
            usage = decision["usage"]
            decision_tokens = usage["input_tokens"] + usage["output_tokens"]
            self.state["token_count"] += decision_tokens
            if self.state["token_count"] > self.budget.tokens:
                self.state["status"] = "budget_exhausted"
                self.state["stop_reason"] = "planner token budget exhausted"
                break
            if decision["action"] != "experiment":
                self.state["status"] = "paused" if decision["action"] == "pause" else "stopped"
                self.state["stop_reason"] = decision["reason"]
                break
            proposal = validate_proposal(decision["proposal"])
            if decision_tokens > proposal["budgets"]["tokens"]:
                self.state["status"] = "paused"
                self.state["stop_reason"] = "proposal exceeded its declared token budget"
                break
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
            compact = {
                "experiment_id": result["experiment_id"],
                "disposition": result["disposition"],
                "observation": result["observations"],
                "contradictions": result["contradicting_observations"],
                "proof_gaps": result["remaining_proof_gaps"],
                "cleanup": result["cleanup"],
                "independent_validation": result["independent_validation"],
            }
            self.state["results"].append(compact)
            fingerprint = _digest({"observation": compact["observation"],
                                   "proof_gaps": compact["proof_gaps"]})
            if fingerprint == self.state["last_progress_fingerprint"]:
                self.state["no_progress_count"] += 1
            else:
                self.state["last_progress_fingerprint"] = fingerprint
                self.state["no_progress_count"] = 0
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
