"""Conservative, read-only hypothesis applicability screening.

This ranks *research leads*, never confirms a security issue or authorizes HTTP.
Historical CVEs/techniques are analogy seeds, not target evidence.
"""
from __future__ import annotations

from typing import Any


TERMINAL = {"confirmed", "disproved", "out-of-scope", "duplicate-suspect"}
IMPACT_CLASSES = {"read", "write", "export", "tenant", "admin", "money", "identity", "ssrf"}
STATE_DELTAS = {"skip_step", "stale_quote", "replay_reward", "race_idempotency"}
AUTH_DELTAS = {"id_swap", "tenant_isolation", "nested_parent", "bfla_privileged", "list_vs_detail"}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _scope_precondition(model: dict, scope: dict | None) -> bool:
    # Screening is not the execution scope check; the HTTP transport still
    # calls require_authorized_execution for each real request.
    if model.get("platform") == "lab":
        return True
    return bool(scope and scope.get("source_kind") in {
        "official-program-url", "official-brief-file",
    } and scope.get("retrieval_status") in {"recorded", "fetched_public"}
        and scope.get("in_scope"))


def _matching_endpoints(hyp: dict, model: dict) -> list[dict]:
    context = hyp.get("target_context") or {}
    target_path = str(context.get("endpoint") or "")
    target_method = str(context.get("method") or "").upper()
    object_type = str(hyp.get("object_type") or "")
    matches = []
    for ep in model.get("endpoints") or []:
        path = str(ep.get("path") or "")
        if target_path:
            if path != target_path:
                continue
            if target_method and str(ep.get("method") or "").upper() != target_method:
                continue
            declared_types = ep.get("object_types") or []
            if object_type and declared_types and object_type not in declared_types:
                continue
        elif not object_type or object_type not in (ep.get("object_types") or []):
            continue
        matches.append(ep)
    return matches


def _boundary_supported(hyp: dict, model: dict, endpoints: list[dict]) -> tuple[bool, str]:
    delta = str(hyp.get("delta") or "")
    actors = model.get("actors") or []
    if delta in AUTH_DELTAS and len(actors) < 2:
        return False, "missing_distinct_test_identities"
    if delta in {"id_swap", "nested_parent"} and not any(
        "{" in str(ep.get("path") or "") or
        any(x != "none" for x in (ep.get("id_locations") or []))
        for ep in endpoints
    ):
        return False, "no_object_identifier_surface"
    if delta in STATE_DELTAS and not model.get("workflows"):
        return False, "no_workflow_precondition"
    if delta == "graphql_node" and not any(
        "graphql" in str(ep.get("path") or "").lower() for ep in endpoints
    ):
        return False, "no_graphql_surface"
    if delta == "ssrf_webhook" and not any(
        ep.get("side_effect") == "webhook"
        or any(x in str(ep.get("path") or "").lower() for x in ("webhook", "callback"))
        for ep in endpoints
    ):
        return False, "no_outbound_callback_surface"
    if hyp.get("operation") == "cross" and not model.get("cross_feature"):
        return False, "no_cross_feature_relationship"
    return True, ""


def _experiment_feasible(hyp: dict, endpoints: list[dict]) -> bool:
    operation = str(hyp.get("operation") or "")
    delta = str(hyp.get("delta") or "")
    mutating = operation in {"create", "update", "delete", "transition", "privileged"} or delta in {
        "method_swap", "mass_assignment", "race_idempotency", "skip_step", "replay_reward",
        "stale_quote", "body_id_override",
    }
    if not mutating and any(str(ep.get("method") or "").upper() in {"GET", "HEAD"} for ep in endpoints):
        return True
    # Mutation is never inferred safe from a model's enthusiasm or testability
    # score. Explicit owner-controlled setup and verified cleanup are needed.
    plan = hyp.get("safe_test_plan") or {}
    return (isinstance(plan, dict) and plan.get("owner_controlled") is True
            and plan.get("cleanup_verified") is True
            and isinstance(plan.get("max_requests"), int)
            and not isinstance(plan.get("max_requests"), bool)
            and 0 < plan["max_requests"] <= 10)


def _observed_refs(hyp: dict, endpoints: list[dict]) -> list[str]:
    refs = []
    linked_paths = {str(ep.get("path") or "") for ep in endpoints}
    linked_case_ids = {str(ep.get("case_id")) for ep in endpoints if ep.get("case_id")}
    # An observed flag is a lead source, not independent proof of impact.
    for ep in endpoints:
        if ep.get("observed") is True:
            ident = str(ep.get("id") or (ep.get("method") or "") + " " + (ep.get("path") or ""))
            refs.append("model-observed-endpoint:" + ident)
    for obs in hyp.get("observations") or []:
        if not isinstance(obs, dict):
            continue
        linked = ((obs.get("endpoint") in linked_paths) if obs.get("endpoint")
                  else str(obs.get("case_id")) in linked_case_ids)
        if obs.get("supports") is True and obs.get("run") and obs.get("case_id") and linked:
            refs.append("recorded-observation:" + str(obs["run"]) + "/" + str(obs["case_id"]))
    return list(dict.fromkeys(refs))


