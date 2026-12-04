"""Codex CLI planner returning structured intentions, never executable commands."""
from __future__ import annotations

import json
import os
import signal
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .reasoning import recommend


def _run_codex_command(cmd: list[str], *, input: str, env: dict[str, str],
                       timeout: int) -> subprocess.CompletedProcess[str]:
    process = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, env=env, start_new_session=(os.name == "posix"))
    try:
        stdout, stderr = process.communicate(input=input, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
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
    return subprocess.CompletedProcess(cmd, process.returncode, stdout, stderr)


def decision_schema() -> dict:
    """Strict Structured Outputs schema for an experiment intention or stop."""
    return {"type": "object", "properties": {
        "action": {"type": "string", "enum": ["experiment", "stop"]},
        "hypothesis": {"type": "string"}, "reason": {"type": "string"},
        "expected_invariant": {"type": "string"}, "negative_control": {"type": "string"},
        "experiment": {"type": "object", "properties": {
            "endpoint": {"type": "string"}, "method": {"type": "string"},
            "actor": {"type": "string"}, "resource_id": {"type": "string"},
            "params": {"type": "array", "items": {"type": "object", "properties": {
                "name": {"type": "string"}, "value": {"type": "string"}},
                "required": ["name", "value"], "additionalProperties": False}}},
            "required": ["endpoint", "method", "actor", "resource_id", "params"],
            "additionalProperties": False}},
        "required": ["action", "hypothesis", "reason", "expected_invariant",
                     "negative_control", "experiment"], "additionalProperties": False}


def research_decision_schema() -> dict:
    """Strict schema for catalog-bound experiments and candidate submissions."""
    binding = {"type": "object", "properties": {
        "location": {"type": "string", "enum": ["path", "query", "json"]},
        "name": {"type": "string"}, "value_ref": {"type": "string"},
        "literal": {"type": "string"},
        "value_type": {"type": "string", "enum": [
            "reference", "string", "integer", "number", "boolean", "null",
        ]}},
        "required": ["location", "name", "value_ref", "literal", "value_type"],
        "additionalProperties": False}
    experiment = {"type": "object", "properties": {
        "endpoint": {"type": "string"}, "method": {"type": "string"},
        "actor": {"type": "string"}, "bindings": {"type": "array", "items": binding}},
        "required": ["endpoint", "method", "actor", "bindings"],
        "additionalProperties": False}
    candidate = {"type": "object", "properties": {
        "decision_id": {"type": "string"}, "resource_ref": {"type": "string"},
        "owner_actor": {"type": "string"}, "reader_actor": {"type": "string"},
        "claim": {"type": "string", "maxLength": 600}},
        "required": ["decision_id", "resource_ref", "owner_actor", "reader_actor", "claim"],
        "additionalProperties": False}
    return {"type": "object", "properties": {
        "action": {"type": "string", "enum": ["experiment", "submit_candidate", "cleanup", "stop"]},
        "hypothesis": {"type": "string"}, "reason": {"type": "string"},
        "expected_invariant": {"type": "string"}, "negative_control": {"type": "string"},
        "experiment": experiment, "candidate": candidate},
        "required": ["action", "hypothesis", "reason", "expected_invariant",
                     "negative_control", "experiment", "candidate"],
        "additionalProperties": False}


def chain_research_decision_schema() -> dict:
    """Strict schema for state-aware experiments and multi-step chain candidates."""
    base = research_decision_schema()
    dependency = {"type": "object", "properties": {
        "from_decision_id": {"type": "string"},
        "to_decision_id": {"type": "string"},
        "resource_ref": {"type": "string"},
        "claim": {"type": "string", "maxLength": 600},
    }, "required": ["from_decision_id", "to_decision_id", "resource_ref", "claim"],
        "additionalProperties": False}
    chain = {"type": "object", "properties": {
        "decision_ids": {"type": "array", "items": {"type": "string"}},
        "dependencies": {"type": "array", "items": dependency},
        "invariant_kind": {"type": "string", "enum": ["authorization", "business_logic"]},
        "claim": {"type": "string", "maxLength": 600},
        "root_cause": {"type": "string", "maxLength": 600},
        "uncertainty": {"type": "string", "maxLength": 600},
        "final_resource_ref": {"type": "string"},
        "owner_actor": {"type": "string"}, "reader_actor": {"type": "string"},
    }, "required": ["decision_ids", "dependencies", "invariant_kind", "claim", "root_cause", "uncertainty",
                    "final_resource_ref", "owner_actor", "reader_actor"],
        "additionalProperties": False}
    properties = dict(base["properties"])
    properties["action"] = {"type": "string", "enum": [
        "experiment", "submit_candidate", "submit_chain", "cleanup", "stop",
    ]}
    properties["alternative_hypotheses"] = {
        "type": "array", "items": {"type": "string", "minLength": 1, "maxLength": 600}}
    for name in ("hypothesis", "reason", "expected_invariant", "negative_control"):
        properties[name] = {**properties[name], "maxLength": 600}
    properties["hypothesis"]["minLength"] = 8
    properties["chain"] = chain
    return {"type": "object", "properties": properties,
            "required": [*base["required"], "alternative_hypotheses", "chain"],
            "additionalProperties": False}


def _normalize_decision(value: dict) -> dict:
    """Convert wire parameter pairs to executor parameters without losing duplicates."""
    if not isinstance(value, dict) or set(value) != set(decision_schema()["properties"]):
        raise ValueError("Planner returned an invalid decision object")
    if value["action"] not in ("experiment", "stop") or any(
            not isinstance(value[key], str) for key in
            ("hypothesis", "reason", "expected_invariant", "negative_control")):
        raise ValueError("Planner returned invalid decision fields")
    experiment = value["experiment"]
    if not isinstance(experiment, dict) or set(experiment) != {
            "endpoint", "method", "actor", "resource_id", "params"} or any(
            not isinstance(experiment[key], str) for key in
            ("endpoint", "method", "actor", "resource_id")):
        raise ValueError("Planner returned an invalid experiment object")
    pairs = experiment["params"]
    if not isinstance(pairs, list) or len(pairs) > 8:
        raise ValueError("Planner returned invalid parameter pairs")
    params = {}
    for pair in pairs:
        if (not isinstance(pair, dict) or set(pair) != {"name", "value"} or
                not isinstance(pair["name"], str) or not isinstance(pair["value"], str) or
                pair["name"] in params):
            raise ValueError("Planner returned malformed or duplicate parameters")
        params[pair["name"]] = pair["value"]
    return {**value, "experiment": {**experiment, "params": params}}


def _normalize_research_decision(value: dict) -> dict:
    schema = research_decision_schema()
    if not isinstance(value, dict) or set(value) != set(schema["properties"]):
        raise ValueError("Planner returned an invalid research decision object")
    if value.get("action") not in {"experiment", "submit_candidate", "cleanup", "stop"} or any(
            not isinstance(value.get(key), str) for key in
            ("hypothesis", "reason", "expected_invariant", "negative_control")):
        raise ValueError("Planner returned invalid research decision fields")
    experiment, candidate = value.get("experiment"), value.get("candidate")
    if not isinstance(experiment, dict) or set(experiment) != {"endpoint", "method", "actor", "bindings"}:
        raise ValueError("Planner returned an invalid catalog experiment")
    if any(not isinstance(experiment.get(key), str) for key in ("endpoint", "method", "actor")):
        raise ValueError("Planner returned invalid experiment fields")
    bindings = experiment.get("bindings")
    if not isinstance(bindings, list) or len(bindings) > 16:
        raise ValueError("Planner returned invalid experiment bindings")
    for binding in bindings:
        if (not isinstance(binding, dict) or set(binding) != {
                "location", "name", "value_ref", "literal", "value_type"} or
                binding.get("location") not in {"path", "query", "json"} or
                binding.get("value_type") not in {
                    "reference", "string", "integer", "number", "boolean", "null"} or
                any(not isinstance(binding.get(key), str) for key in
                    ("name", "value_ref", "literal", "value_type"))):
            raise ValueError("Planner returned a malformed experiment binding")
    if not isinstance(candidate, dict) or set(candidate) != {
            "decision_id", "resource_ref", "owner_actor", "reader_actor", "claim"} or any(
            not isinstance(candidate.get(key), str) for key in
            ("decision_id", "resource_ref", "owner_actor", "reader_actor", "claim")):
        raise ValueError("Planner returned an invalid candidate submission")
    return value


def _normalize_chain_research_decision(value: dict) -> dict:
    schema = chain_research_decision_schema()
    if not isinstance(value, dict) or set(value) != set(schema["properties"]):
        raise ValueError("Planner returned an invalid chain research decision object")
    base = {key: child for key, child in value.items()
            if key not in {"chain", "alternative_hypotheses"}}
    original_action = base.get("action")
    if original_action == "submit_chain":
        base["action"] = "stop"
    _normalize_research_decision(base)
    if original_action not in schema["properties"]["action"]["enum"]:
        raise ValueError("Planner returned an invalid chain research action")
    alternatives = value.get("alternative_hypotheses")
    if (not isinstance(alternatives, list) or len(alternatives) > 6 or
            not all(isinstance(item, str) and len(item) <= 600 for item in alternatives)):
        raise ValueError("Planner returned invalid alternative hypotheses")
    chain = value.get("chain")
    expected = set(schema["properties"]["chain"]["properties"])
    if not isinstance(chain, dict) or set(chain) != expected:
        raise ValueError("Planner returned an invalid chain candidate")
    if (not isinstance(chain.get("decision_ids"), list) or len(chain["decision_ids"]) > 12 or
            not all(isinstance(item, str) for item in chain["decision_ids"])):
        raise ValueError("Planner returned invalid chain decision references")
    dependencies = chain.get("dependencies")
    if not isinstance(dependencies, list) or len(dependencies) > 16:
        raise ValueError("Planner returned invalid chain dependencies")
    for dependency in dependencies:
        if (not isinstance(dependency, dict) or set(dependency) != {
                "from_decision_id", "to_decision_id", "resource_ref", "claim"} or
                any(not isinstance(dependency.get(key), str) for key in dependency)):
            raise ValueError("Planner returned a malformed chain dependency")
    if chain.get("invariant_kind") not in {"authorization", "business_logic"} or any(
            not isinstance(chain.get(key), str) for key in (
            "invariant_kind", "claim", "root_cause", "uncertainty", "final_resource_ref",
            "owner_actor", "reader_actor")):
        raise ValueError("Planner returned invalid chain fields")
    return value


@dataclass(frozen=True)
class CodexFailure:
    error_class: str
    retry_eligible: bool
    recovery: str
    exit_code: int = -1
    duration_ms: int = 0
    stdout_bytes: int = 0
    stderr_bytes: int = 0
    output_produced: bool = False
    answer_parsed: bool = False
    usage_known: bool = False
    model: str = ""
    adapter_version: str = "bb-hunter-codex-cli/v2"
    correlation_id: str = ""
    canceled: bool = False

    def metadata(self) -> dict[str, Any]:
        return asdict(self)


class CodexInvocationError(RuntimeError):
    def __init__(self, failure: CodexFailure):
        self.failure = failure
        if failure.error_class == "schema_failure":
            label = "Codex planner schema rejected"
        elif failure.error_class == "internal_tool_failure":
            label = "Codex planner internal tool failure"
        else:
            label = "Codex planner invocation failed"
        super().__init__(
            f"{label} (class={failure.error_class} "
            f"correlation_id={failure.correlation_id})")


def _recovery(error_class: str) -> str:
    if error_class == "policy_denied":
        return "terminal"
    if error_class in {"rate_limited", "transport_failure", "server_failure", "timeout"}:
        return "diagnostic_retry"
    return "operator_action"


def classify_codex_failure(stdout: str, stderr: str) -> CodexFailure:
    """Classify a CLI failure without persisting provider output.

    The boolean only records whether a later, separately authorized call may be
    reasonable. It never triggers an automatic retry: interrupted benchmark
    trials and unknown token usage must remain visible.
    """
    text = (stderr + "\n" + stdout).lower()
    patterns = (
        ("authentication_required", False, ("please log in", "login required", "failed to refresh token",
                                             "access token could not be refreshed", "authentication expired")),
        ("hardware_key_required", False, ("authorized hardware keys", "hardware key")),
        ("policy_denied", False, ("policy denied", "cybersecurity risk", "request was blocked",
                                  "codex cli denied the request")),
        ("internal_tool_failure", False, ("codex cli used its own tool",)),
        ("configuration_failure", False, ("credential broker is unavailable",
                                           "model request budget exhausted")),
        ("rate_limited", True, ("rate limit", "too many requests", "status 429", "usage limit")),
        ("model_unavailable", False, ("model is not available", "model_not_found",
                                       "unsupported model", "does not exist or you do not have access")),
        ("server_failure", True, ("status 500", "status 502", "status 503", "status 504",
                                   "internal server error", "service unavailable")),
        ("transport_failure", True, ("connection reset", "connection refused", "connection closed",
                                      "error sending request", "failed to connect", "dns error",
                                      "timed out while", "stream disconnected", "transport error")),
        ("schema_failure", False, ("invalid schema for response_format",)),
        ("configuration_failure", False, ("unexpected argument", "unknown config key",
                                           "invalid configuration", "strict config")),
    )
    for name, retry_eligible, needles in patterns:
        if any(needle in text for needle in needles):
            return CodexFailure(name, retry_eligible, _recovery(name))
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "error" or event.get("error"):
            return CodexFailure("process_exit_unknown", False, "operator_action")
    return CodexFailure("process_exit_unknown", False, "operator_action")


class CodexPlanner:
    decision_source = "model"

    _CHILD_ENV_ALLOWLIST = frozenset({
        "ALL_PROXY", "CODEX_API_KEY", "CODEX_HOME", "CURL_CA_BUNDLE", "HOME",
        "HTTP_PROXY", "HTTPS_PROXY", "LANG", "LC_ALL", "LC_CTYPE", "NO_PROXY",
        "OPENAI_API_KEY", "OPENAI_ORG_ID", "OPENAI_PROJECT_ID", "PATH",
        "REQUESTS_CA_BUNDLE", "SSL_CERT_DIR", "SSL_CERT_FILE", "TERM", "TMPDIR",
    })

    def __init__(self, timeout: int = 120, model: str | None = None):
        if not shutil.which("codex"):
            raise RuntimeError("Codex CLI is not installed")
        self.timeout = timeout
        self.model = model
        self.invocations: list[dict] = []
        self._credential_env_names: frozenset[str] = frozenset()
        self._credential_values: frozenset[str] = frozenset()

    def configure_isolation(self, *, credential_env_names: set[str],
                            credential_values: set[str]) -> None:
        """Exclude target credentials from the planner process before inference."""
        self._credential_env_names = frozenset(credential_env_names)
        self._credential_values = frozenset(value for value in credential_values if value)

    def _child_environment(self) -> dict[str, str]:
        return {
            name: value for name, value in os.environ.items()
            if name in self._CHILD_ENV_ALLOWLIST
            and name not in self._credential_env_names
            and value not in self._credential_values
        }

    def decide(self, context: dict) -> dict:
        """Select a bounded research experiment from compact observed state."""
        profile = recommend("authorization_analysis", ["conflicting_observations"]
                            if context.get("recent_experiments") else [])
        effort = {"low": "low", "moderate": "medium", "high": "high",
                  "very_high": "high", "maximum": "xhigh"}[profile["effort"]]
        schema = decision_schema()
        prompt = ("You are researching only self-owned lab resources. Choose one specific next HTTP "
                  "experiment from the declared endpoints and observed IDs, or stop. Interpret the last "
                  "actual observation and revise your hypothesis when contradicted. A 200 is not proof. "
                  "The executor will reject undeclared paths, identities and methods; it will validate "
                  "findings separately. A failed route is evidence to consider other declared routes; "
                  "do not stop after one dead end if untested routes and budget remain. "
                  "Never request shell execution. Use params as an array of name/value string objects; "
                  "use [] when no query parameters are needed. For stop, fill experiment with "
                  "empty strings and params []. Return JSON only.\n" +
                  json.dumps(context, ensure_ascii=False, separators=(",", ":")))
        return _normalize_decision(self._invoke(prompt, schema, effort))

    def _invoke(self, prompt: str, schema: dict, effort: str) -> dict:
        with tempfile.TemporaryDirectory(prefix="bb-planner-") as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            output_path = root / "answer.json"
            schema_path.write_text(json.dumps(schema))
            cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "--json",
                   "--ignore-user-config", "--ignore-rules", "--strict-config",
                   "--sandbox", "read-only", "-C", tmp,
                   "-c", "features.shell_tool=false", "-c", 'web_search="disabled"',
                   "-c", "features.multi_agent=false",
                   "-c", f'model_reasoning_effort="{effort}"',
                   "--output-schema", str(schema_path), "--output-last-message", str(output_path), "-"]
            if self.model:
                cmd[2:2] = ["--model", self.model]
            started = time.monotonic()
            correlation_id = str(uuid.uuid4())
            try:
                result = _run_codex_command(
                    cmd, input=prompt, env=self._child_environment(), timeout=self.timeout)
            except subprocess.TimeoutExpired as exc:
                stdout = exc.stdout if isinstance(exc.stdout, str) else ""
                stderr = exc.stderr if isinstance(exc.stderr, str) else ""
                failure = CodexFailure(
                    "timeout", True, "diagnostic_retry", duration_ms=int(
                        (time.monotonic() - started) * 1000),
                    stdout_bytes=len(stdout.encode()), stderr_bytes=len(stderr.encode()),
                    output_produced=output_path.is_file(), answer_parsed=False,
                    usage_known=False, model=self.model or "", correlation_id=correlation_id,
                    canceled=True)
                metric = {"effort": effort, "seconds": round(time.monotonic() - started, 3),
                          "status": "failed", "prompt_bytes": len(prompt.encode()),
                          "tool_calls": 0, **failure.metadata()}
                self.invocations.append(metric)
                raise CodexInvocationError(failure) from exc
            metric = {"effort": effort, "seconds": round(time.monotonic() - started, 3),
                      "status": "ok" if result.returncode == 0 else "failed", "exit_code": result.returncode,
                      "prompt_bytes": len(prompt.encode()), "tool_calls": 0,
                      "duration_ms": int((time.monotonic() - started) * 1000),
                      "stdout_bytes": len(result.stdout.encode()),
                      "stderr_bytes": len(result.stderr.encode()),
                      "output_produced": output_path.is_file(), "answer_parsed": False,
                      "usage_known": False, "adapter_version": "bb-hunter-codex-cli/v2",
                      "correlation_id": correlation_id, "canceled": False}
            if self.model:
                metric["model"] = self.model

            def numeric_usage(value: Any, prefix: str = "") -> dict[str, int | float]:
                values: dict[str, int | float] = {}
                if not isinstance(value, dict):
                    return values
                for key, child in value.items():
                    name = f"{prefix}.{key}" if prefix else str(key)
                    if isinstance(child, (int, float)) and not isinstance(child, bool):
                        values[name] = child
                    elif isinstance(child, dict):
                        values.update(numeric_usage(child, name))
                return values
            for line in result.stdout.splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
                    metric["usage"] = numeric_usage(event["usage"])
                    metric["usage_known"] = True
                if isinstance(event.get("model"), str):
                    metric["model"] = event["model"]
                if event.get("type") == "item.started" and isinstance(event.get("item"), dict) and \
                        event["item"].get("type") in ("command_execution", "mcp_tool_call", "web_search", "file_change"):
                    metric["tool_calls"] += 1
            if metric["tool_calls"]:
                failure = CodexFailure(
                    "internal_tool_failure", False, "operator_action",
                    exit_code=result.returncode, duration_ms=metric["duration_ms"],
                    stdout_bytes=metric["stdout_bytes"], stderr_bytes=metric["stderr_bytes"],
                    output_produced=metric["output_produced"], usage_known=metric["usage_known"],
                    model=str(metric.get("model") or ""), correlation_id=correlation_id)
                metric.update(failure.metadata())
                metric["status"] = "failed"
                self.invocations.append(metric)
                raise CodexInvocationError(failure)
            if result.returncode:
                classified = classify_codex_failure(result.stdout, result.stderr)
                failure = CodexFailure(
                    classified.error_class, classified.retry_eligible, classified.recovery,
                    exit_code=result.returncode, duration_ms=metric["duration_ms"],
                    stdout_bytes=metric["stdout_bytes"], stderr_bytes=metric["stderr_bytes"],
                    output_produced=metric["output_produced"], usage_known=metric["usage_known"],
                    model=str(metric.get("model") or ""), correlation_id=correlation_id)
                metric.update(failure.metadata())
                self.invocations.append(metric)
                raise CodexInvocationError(failure)
            if not output_path.is_file():
                failure = CodexFailure(
                    "schema_failure", False, "operator_action", exit_code=0,
                    duration_ms=metric["duration_ms"], stdout_bytes=metric["stdout_bytes"],
                    stderr_bytes=metric["stderr_bytes"], output_produced=False,
                    usage_known=metric["usage_known"], model=str(metric.get("model") or ""),
                    correlation_id=correlation_id)
                metric.update(failure.metadata())
                metric["status"] = "failed"
                self.invocations.append(metric)
                raise CodexInvocationError(failure)
            try:
                answer = json.loads(output_path.read_text())
            except ValueError as exc:
                failure = CodexFailure(
                    "schema_failure", False, "operator_action", exit_code=0,
                    duration_ms=metric["duration_ms"], stdout_bytes=metric["stdout_bytes"],
                    stderr_bytes=metric["stderr_bytes"], output_produced=True,
                    answer_parsed=False, usage_known=metric["usage_known"],
                    model=str(metric.get("model") or ""), correlation_id=correlation_id)
                metric.update(failure.metadata())
                metric["status"] = "failed"
                self.invocations.append(metric)
                raise CodexInvocationError(failure) from exc
            metric["answer_parsed"] = True
            self.invocations.append(metric)
            return answer

    def choose(self, options: list[dict], dead_ends: list[dict]) -> dict:
        if not options:
            raise ValueError("No observed options to plan")
        profile = recommend("authorization_analysis", ["conflicting_observations"] if dead_ends else [])
        effort = {"low": "low", "moderate": "medium", "high": "high",
                  "very_high": "high", "maximum": "xhigh"}[profile["effort"]]
        schema = {"type": "object", "properties": {
            "owner": {"type": "string", "enum": ["A", "B"]},
            "reader": {"type": "string", "enum": ["A", "B"]}},
            "required": ["owner", "reader"], "additionalProperties": False}
        prompt = ("Select the next independent actor comparison from the observed options. "
                  "Return only the JSON object. Do not claim a vulnerability.\n" +
                  json.dumps({"options": options, "prior_dead_ends": dead_ends}, ensure_ascii=False))
        choice = self._invoke(prompt, schema, effort)
        if choice not in options:
            raise ValueError("Planner selected an option outside observed self-owned resources")
        return choice


