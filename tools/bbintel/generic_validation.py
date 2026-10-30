"""Independent target-agnostic comparisons for model-submitted candidates."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from .experiment import ExperimentExecutor
from .observations import ObservationGraph


_SECRET = re.compile(r"token|secret|password|cookie|authorization|session|api[_-]?key", re.I)
_VOLATILE = re.compile(r"time|timestamp|nonce|request[_-]?id|trace|date|expires|duration", re.I)
_IDENTIFIER = re.compile(r"(?:^id$|[_-]id$|Id$|uuid$|guid$|vin$|slug$|ref$|number$|code$)", re.I)


def _hash_value(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def response_profile(result: dict[str, Any]) -> dict[str, Any]:
    text = result.pop("_response_text")
    try:
        body = json.loads(text)
    except (TypeError, ValueError):
        body = None
    scalars: dict[str, str] = {}
    fields: dict[str, str] = {}

    def walk(value: Any, parts: list[str], depth: int = 0) -> None:
        if depth > 8 or len(scalars) >= 400:
            return
        if isinstance(value, dict):
            for key, child in list(value.items())[:100]:
                if isinstance(key, str):
                    walk(child, [*parts, key], depth + 1)
            return
        if isinstance(value, list):
            for index, child in enumerate(value[:50]):
                walk(child, [*parts, str(index)], depth + 1)
            return
        field = next((part for part in reversed(parts) if not part.isdigit()), "$")
        if _SECRET.search(field) or _VOLATILE.search(field):
            return
        pointer = "/" + "/".join(parts)
        scalars[pointer] = _hash_value(value)
        fields[pointer] = field

    if body is not None:
        walk(body, [])
    return {
        "request": result["request"], "status": result["observation"]["status"],
        "response_sha256": result["observation"]["response_sha256"],
        "json_kind": result["observation"]["json_kind"], "scalar_hashes": scalars,
        "field_names": fields,
    }


def _stable(left: dict[str, Any], right: dict[str, Any]) -> dict[str, str]:
    return {path: digest for path, digest in left["scalar_hashes"].items()
            if right["scalar_hashes"].get(path) == digest}


def _overlap(stable: dict[str, str], other: dict[str, Any]) -> float:
    if not stable:
        return 0.0
    return sum(other["scalar_hashes"].get(path) == digest for path, digest in stable.items()) / len(stable)


def _contains_hash(profile: dict[str, Any], digest: str) -> bool:
    return digest in profile["scalar_hashes"].values()


def _replace_ref(intention: dict[str, Any], old: str, new: str) -> dict[str, Any]:
    return {**intention, "bindings": [
        {**binding, "value_ref": new if binding.get("value_ref") == old else binding.get("value_ref", "")}
        for binding in intention.get("bindings") or []
    ]}


class IndependentComparisonValidator:
    """Validate a candidate without trusting model claims or fixed status codes."""

    def __init__(self, executor: ExperimentExecutor, graph: ObservationGraph, *,
                 allow_inferred_policy: bool = False):
        self.executor = executor
        self.graph = graph
        self.allow_inferred_policy = allow_inferred_policy

    def validate(self, candidate: dict[str, Any], experiment: dict[str, Any]) -> dict[str, Any]:
        if str(experiment.get("method") or "").upper() not in {"GET", "HEAD"}:
            return self._inconclusive(["state_changing_candidate_requires_persisted_effect_validator"])
        endpoint = self.executor.catalog.get(str(experiment.get("endpoint") or ""))
        declared_policy = (endpoint.get("access_intent") == "owner_only" and
                           bool(endpoint.get("access_intent_evidence")))
        if not declared_policy and not self.allow_inferred_policy:
            return self._inconclusive(["access_intent_owner_only"])
        resource_ref = str(candidate.get("resource_ref") or "")
        owner = str(candidate.get("owner_actor") or "")
        reader = str(candidate.get("reader_actor") or "")
        if resource_ref not in {binding.get("value_ref") for binding in experiment.get("bindings") or []}:
            return self._inconclusive(["candidate_resource_not_in_experiment"])
        resource = self.graph.resource(resource_ref)
        if owner not in resource["associated_actors"] or reader == owner or reader not in self.executor.auth.actors():
            return self._inconclusive(["actor_association_not_established"])
        counterpart = self.graph.counterpart(resource_ref, reader)
        if counterpart is None:
            return self._inconclusive(["legitimate_reader_control_missing"])

        base = {**experiment, "actor": owner}
        delta = {**experiment, "actor": reader}
        negative = {**_replace_ref(experiment, resource_ref, counterpart), "actor": reader}
        public = {**experiment, "actor": "anonymous"}
        roles: dict[str, dict[str, Any]] = {}
        roles["baseline"] = response_profile(self.executor.execute(base, replay=True, legitimate_workflow=True))
        roles["baseline_repeat"] = response_profile(self.executor.execute(base, replay=True, legitimate_workflow=True))
        roles["delta"] = response_profile(self.executor.execute(delta, replay=True, legitimate_workflow=False))
        roles["negative_control"] = response_profile(self.executor.execute(negative, replay=True, legitimate_workflow=True))
        roles["public_control"] = response_profile(self.executor.execute(public, replay=True, legitimate_workflow=False))
        roles["reproduction"] = response_profile(self.executor.execute(delta, replay=True, legitimate_workflow=False))

        stable = _stable(roles["baseline"], roles["baseline_repeat"])
        target_hash = _hash_value(self.graph.resolve(resource_ref))
        counterpart_hash = _hash_value(self.graph.resolve(counterpart))
        delta_overlap = _overlap(stable, roles["delta"])
        reproduction_overlap = _overlap(stable, roles["reproduction"])
        public_overlap = _overlap(stable, roles["public_control"])
        negative_overlap = _overlap(stable, roles["negative_control"])
        target_in_baseline = _contains_hash(roles["baseline"], target_hash)
        delta_matches = ((target_in_baseline and _contains_hash(roles["delta"], target_hash)) or
                         roles["delta"]["response_sha256"] == roles["baseline"]["response_sha256"] or
                         delta_overlap >= 0.7)
        reproduction_matches = ((target_in_baseline and _contains_hash(roles["reproduction"], target_hash)) or
                                roles["reproduction"]["response_sha256"] == roles["delta"]["response_sha256"] or
                                reproduction_overlap >= 0.7)
        negative_distinct = ((_contains_hash(roles["negative_control"], counterpart_hash) and
                              not _contains_hash(roles["negative_control"], target_hash)) or
                             negative_overlap < 0.5)
        public_distinct = (not _contains_hash(roles["public_control"], target_hash) and public_overlap < 0.5 and
                           roles["public_control"]["response_sha256"] != roles["delta"]["response_sha256"])
        effect_paths = [path for path, digest in stable.items()
                        if not _IDENTIFIER.search(roles["baseline"]["field_names"].get(path, "")) and
                        roles["delta"]["scalar_hashes"].get(path) == digest and
                        roles["reproduction"]["scalar_hashes"].get(path) == digest and
                        roles["negative_control"]["scalar_hashes"].get(path) != digest and
                        roles["public_control"]["scalar_hashes"].get(path) != digest]
        checks = {
            "scope_enforced": True,
            "two_distinct_identities": self.executor.auth.group_for(owner) != self.executor.auth.group_for(reader),
            "actor_scoped_workflows": owner in resource["associated_actors"] and
                                      reader in self.graph.resource(counterpart)["associated_actors"],
            "stable_legitimate_baseline": bool(stable),
            "single_actor_delta": True,
            "delta_matches_owner_resource": delta_matches,
            "reader_control_is_distinct": negative_distinct,
            "public_control_is_distinct": public_distinct,
            "non_status_effect": bool(effect_paths),
            "separate_reproduction": reproduction_matches,
            "model_claim_not_evidence": True,
        }
        missing = [name for name, passed in checks.items() if not passed]
        sanitized_roles = {role: {
            "actor": profile["request"]["actor"], "method": profile["request"]["method"],
            "path": profile["request"]["path"], "status": profile["status"],
            "response_sha256": profile["response_sha256"], "json_kind": profile["json_kind"],
            "safe_scalar_count": len(profile["scalar_hashes"]),
        } for role, profile in roles.items()}
        independently_validated = not missing
        return {
            "verdict": "pending_canonical_confirmation" if independently_validated else "inconclusive",
            "verified": False, "independently_validated": independently_validated,
            "policy_intent_status": "declared_owner_only" if declared_policy else "unknown",
            "policy_hypothesis_basis": ("independent_policy_evidence" if declared_policy else
                                        "actor_scoped_workflows_and_independent_controls"),
            "checks": checks, "missing": missing, "effect_paths": effect_paths[:20],
            "roles": sanitized_roles, "resource_ref": resource_ref,
            "counterpart_ref": counterpart,
            "root_cause_key": experiment["endpoint"] + ":cross_identity_reference",
            "canonical_confirmation": {
                "status": "required",
                "process": "persisted hypothesis plus linked evidence through gate_confirmation and confirm_finding",
            },
            "note": "Independent controls validate the candidate, but only the canonical evidence gate can confirm a finding.",
        }

    @staticmethod
    def _inconclusive(missing: list[str]) -> dict[str, Any]:
        return {"verdict": "inconclusive", "verified": False,
                "independently_validated": False, "checks": {},
                "missing": missing, "effect_paths": [], "roles": {},
                "canonical_confirmation": {"status": "not_eligible"},
                "note": "The candidate lacks independently established controls."}