def evaluate(hyp: dict, model: dict, technique: dict | None = None,
             *, scope: dict | None = None) -> dict[str, Any]:
    """Check eligibility for a *research queue*, never vulnerability validity."""
    technique = technique or {}
    reasons = []
    endpoints = _matching_endpoints(hyp, model)
    observed = _observed_refs(hyp, endpoints)

    if not _scope_precondition(model, scope) or hyp.get("in_scope") is False:
        reasons.append("scope_not_verified_for_queue")
    if hyp.get("status") in TERMINAL:
        reasons.append("terminal_hypothesis_status")
    if hyp.get("contradicting_evidence") or any(
        isinstance(o, dict) and (o.get("contradicts") or o.get("matches_fp"))
        for o in hyp.get("observations") or []
    ):
        reasons.append("contradicting_evidence_requires_review")
    if not endpoints:
        reasons.append("no_target_specific_endpoint")
    supported, why = _boundary_supported(hyp, model, endpoints)
    if not supported:
        reasons.append(why)
    if not observed:
        reasons.append("no_recorded_target_observation")
    if not (str(hyp.get("expected_behavior") or technique.get("expected_behavior") or "").strip()):
        reasons.append("security_invariant_not_stated")
    if not ((hyp.get("distinguishing_tests") or technique.get("validation_strategy"))
            and (hyp.get("negative_controls") or technique.get("negative_controls"))):
        reasons.append("no_falsification_and_negative_control")
    if not _experiment_feasible(hyp, endpoints):
        reasons.append("no_bounded_safe_experiment")
    if hyp.get("impact_class") not in IMPACT_CLASSES:
        reasons.append("no_concrete_security_effect_class")

    fingerprint = "|".join((
        str(hyp.get("delta") or ""),
        str(hyp.get("object_type") or ""),
        str(hyp.get("operation") or ""),
        str((hyp.get("target_context") or {}).get("endpoint") or ""),
    ))
    # A score is an ordering heuristic, not a probability or proof.
    priority = round(float(hyp.get("score") or 0) + min(len(observed), 3) * 0.05, 4)
    return {
        "id": hyp.get("id"),
        "title": hyp.get("title"),
        "queue": "eligible" if not reasons else "backlog",
        "reasons": reasons,
        "fingerprint": fingerprint,
        "priority_score": priority,
        "target_evidence_refs": observed,
        "source_provenance": technique.get("sources") or [],
        "security_invariant": hyp.get("expected_behavior") or technique.get("expected_behavior") or "",
        "preconditions": technique.get("preconditions") or hyp.get("assumptions") or [],
        "required_boundaries": {
            "target_endpoints": [ep.get("id") or ep.get("path") for ep in endpoints],
            "identity_count": len(model.get("actors") or []),
        },
        "falsification_tests": hyp.get("distinguishing_tests") or technique.get("validation_strategy") or [],
        "expected_security_effect": hyp.get("potential_impact") or technique.get("impact") or "",
        "reviewer_status": "not_reviewed",
        "finding_confirmed": False,
    }


def shortlist(model: dict, hypotheses: list[dict],
              techniques: list[dict] | None = None, *,
              scope: dict | None = None, active_limit: int = 5,
              deep_limit: int = 2, exploration_share: float = 0.2) -> dict:
    if not 1 <= active_limit <= 5 or not 0 <= deep_limit <= 2:
        raise ValueError("active_limit must be 1..5 and deep_limit 0..2")
    if not 0 <= exploration_share <= 1:
        raise ValueError("exploration_share must be between 0 and 1")
    indexed = {t.get("id"): t for t in (techniques or [])}
    assessed = [evaluate(h, model, indexed.get(h.get("technique_id")),
                         scope=scope) for h in hypotheses]
    assessed.sort(key=lambda x: (-x["priority_score"], str(x["id"])))
    active, used = [], set()
    eligible = [r for r in assessed if r["queue"] == "eligible"]

    # Exploration is evidence-driven, not a free pass for unsourced guesses.
    # Reserve up to 20% for hypotheses without a known technique, when eligible.
    exploratory = [r for r in eligible if not next(
        (h.get("technique_id") for h in hypotheses if h.get("id") == r["id"]), ""
    )]
    slots = min(active_limit, int(active_limit * exploration_share))
    for row in exploratory[:slots]:
        if row["fingerprint"] not in used:
            used.add(row["fingerprint"])
            active.append(row)
    for row in eligible:
        if row["id"] in {a["id"] for a in active}:
            continue
        if row["fingerprint"] in used:
            row["queue"] = "backlog"
            row["reasons"].append("covered_by_active_hypothesis")
            continue
        if len(active) >= active_limit:
            continue
        used.add(row["fingerprint"])
        active.append(row)
    active_ids = {r["id"] for r in active}
    for row in eligible:
        if row["id"] not in active_ids and row["queue"] == "eligible":
            row["queue"] = "backlog"
            row["reasons"].append("active_budget_exhausted")
    return {
        "schema": "bbintel.applicability_shortlist.v1",
        "active": active,
        "deep_investigation": active[:deep_limit],
        "backlog": [r for r in assessed if r["queue"] == "backlog"],
        "summary": {
            "candidates": len(assessed), "active": len(active),
            "deep": min(len(active), deep_limit),
            "backlog": len(assessed) - len(active),
            "model_calls": 0, "requests_sent": 0,
            "claims_confirmed": 0,
        },
    }