class CodexResearchPlanner(CodexPlanner):
    """Codex planner for generalized catalog-bound Web/API research."""

    def decide(self, context: dict) -> dict:
        profile = recommend("authorization_analysis", ["conflicting_observations"]
                            if context.get("recent_decisions") else [])
        effort = {"low": "low", "moderate": "medium", "high": "high",
                  "very_high": "high", "maximum": "xhigh"}[profile["effort"]]
        prompt = (
            "Research only the authorized local application represented by this sanitized catalog. "
            "Obey the current phase. During workflow_bootstrap, first observe legitimate collections and "
            "workflow inputs, then use discovered first-party write endpoints to create ordinary self-owned "
            "resources for both identities, and repeat relevant collection reads to observe the resulting "
            "references. During research, choose a bounded experiment or submit a candidate based on an "
            "earlier real experiment. During cleanup, use action=cleanup only for a discovered compensating "
            "operation on a resource created by that same identity, or stop if none is supported. Endpoint "
            "IDs, identity refs, methods, slot names, and resource handles must come "
            "from context. The executor privately resolves handles and credentials, rejects arbitrary "
            "paths and headers, and independently validates every candidate. In the isolated_lab profile, "
            "read-only exploration may compare any observed actor-associated handle across the authorized "
            "identities and discovered routes even when policy intent is unknown. Unknown intent remains a "
            "hypothesis. research_leads are evidence-backed handoff opportunities, not findings: use their "
            "exact decision_id/resource_ref/actor tuple for candidate submission before stopping. Seeing a "
            "handle in an actor workflow is association evidence, not proof of ownership. A status code alone "
            "is not proof. Do not submit a reverse-direction or alternate-resource candidate when the same "
            "endpoint root cause is already independently validated or a lead says covered_by_validated_root_cause. "
            "Use actual feedback, revise contradicted hypotheses, and try a distinct useful route "
            "after negative evidence. For an experiment, fill candidate fields with empty strings. For a "
            "candidate or stop, fill experiment strings with empty strings and bindings []. A cleanup action "
            "uses the experiment object and empty candidate fields. A binding uses "
            "value_type=reference with value_ref, or a typed literal with value_ref empty. Never put "
            "credentials or externally controlled URLs in literals. Return JSON only.\n" +
            json.dumps(context, ensure_ascii=False, separators=(",", ":"))
        )
        return _normalize_research_decision(self._invoke(prompt, research_decision_schema(), effort))


