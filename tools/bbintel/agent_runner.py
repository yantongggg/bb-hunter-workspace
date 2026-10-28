"""Codex CLI planner returning structured intentions, never executable commands."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from .reasoning import recommend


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
        "claim": {"type": "string"}},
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


def _schema_diagnostic(stdout: str, stderr: str) -> str | None:
    output = stderr + "\n" + stdout
    marker = "Invalid schema for response_format"
    if marker not in output:
        return None
    return output[output.index(marker):output.index(marker) + 500].strip()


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
            try:
                result = subprocess.run(cmd, input=prompt, text=True, capture_output=True,
                                        env=self._child_environment(),
                                        timeout=self.timeout, check=False)
            except subprocess.TimeoutExpired as exc:
                self.invocations.append({"effort": effort, "seconds": round(time.monotonic() - started, 3),
                                         "status": "timeout", "prompt_bytes": len(prompt.encode())})
                raise RuntimeError("Codex planner timed out") from exc
            metric = {"effort": effort, "seconds": round(time.monotonic() - started, 3),
                      "status": "ok" if result.returncode == 0 else "failed", "exit_code": result.returncode,
                      "prompt_bytes": len(prompt.encode()), "tool_calls": 0}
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
                if isinstance(event.get("model"), str):
                    metric["model"] = event["model"]
                if event.get("type") == "item.started" and isinstance(event.get("item"), dict) and \
                        event["item"].get("type") in ("command_execution", "mcp_tool_call", "web_search", "file_change"):
                    metric["tool_calls"] += 1
            if metric["tool_calls"]:
                metric["status"] = "rejected_tool_use"
            diagnostic = _schema_diagnostic(result.stdout, result.stderr) if result.returncode else None
            if diagnostic:
                metric["status"] = "invalid_schema"
                metric["diagnostic"] = diagnostic
            self.invocations.append(metric)
            if metric["tool_calls"]:
                raise RuntimeError("Codex planner attempted a tool call; this decision is invalid")
            if diagnostic:
                raise RuntimeError("Codex planner schema rejected: " + diagnostic)
            if result.returncode != 0 or not output_path.is_file():
                raise RuntimeError(f"Codex planner invocation failed (exit {result.returncode}); no experiment was selected")
            try:
                return json.loads(output_path.read_text())
            except ValueError as exc:
                raise RuntimeError("Codex planner returned invalid JSON") from exc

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
