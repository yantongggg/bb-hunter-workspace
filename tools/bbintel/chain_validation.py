"""Independent validation for model-proposed multi-step research chains."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from .experiment import ExperimentExecutor
from .generic_validation import IndependentComparisonValidator, response_profile


_IDENTIFIER = re.compile(r"(?:^id$|[_-]id$|Id$|uuid$|guid$|vin$|slug$|ref$|number$|code$)", re.I)
_STATE_FIELD = re.compile(r"state|status|phase|stage", re.I)
_REQUIRED_STATE_FIELD = re.compile(r"required|expected|allowed|prerequisite", re.I)


def _replace_ref(intention: dict[str, Any], old: str, new: str) -> dict[str, Any]:
    return {**intention, "bindings": [
        {**binding, "value_ref": new if binding.get("value_ref") == old else binding.get("value_ref", "")}
        for binding in intention.get("bindings") or []
    ]}


def _root_key(candidate: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    material = {
        "endpoints": [row.get("experiment", {}).get("endpoint") for row in rows],
        "methods": [row.get("experiment", {}).get("method") for row in rows],
        "invariant_kind": candidate.get("invariant_kind"),
    }
    raw = json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "chain:" + hashlib.sha256(raw.encode()).hexdigest()[:20]


class IndependentChainValidator:
    """Replay a dependency sequence and challenge the final effect independently."""

    def __init__(self, executor: ExperimentExecutor,
                 comparison: IndependentComparisonValidator):
        self.executor = executor
        self.comparison = comparison

    def validate(self, candidate: dict[str, Any], decisions: list[dict[str, Any]]) -> dict[str, Any]:
        decision_ids = candidate.get("decision_ids") or []
        by_id = {str(row.get("id") or ""): row for row in decisions}
        rows = [by_id.get(str(ident)) for ident in decision_ids]
        if len(decision_ids) < 2 or len(set(decision_ids)) != len(decision_ids):
            return self._inconclusive(["distinct_multi_step_sequence"])
        if any(row is None or row.get("action") != "experiment" for row in rows):
            return self._inconclusive(["completed_experiment_sequence"])
        completed = [row for row in rows if row is not None]
        indexes = [decisions.index(row) for row in completed]
        ordered = indexes == sorted(indexes)
        dependencies = candidate.get("dependencies") or []
        dependency_checks = []
        selected_ids = set(decision_ids)
        for dependency in dependencies:
            source = by_id.get(str(dependency.get("from_decision_id") or ""))
            target = by_id.get(str(dependency.get("to_decision_id") or ""))
            resource_ref = str(dependency.get("resource_ref") or "")
            source_handles = set((source or {}).get("observation", {}).get("resource_handles") or [])
            target_refs = set((target or {}).get("experiment", {}).get("resource_refs") or [])
            dependency_checks.append({
                "from_decision_id": dependency.get("from_decision_id"),
                "to_decision_id": dependency.get("to_decision_id"),
                "resource_ref": resource_ref,
                "source_observed": resource_ref in source_handles,
                "target_consumed": resource_ref in target_refs,
                "ordered": bool(source and target and decisions.index(source) < decisions.index(target)),
                "within_sequence": bool(source and target and
                                        str(source.get("id")) in selected_ids and
                                        str(target.get("id")) in selected_ids),
            })
        dependency_graph: dict[str, set[str]] = {}
        for dependency in dependency_checks:
            if all(dependency.get(name) for name in (
                    "source_observed", "target_consumed", "ordered", "within_sequence")):
                dependency_graph.setdefault(str(dependency["from_decision_id"]), set()).add(
                    str(dependency["to_decision_id"]))

        final_id = str(decision_ids[-1])

        def reaches_final(origin: str) -> bool:
            frontier, seen = [origin], set()
            while frontier:
                current = frontier.pop()
                if current == final_id:
                    return True
                if current in seen:
                    continue
                seen.add(current)
                frontier.extend(dependency_graph.get(current, set()))
            return False

        complete_dependencies = (
            bool(dependencies) and
            all(row["source_observed"] and row["target_consumed"] and row["ordered"] and
                row["within_sequence"] for row in dependency_checks) and
            all(reaches_final(str(ident)) for ident in decision_ids[:-1])
        )

        replay_roles = []
        prerequisite_profiles: list[dict[str, Any]] = []
        replay_matches = True
        for row in completed[:-1]:
            experiment = row["experiment"]
            legitimate = not any(
                experiment.get("actor") not in self.executor.graph.resource(ref).get("associated_actors", [])
                for ref in experiment.get("resource_refs") or []
            )
            try:
                replay = self.executor.execute(
                    experiment, replay=True, legitimate_workflow=legitimate)
                replay_profile = response_profile(replay)
            except ValueError:
                replay_matches = False
                break
            replay_roles.append({
                "decision_id": row["id"], "actor": experiment.get("actor"),
                "endpoint": experiment.get("endpoint"), "method": experiment.get("method"),
                "status": replay_profile.get("status"),
                "response_sha256": replay_profile.get("response_sha256"),
                "matches_original": (
                    replay_profile.get("response_sha256") ==
                    row.get("observation", {}).get("response_sha256")
                ),
            })
            prerequisite_profiles.append(replay_profile)
            replay_matches = replay_matches and replay_roles[-1]["matches_original"]

        final = completed[-1]
        comparison_candidate = {
            "resource_ref": str(candidate.get("final_resource_ref") or ""),
            "owner_actor": str(candidate.get("owner_actor") or ""),
            "reader_actor": str(candidate.get("reader_actor") or ""),
        }
        if candidate.get("invariant_kind") == "business_logic":
            final_validation = self._validate_business(
                comparison_candidate, final["experiment"], prerequisite_profiles)
        else:
            final_validation = self.comparison.validate(comparison_candidate, final["experiment"])
        final_checks = final_validation.get("checks") or {}
        final_resource_bound = comparison_candidate["resource_ref"] in set(
            final.get("experiment", {}).get("resource_refs") or [])
        checks = {
            "scope_enforced": True,
            "distinct_multi_step_sequence": len(completed) >= 2,
            "ordered_sequence": ordered,
            "dependency_evidence_complete": complete_dependencies,
            "final_resource_bound": final_resource_bound,
            "reproducible_sequence": replay_matches and
                                     bool(final_checks.get("separate_reproduction")),
            "verified_state_transitions": complete_dependencies and
                                          bool(final_checks.get("non_status_effect")) and
                                          (candidate.get("invariant_kind") != "business_logic" or
                                           bool(final_checks.get("state_field_changed"))),
            "positive_control": bool(final_checks.get("stable_legitimate_baseline")),
            "negative_control": bool(final_checks.get("reader_control_is_distinct")),
            "counterfactual_distinct": bool(final_checks.get("reader_control_is_distinct") and
                                            final_checks.get("public_control_is_distinct")),
            "non_status_effect": bool(final_checks.get("non_status_effect")),
            "model_claim_not_evidence": True,
        }
        missing = [name for name, value in checks.items() if not value]
        independently_validated = not missing and bool(final_validation.get("independently_validated"))
        return {
            "verdict": "pending_canonical_confirmation" if independently_validated else "inconclusive",
            "status": "reproduced" if independently_validated else
                      "partially_validated" if complete_dependencies else "hypothetical",
            "verified": False, "independently_validated": independently_validated,
            "checks": checks, "missing": missing,
            "dependency_evidence": dependency_checks,
            "sequence_replay": replay_roles,
            "final_validation": final_validation,
            "root_cause_key": _root_key(candidate, completed),
            "uncertainty": {
                "policy_intent": final_validation.get("policy_intent_status", "unknown"),
                "model_statement": str(candidate.get("uncertainty") or "")[:600],
                "canonical_confirmation": "required",
            },
            "canonical_confirmation": {
                "status": "required" if independently_validated else "not_eligible",
                "note": "Independent chain reproduction cannot confirm a canonical finding.",
            },
        }

    def _validate_business(self, candidate: dict[str, str],
                           experiment: dict[str, Any],
                           prerequisite_profiles: list[dict[str, Any]]) -> dict[str, Any]:
        resource_ref = candidate["resource_ref"]
        actor = candidate["owner_actor"]
        if resource_ref not in set(experiment.get("resource_refs") or []):
            return self._inconclusive(["final_resource_not_bound"])
        if actor != experiment.get("actor") or actor not in self.executor.auth.actors():
            return self._inconclusive(["business_actor_not_established"])
        control_actor = next((name for name in self.executor.auth.actors() if name != actor), None)
        counterpart = self.executor.graph.counterpart(resource_ref, str(control_actor or "")) \
            if control_actor else None
        if counterpart is None:
            return self._inconclusive(["counterfactual_resource_missing"])
        intentions = {
            "positive": experiment,
            "reproduction": experiment,
            "counterfactual": {**_replace_ref(experiment, resource_ref, counterpart), "actor": actor},
            "public": {**experiment, "actor": "anonymous"},
        }
        profiles = {name: response_profile(self.executor.execute(
            intention, replay=True,
            legitimate_workflow=name in {"positive", "reproduction"},
        )) for name, intention in intentions.items()}
        positive, reproduction = profiles["positive"], profiles["reproduction"]
        stable = {path: digest for path, digest in positive["scalar_hashes"].items()
                  if reproduction["scalar_hashes"].get(path) == digest}
        effect_paths = [path for path, digest in stable.items()
                        if not _IDENTIFIER.search(positive["field_names"].get(path, "")) and
                        profiles["counterfactual"]["scalar_hashes"].get(path) != digest and
                        profiles["public"]["scalar_hashes"].get(path) != digest]
        state_transitions = []
        unsatisfied_preconditions = []
        for source in prerequisite_profiles:
            required = [(path, digest, source["field_names"].get(path, ""))
                        for path, digest in source["scalar_hashes"].items()
                        if (_STATE_FIELD.search(source["field_names"].get(path, "")) and
                            _REQUIRED_STATE_FIELD.search(source["field_names"].get(path, "")))]
            current = [(path, digest, source["field_names"].get(path, ""))
                       for path, digest in source["scalar_hashes"].items()
                       if (_STATE_FIELD.search(source["field_names"].get(path, "")) and
                           not _REQUIRED_STATE_FIELD.search(source["field_names"].get(path, "")))]
            for required_path, required_digest, required_field in required:
                for current_path, current_digest, current_field in current:
                    if required_digest != current_digest:
                        unsatisfied_preconditions.append({
                            "required_field": required_field, "required_path": required_path,
                            "current_field": current_field, "current_path": current_path,
                        })
            for source_path, source_digest in source["scalar_hashes"].items():
                field = source["field_names"].get(source_path, "")
                if not _STATE_FIELD.search(field):
                    continue
                for final_path, final_digest in positive["scalar_hashes"].items():
                    if (positive["field_names"].get(final_path) == field and
                            source_digest != final_digest):
                        state_transitions.append({
                            "field": field, "source_path": source_path,
                            "final_path": final_path,
                        })
        counterfactual_distinct = (
            profiles["counterfactual"]["response_sha256"] != positive["response_sha256"] and
            profiles["counterfactual"]["status"] != positive["status"]
        )
        public_distinct = profiles["public"]["response_sha256"] != positive["response_sha256"]
        checks = {
            "stable_legitimate_baseline": bool(stable) and positive["status"] < 400,
            "separate_reproduction": reproduction["response_sha256"] == positive["response_sha256"],
            "reader_control_is_distinct": counterfactual_distinct,
            "public_control_is_distinct": public_distinct,
            "non_status_effect": bool(effect_paths),
            "state_field_changed": bool(state_transitions),
            "unsatisfied_precondition_observed": bool(unsatisfied_preconditions),
            "model_claim_not_evidence": True,
        }
        missing = [name for name, value in checks.items() if not value]
        roles = {name: {
            "actor": profile["request"]["actor"], "method": profile["request"]["method"],
            "path": profile["request"]["path"], "status": profile["status"],
            "response_sha256": profile["response_sha256"],
            "safe_scalar_count": len(profile["scalar_hashes"]),
        } for name, profile in profiles.items()}
        validated = not missing
        return {
            "verdict": "pending_canonical_confirmation" if validated else "inconclusive",
            "verified": False, "independently_validated": validated,
            "policy_intent_status": "unknown", "checks": checks, "missing": missing,
            "effect_paths": effect_paths[:20], "roles": roles,
            "state_transitions": state_transitions[:20],
            "unsatisfied_preconditions": unsatisfied_preconditions[:20],
            "resource_ref": resource_ref, "counterpart_ref": counterpart,
            "canonical_confirmation": {"status": "required" if validated else "not_eligible"},
        }

    @staticmethod
    def _inconclusive(missing: list[str]) -> dict[str, Any]:
        return {
            "verdict": "inconclusive", "status": "hypothetical", "verified": False,
            "independently_validated": False, "checks": {}, "missing": missing,
            "dependency_evidence": [], "sequence_replay": [], "final_validation": {},
            "root_cause_key": "", "uncertainty": {"policy_intent": "unknown",
                                                       "canonical_confirmation": "not_eligible"},
            "canonical_confirmation": {"status": "not_eligible"},
        }