class CodexChainResearchPlanner(CodexPlanner):
    """Codex planner for dependency-aware stateful research in an isolated lab."""

    decision_source = "hybrid"

    def __init__(self, timeout: int = 120, model: str | None = None):
        super().__init__(timeout=timeout, model=model)
        self.routing_events: list[dict[str, Any]] = []
        self.last_decision_source = "model"

    @staticmethod
    def _empty_chain() -> dict[str, Any]:
        return {"decision_ids": [], "dependencies": [], "invariant_kind": "authorization",
                "claim": "", "root_cause": "", "uncertainty": "",
                "final_resource_ref": "", "owner_actor": "", "reader_actor": ""}

    def _routine_decision(self, context: dict) -> dict | None:
        """Route only mechanical catalog traversal; security deltas remain model-owned."""
        if (context.get("phase") != "research" or context.get("research_leads") or
                context.get("chain_opportunities") or context.get("steps_remaining", 0) <= 0):
            return None
        if any(row.get("status") in {"open", "preserved_open"}
               for row in context.get("state_transition_frontier") or []):
            return None
        from .deterministic_research import DeterministicChainResearchPlanner
        decision = DeterministicChainResearchPlanner().decide(context)
        if decision.get("action") != "experiment":
            return None
        experiment = decision.get("experiment") or {}
        actor = experiment.get("actor")
        refs = {str(row.get("value_ref")) for row in experiment.get("bindings") or []
                if row.get("value_ref")}
        if refs:
            resources = {str(row.get("handle")): row
                         for row in context.get("observation_graph", {}).get("resources") or []}
            if any(actor not in (resources.get(ref, {}).get("associated_actors") or []) for ref in refs):
                return None
        decision["alternative_hypotheses"] = []
        decision["chain"] = self._empty_chain()
        self.last_decision_source = "deterministic_preprocessing"
        source_lead_operations = {
            (str(row.get("endpoint")), str(row.get("method") or "").upper())
            for row in context.get("source_runtime_leads") or []
        }
        self.routing_events.append({
            "source": self.last_decision_source,
            "reason": ("source_runtime_observation"
                       if (str(experiment.get("endpoint")),
                           str(experiment.get("method") or "").upper()) in source_lead_operations else
                       "routine_catalog_observation" if not refs else
                       "routine_same_actor_reference_follow"),
            "steps_remaining": context.get("steps_remaining"),
        })
        return decision

    def decide(self, context: dict) -> dict:
        if context.get("phase") == "research" and context.get("steps_remaining", 0) <= 0:
            from .deterministic_research import (
                DeterministicChainResearchPlanner,
                DeterministicResearchPlanner,
            )
            concrete_lead = any(
                row.get("candidate_status") == "not_submitted"
                for row in context.get("research_leads") or []
            )
            guard = (DeterministicResearchPlanner() if concrete_lead else
                     DeterministicChainResearchPlanner() if context.get("chain_opportunities") else
                     DeterministicResearchPlanner())
            decision = guard.decide(context)
            decision.setdefault("alternative_hypotheses", [])
            decision.setdefault("chain", self._empty_chain())
            self.last_decision_source = "deterministic_budget_guard"
            self.routing_events.append({
                "source": self.last_decision_source,
                "reason": "experiment_budget_exhausted",
                "steps_remaining": 0,
                "handoff_action": decision.get("action"),
            })
            return decision
        routine = self._routine_decision(context)
        if routine is not None:
            return routine
        chain_frontier = bool(context.get("chain_opportunities"))
        signals = ["conflicting_observations"] if any(
            row.get("negative_evidence") for row in context.get("recent_decisions") or []) else []
        if chain_frontier:
            signals.append("chain_candidate")
        task = "chaining" if chain_frontier else (
            "authorization_analysis" if context.get("research_leads") else "target_modeling")
        profile = recommend(task, signals)
        effort = {"low": "low", "moderate": "medium", "high": "high",
                  "very_high": "high", "maximum": "xhigh"}[profile["effort"]]
        prompt = (
            "Research only the authorized isolated local application described by this sanitized state. "
            "Choose one catalog-bound experiment, submit a single-step candidate, submit a multi-step "
            "chain candidate, clean up, or stop. You own hypothesis generation: consider alternative "
            "authorization, state-machine, business-invariant, and cross-feature explanations without a "
            "fixed sequence. Use attack_state_frontier to connect observations, resources, operations, "
            "states, and uncertainty. state_transition_frontier is an inferred proof-gap index, not an "
            "oracle or finding: choose the actual actor, resource, operation, and bindings yourself. When "
            "a lifecycle hypothesis is promising, preserve and advance a before -> authorized transition "
            "-> after -> independent-control sequence. Compare semantic state and non-status effects, revise "
            "the hypothesis when the observed delta contradicts it, and leave unfinished proof gaps open. "
            "For every identity in affected_identities that had pre-transition access, test the same identity "
            "after the authorized transition before claiming revocation, persistence, or safety. "
            "A chain needs at least two completed experiments and an explicit "
            "ordered dependency whose resource_ref was observed by the earlier step and consumed by the "
            "later step. Do not call adjacent successes dependent without evidence. Revise after negative "
            "evidence, and prefer experiments that distinguish competing hypotheses or unlock a new state. "
            "The executor enforces scope, identities, credentials, methods, bindings, writes, recovery, and "
            "cleanup. The independent validator replays sequences and controls; neither your claim nor a "
            "2xx response is proof. Unknown policy stays uncertain and canonical confirmation is separate. "
            "chain_opportunities only index observed reference flows; decide whether they are meaningful. "
            "When submitting one, copy its exact resource_ref and use that consumed handle as "
            "final_resource_ref. When steps_remaining is zero, do not request another experiment; submit "
            "a supported candidate or stop. "
            "Record up to six plausible competing explanations in alternative_hypotheses and choose the "
            "next experiment for information value. "
            "For actions that do not use experiment or candidate, fill those fields with empty strings and "
            "arrays. For a non-chain action, use empty chain strings/arrays and authorization as the required "
            "invariant_kind placeholder. Never include credentials or URLs in literals. Return JSON only.\n" +
            json.dumps(context, ensure_ascii=False, separators=(",", ":"))
        )
        schema = chain_research_decision_schema()
        experiment = schema["properties"]["experiment"]["properties"]
        experiment["endpoint"]["enum"] = ["", *sorted({str(row["id"])
                                                         for row in context.get("endpoints") or []})]
        experiment["actor"]["enum"] = ["", "anonymous", *sorted({str(row["actor"])
                                                                    for row in context.get("identities") or []})]
        experiment["method"]["enum"] = ["", *sorted({str(method)
                                                       for row in context.get("endpoints") or []
                                                       for method in row.get("methods") or []})]
        decision = _normalize_chain_research_decision(self._invoke(prompt, schema, effort))
        self.last_decision_source = "model"
        duplicate = False
        if decision.get("action") == "experiment":
            from .research_memory import experiment_fingerprint
            fingerprint = experiment_fingerprint(decision.get("experiment") or {})
            attempted = {experiment_fingerprint(row)
                         for row in context.get("attempted_experiments") or []}
            duplicate = fingerprint in attempted
            if duplicate:
                decision = {**decision, "action": "stop",
                            "reason": "The proposed experiment duplicates preserved research memory; no repeated request was executed."}
        self.routing_events.append({
            "source": self.last_decision_source, "reason": "interpretive_research_decision",
            "task": task, "effort_profile": profile["effort"],
            "steps_remaining": context.get("steps_remaining"),
            "duplicate_experiment_suppressed": duplicate,
        })
        return decision
