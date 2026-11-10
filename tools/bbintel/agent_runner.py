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
from .model_budget import ModelBudgetLedger, ModelBudgetPolicy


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


def partnership_properties() -> dict:
    return {'partnership': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'id': {'type': 'string'}, 'version': {'type': 'integer'},
        'action': {'type': 'string', 'enum': ['USE', 'SKIP', 'DEFER']}, 'reason': {'type': 'string'}},
        'required': ['id', 'version', 'action', 'reason'], 'additionalProperties': False}},
        'research_question': {'type': 'string'}}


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
        "experiment": experiment, "candidate": candidate, **partnership_properties()},
        "required": ["action", "hypothesis", "reason", "expected_invariant",
                     "negative_control", "experiment", "candidate", "partnership", "research_question"],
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
    if isinstance(value, dict):
        value = {"partnership": [], "research_question": "", **value}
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
    if isinstance(value, dict):
        value = {"partnership": [], "research_question": "", **value}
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

    def __init__(self, timeout: int = 120, model: str | None = None, *,
                 budget_policy: ModelBudgetPolicy | None = None,
                 budget_path: Path | None = None):
        if not shutil.which("codex"):
            raise RuntimeError("Codex CLI is not installed")
        self.timeout = timeout
        self.model = model
        self.invocations: list[dict] = []
        if (budget_policy is None) != (budget_path is None):
            raise ValueError("budget_policy and budget_path must be configured together")
        self.model_budget = ModelBudgetLedger(budget_path, budget_policy) \
            if budget_policy is not None and budget_path is not None else None
        self._credential_env_names: frozenset[str] = frozenset()
        self._credential_values: frozenset[str] = frozenset()

    def budget_snapshot(self) -> dict[str, Any] | None:
        return self.model_budget.snapshot() if self.model_budget else None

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
        reservation = self.model_budget.reserve(prompt_bytes=len(prompt.encode())) \
            if self.model_budget else None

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

        def usage_events(stdout: str | bytes | None) -> list[dict[str, int | float]]:
            if isinstance(stdout, bytes):
                stdout = stdout.decode(errors="replace")
            events = []
            for line in (stdout or "").splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
                    events.append(numeric_usage(event["usage"]))
            return events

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
                events = usage_events(exc.stdout)
                combined: dict[str, int | float] = {}
                for event_usage in events:
                    for key, value in event_usage.items():
                        combined[key] = combined.get(key, 0) + value
                settlement = self.model_budget.settle(
                    reservation["reservation_id"], usage_events=events, status="timeout") \
                    if self.model_budget and reservation else None
                self.invocations.append({
                    "effort": effort, "seconds": round(time.monotonic() - started, 3),
                    "status": "timeout", "prompt_bytes": len(prompt.encode()),
                    "usage_event_count": len(events), "upstream_request_count": "unknown",
                    "usage_status": (settlement or {}).get("usage_status", "unknown"),
                    **({"usage": combined} if combined else {}),
                    **({"budget": settlement} if settlement else {}),
                })
                raise RuntimeError("Codex planner timed out") from exc
            metric = {"effort": effort, "seconds": round(time.monotonic() - started, 3),
                      "status": "ok" if result.returncode == 0 else "failed", "exit_code": result.returncode,
                      "prompt_bytes": len(prompt.encode()), "tool_calls": 0}
            if self.model:
                metric["model"] = self.model

            events = usage_events(result.stdout)
            for line in result.stdout.splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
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
            if events:
                combined: dict[str, int | float] = {}
                for event_usage in events:
                    for key, value in event_usage.items():
                        combined[key] = combined.get(key, 0) + value
                metric["usage"] = combined
            metric["usage_event_count"] = len(events)
            metric["upstream_request_count"] = "unknown"
            settlement = self.model_budget.settle(
                reservation["reservation_id"], usage_events=events, status=metric["status"]) \
                if self.model_budget and reservation else None
            metric["usage_status"] = (settlement or {}).get(
                "usage_status", "reported" if events else "unknown")
            if settlement:
                metric["budget"] = settlement
                if metric["status"] == "ok" and settlement["usage_status"] != "reported":
                    metric["status"] = "ok_unknown_usage"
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


class _CodexChainResearchPlannerBase(CodexPlanner):
    """Codex planner for dependency-aware stateful research in an isolated lab."""

    decision_source = "hybrid"

    def __init__(self, timeout: int = 120, model: str | None = None, *,
                 budget_policy: ModelBudgetPolicy | None = None,
                 budget_path: Path | None = None):
        super().__init__(timeout=timeout, model=model,
                         budget_policy=budget_policy, budget_path=budget_path)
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
        self.routing_events.append({
            "source": self.last_decision_source,
            "reason": "routine_catalog_observation" if not refs else "routine_same_actor_reference_follow",
            "steps_remaining": context.get("steps_remaining"),
        })
        return decision


class CodexChainResearchPlanner(_CodexChainResearchPlannerBase):
    """Codex planner for dependency-aware stateful research in an isolated lab."""

    def decide(self, context: dict) -> dict:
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
            "states, and uncertainty. A chain needs at least two completed experiments and an explicit "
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


class CodexEvidenceGapResearchPlanner(CodexChainResearchPlanner):
    """Opt-in Phase 5 planner; execution and validation boundaries remain unchanged."""

    evidence_gap_enabled = True
