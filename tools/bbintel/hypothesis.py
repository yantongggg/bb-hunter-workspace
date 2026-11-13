"""Hypothesis expansion, ranking, and persistence."""
from __future__ import annotations

from pathlib import Path
from math import ceil
from typing import Any

from . import SCHEMA_HYPOTHESIS
from .core import ensure_research_layout, next_id, overlap_score, read_json, research_dir, require_record_id, utc_now, write_json
from .knowledge import context_from_model, retrieve, techniques

IMPACT_WEIGHT = {
    "identity": 1.0,
    "money": 1.0,
    "admin": 0.95,
    "tenant": 0.9,
    "ssrf": 0.85,
    "write": 0.85,
    "export": 0.8,
    "read": 0.7,
    "info": 0.45,
}

DELTA_BY_EXPANSION = {
    "id_swap": "Replace A's object ID with B's while authenticated as A (and the reverse).",
    "method_swap": "Same object, different verb (GET denied does not imply PATCH/DELETE denied).",
    "query_id_override": "Path ID locked, extra userId/accountId/tenantId in query.",
    "body_id_override": "Path ID locked, extra owner or tenant identifier in JSON body.",
    "list_vs_detail": "List/search/export/async returns objects the detail route hides, or the reverse.",
    "nested_parent": "Nested child ID whose parent belongs to the other principal.",
    "export_alternate": "Export, csv, or async job leaks fields or rows the detail view hides.",
    "skip_step": "Workflow step skipped or applied out of order.",
    "stale_quote": "Expired or replayed quote is captured.",
    "replay_reward": "One-time coupon, referral, trial, or credit is reused.",
    "race_idempotency": "Concurrent replay of a one-time action produces two durable effects.",
    "mass_assignment": "Client sets owner, role, price, verified, or tenant fields.",
    "property_authz": "Permission to update the object is not permission to update every field.",
    "ssrf_webhook": "Caller-controlled URL is fetched or trusted by the server.",
    "graphql_node": "GraphQL node(id) or alias batch skips the REST ownership guard.",
    "oauth_redirect": "OAuth redirect_uri, state, or response_type binding fails.",
    "bfla_privileged": "Low-privilege principal reaches an admin or privileged operation.",
    "tenant_isolation": "Tenant A identifier reaches tenant B's data or mutations.",
    "parser_differential": "Duplicate keys, array wrap, or type confusion changes authorization vs use.",
    "cache_key": "Cache key is under-keyed so a private response is served across users.",
    "desync": "Front-end and back-end parsers disagree on request boundaries.",
}


def hypotheses_dir(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "hypotheses"


def list_hypotheses(platform: str, target: str) -> list[dict[str, Any]]:
    directory = hypotheses_dir(platform, target)
    rows = []
    for path in sorted(directory.glob("H-*.json")):
        rows.append(_verified_view(read_json(path)))
    return rows


def load_hypothesis(platform: str, target: str, ident: str) -> dict[str, Any]:
    require_record_id(ident, "H")
    path = hypotheses_dir(platform, target) / (ident + ".json")
    if not path.is_file():
        raise FileNotFoundError(ident)
    return _verified_view(read_json(path))


def _verified_view(hyp: dict[str, Any]) -> dict[str, Any]:
    if hyp.get("status") == "confirmed":
        from .adversary import evidence_completeness
        valid = evidence_completeness(hyp)["complete"]
        hyp["integrity_verified"] = valid
        if not valid:
            hyp["status"] = "likely"
            hyp["validation_status"] = "unverified"
    return hyp


def save_hypothesis(hyp: dict[str, Any]) -> Path:
    require_record_id(hyp["id"], "H")
    if hyp.get("status") == "confirmed":
        from .adversary import evidence_completeness
        if not evidence_completeness(hyp)["complete"]:
            raise ValueError("Confirmed hypothesis requires verified linked artifacts")
    hyp["updated_utc"] = utc_now()
    path = hypotheses_dir(hyp["platform"], hyp["target"]) / (hyp["id"] + ".json")
    write_json(path, hyp)
    return path


def _fingerprint(category: str, object_type: str, operation: str, delta: str) -> str:
    return "|".join([category, object_type or "-", operation or "-", delta])


def empty_hypothesis(platform: str, target: str, ident: str) -> dict[str, Any]:
    return {
        "schema": SCHEMA_HYPOTHESIS,
        "id": ident,
        "platform": platform,
        "target": target,
        "created_utc": utc_now(),
        "updated_utc": utc_now(),
        "title": "",
        "category": "other",
        "technique_id": "",
        "object_type": "",
        "operation": "",
        "delta": "",
        "impact_class": "read",
        "status": "untested",
        "confidence": 0.0,
        "score": 0.0,
        "target_context": {},
        "observations": [],
        "assumptions": [],
        "supporting_evidence": [],
        "contradicting_evidence": [],
        "claim_provenance": [],
        "expected_behavior": "",
        "actual_behavior": "",
        "negative_controls": [],
        "false_positive_conditions": [],
        "distinguishing_tests": [],
        "benign_alternatives": [],
        "validation_status": "untested",
        "potential_impact": "",
        "demonstrated_impact": "",
        "next_research_direction": "",
        "testability": 0.5,
        "reachability": 0.5,
        "novelty": 1.0,
        "evidence_support": 0.0,
        "in_scope": True,
        "notes": "",
    }


def _base_from_technique(tech: dict[str, Any], platform: str, target: str, ident: str) -> dict[str, Any]:
    hyp = empty_hypothesis(platform, target, ident)
    hyp["category"] = tech.get("category") or "other"
    hyp["technique_id"] = tech.get("id") or ""
    hyp["assumptions"] = list(tech.get("preconditions") or [])
    hyp["expected_behavior"] = tech.get("expected_behavior") or ""
    hyp["false_positive_conditions"] = list(tech.get("false_positives") or [])
    hyp["distinguishing_tests"] = list(tech.get("validation_strategy") or [])
    hyp["negative_controls"] = list(tech.get("negative_controls") or [])
    hyp["potential_impact"] = tech.get("impact") or ""
    sources = list(tech.get("sources") or []) or [tech.get("id") or "TECH-UNKNOWN"]
    hyp["claim_provenance"] = [{
        "claim_type": "ANALOGY",
        "direction": "support",
        "source_id": str(source),
        "claim": "Technique knowledge may seed a test but is not target evidence",
    } for source in sources]
    hyp["benign_alternatives"] = [
        "Intended public or documented shared data.",
        "Caller accessed an object they own.",
        "Status code without a durable effect or sensitive field.",
    ]
    return hyp


def rank_score(hyp: dict[str, Any]) -> float:
    impact = IMPACT_WEIGHT.get(hyp.get("impact_class") or "read", 0.5)
    score = (
        impact * 0.35
        + float(hyp.get("reachability") or 0) * 0.2
        + float(hyp.get("testability") or 0) * 0.2
        + float(hyp.get("evidence_support") or 0) * 0.15
        + float(hyp.get("novelty") or 0) * 0.1
    )
    hyp["score"] = round(score, 4)
    return hyp["score"]


def _matching_target_endpoints(hyp: dict[str, Any], model: dict[str, Any]) -> list[dict[str, Any]]:
    """Bind applicability to the precise target surface when one is declared."""
    context = hyp.get("target_context") or {}
    wanted_path = str(context.get("endpoint") or "")
    wanted_method = str(context.get("method") or "").upper()
    wanted_object = str(hyp.get("object_type") or "")
    matches = []
    for endpoint in model.get("endpoints") or []:
        path = str(endpoint.get("path") or endpoint.get("path_template") or "")
        method = str(endpoint.get("method") or "").upper()
        objects = {str(value) for value in endpoint.get("object_types") or []}
        if wanted_path and path != wanted_path:
            continue
        if wanted_method and method != wanted_method:
            continue
        if wanted_object and objects and wanted_object not in objects:
            continue
        matches.append(endpoint)
    return matches


def _decisive_contradiction(hyp: dict[str, Any], claim: dict[str, Any]) -> bool:
    """Only a precisely bound, credible observation may falsify a boundary claim."""
    if str(claim.get("claim_type") or "").upper() not in {"OBSERVED", "DOCUMENTED"}:
        return False
    if claim.get("credible_source") is not True or claim.get("logically_decisive") is not True:
        return False
    expected = hyp.get("security_boundary") or {}
    actual = claim.get("binding") or {}
    required = ("actor", "resource", "operation", "interface", "version", "permissions",
                "attacker_path")
    if any(not expected.get(name) or not actual.get(name) for name in required):
        return False
    return all(expected.get(name) == actual.get(name) for name in required)


def _safe_to_experiment(hyp: dict[str, Any]) -> tuple[bool, str]:
    method = str((hyp.get("target_context") or {}).get("method") or "").upper()
    operation = str(hyp.get("operation") or "").lower()
    mutating = method in {"POST", "PUT", "PATCH", "DELETE"} or operation in {
        "create", "update", "delete", "transition", "privileged",
    }
    if not mutating:
        return True, "read_only"
    plan = hyp.get("safe_test_plan") or {}
    bounded = (plan.get("owner_controlled") is True and
               plan.get("cleanup_verified") is True and
               isinstance(plan.get("max_requests"), int) and
               0 < plan["max_requests"] <= 10)
    return (True, "bounded_owner_controlled") if bounded else (
        False, "no_bounded_safe_experiment")


def _mean_information_gain(history: list[dict[str, Any]], lane: str) -> float:
    values = [float(row.get("information_gain") or 0) for row in history
              if row.get("lane") == lane]
    return sum(values) / len(values) if values else 0.0


def _assign_experiment_budgets(rows: list[dict[str, Any]], budget: int) -> None:
    if not rows:
        return
    for row in rows:
        row["experiment_budget"] = 1
    remaining = budget - len(rows)
    for index in range(max(0, remaining)):
        rows[index % len(rows)]["experiment_budget"] += 1


def _discriminating_experiment_plan(active: list[dict[str, Any]],
                                    history: list[dict[str, Any]],
                                    limit: int) -> list[dict[str, Any]]:
    low_information_repeats = {
        str(row.get("experiment")) for row in history
        if row.get("experiment") and float(row.get("information_gain") or 0) <= 0.05
    }
    coverage: dict[str, dict[str, Any]] = {}
    for hypothesis in active:
        for experiment in hypothesis.get("distinguishing_tests") or []:
            text = str(experiment).strip()
            if not text or text in low_information_repeats:
                continue
            item = coverage.setdefault(text, {
                "experiment": text, "hypothesis_ids": [],
                "competing_explanations": [],
            })
            item["hypothesis_ids"].append(hypothesis["id"])
            item["competing_explanations"].extend(
                str(value) for value in hypothesis.get("competing_explanations") or [])
    ranked = sorted(coverage.values(), key=lambda row: (
        len(row["hypothesis_ids"]), len(set(row["competing_explanations"])),
    ), reverse=True)
    for item in ranked:
        item["competing_explanations"] = list(dict.fromkeys(item["competing_explanations"]))
        item["information_objective"] = "discriminate competing explanations"
    return ranked[:limit]


def route_research_queue(hypotheses: list[dict[str, Any]], *, model: dict[str, Any] | None = None,
                         active_limit: int = 5, exploration_slots: int | None = 1,
                         request_budget: int | None = None,
                         research_history: list[dict[str, Any]] | None = None,
                         contextual_kb: dict[str, float] | None = None) -> dict[str, Any]:
    """Route evidence-supported hypotheses without treating analogy as target fact."""
    adaptive_slots_requested = exploration_slots is None
    if active_limit < 1:
        raise ValueError("active_limit must be positive")
    if exploration_slots is not None and (exploration_slots < 0 or exploration_slots > active_limit):
        raise ValueError("exploration_slots must fit within active_limit")
    if request_budget is not None and request_budget < 1:
        raise ValueError("request_budget must be positive")
    supported = []
    exploratory = []
    backlog = []
    for original in hypotheses:
        hyp = dict(original)
        relevance = float((contextual_kb or {}).get(str(hyp.get("technique_id") or ""), 0))
        relevance = min(1.0, max(0.0, relevance))
        hyp["routing_score"] = round(float(hyp.get("score") or 0) + relevance * 0.03, 4)
        hyp["contextual_kb"] = {
            "relevance": relevance,
            "target_evidence": False,
            "note": "Context changes ranking only; analogy cannot establish applicability",
        }
        if hyp.get("status") in {"confirmed", "disproved", "inconclusive", "out-of-scope"}:
            hyp["research_lane"] = "backlog"
            hyp["applicability"] = {
                "status": "completed",
                "terminal_status": hyp.get("status"),
                "confirmation_eligible": False,
            }
            backlog.append(hyp)
            continue
        claims = [row for row in hyp.get("claim_provenance") or []
                  if isinstance(row, dict)]
        evidence = [row for row in [
                    *claims,
                    *(hyp.get("supporting_evidence") or []),
                ]
                    if isinstance(row, dict) and
                    str(row.get("direction") or "support").lower() == "support" and
                    str(row.get("claim_type") or "").upper() in {"OBSERVED", "DOCUMENTED"}]
        challenges = [row for row in [
                      *(row for row in claims
                        if str(row.get("direction") or "support").lower() == "contradict"),
                      *(hyp.get("contradicting_evidence") or []),
                  ] if isinstance(row, dict)]
        contradictions = [row for row in challenges if _decisive_contradiction(hyp, row)]
        evidence_binding = "not_evaluated"
        if model is not None:
            endpoints = _matching_target_endpoints(hyp, model)
            observed = [endpoint for endpoint in endpoints
                        if endpoint.get("observed") or
                        str(endpoint.get("confidence") or "").lower() in
                        {"observed", "documented"}]
            if not endpoints:
                evidence_binding = "no_target_specific_endpoint"
                evidence = []
            elif not observed:
                evidence_binding = "no_recorded_target_observation"
                evidence = []
            else:
                evidence_binding = "bound_target_evidence"
                evidence = [*evidence, *({
                    "claim_type": "OBSERVED" if endpoint.get("observed") else "DOCUMENTED",
                    "source_id": f"model-endpoint:{endpoint.get('id') or endpoint.get('path')}",
                    "claim": "The precisely bound target surface is recorded",
                } for endpoint in observed)]
        tests = [str(value).strip() for value in hyp.get("distinguishing_tests") or []
                 if str(value).strip()]
        safe, safety = _safe_to_experiment(hyp)
        if not safe:
            hyp["research_lane"] = "backlog"
            hyp["applicability"] = {
                "status": "blocked",
                "confirmation_eligible": False,
                "safety": safety,
            }
            backlog.append(hyp)
        elif contradictions:
            hyp["research_lane"] = "backlog"
            hyp["applicability"] = {
                "status": "contradicted",
                "confirmation_eligible": False,
                "contradiction_ids": [
                    str(row.get("source_id") or "") for row in contradictions],
            }
            backlog.append(hyp)
        elif evidence and tests:
            hyp["research_lane"] = "exploit"
            hyp["applicability"] = {
                "status": "supported",
                "confirmation_eligible": False,
                "reason": "Applicability only; independent evidence validation is still required",
                "evidence_ids": [str(row.get("source_id") or "") for row in evidence],
                "falsification_test": tests[0],
                "challenges": [str(row.get("source_id") or "") for row in challenges],
                "safety": safety,
            }
            supported.append(hyp)
        else:
            hyp["applicability"] = {
                "status": "unknown",
                "confirmation_eligible": False,
                "reason": "No target-specific observed or documented support",
                "evidence_binding": evidence_binding,
            }
            if tests and (float(hyp.get("novelty") or 0) > 0 or
                          float(hyp.get("testability") or 0) > 0):
                hyp["research_lane"] = "explore"
                exploratory.append(hyp)
            else:
                hyp["research_lane"] = "backlog"
                backlog.append(hyp)
    supported.sort(key=lambda row: float(row.get("routing_score") or row.get("score") or 0), reverse=True)
    exploratory.sort(key=lambda row: (
        float(row.get("novelty") or 0),
        float(row.get("testability") or 0),
        float(row.get("routing_score") or row.get("score") or 0),
    ), reverse=True)
    history = research_history or []
    exploit_gain = _mean_information_gain(history, "exploit")
    explore_gain = _mean_information_gain(history, "explore")
    candidate_count = len(supported) + len(exploratory)
    uncertainty = len(exploratory) / candidate_count if candidate_count else 0.0
    if exploration_slots is None:
        adaptive_slots = 1 if exploratory else 0
        if uncertainty >= 0.5 or explore_gain > exploit_gain + 0.2:
            adaptive_slots = max(adaptive_slots, ceil(active_limit * 0.4))
        if supported:
            adaptive_slots = min(adaptive_slots, max(0, active_limit - 1))
        exploration_slots = adaptive_slots
    explore_count = min(exploration_slots, len(exploratory))
    exploit_count = active_limit - explore_count
    exploit = _select_diverse(supported, exploit_count)
    explore = _select_exploratory(exploratory, explore_count)
    selected_ids = {hyp["id"] for hyp in [*exploit, *explore]}
    for hyp in [*supported, *exploratory]:
        if hyp["id"] in selected_ids:
            continue
        hyp["research_lane"] = "backlog"
        backlog.append(hyp)
    total_budget = request_budget if request_budget is not None else len(exploit) + len(explore)
    if total_budget < len(exploit) + len(explore):
        raise ValueError("request_budget cannot be smaller than the active queue")
    if explore and exploit:
        explore_fraction = min(0.6, max(
            0.2,
            0.25 + 0.2 * uncertainty + 0.25 * (explore_gain - exploit_gain),
        ))
        explore_budget = round(total_budget * explore_fraction)
        explore_budget = min(total_budget - len(exploit),
                             max(len(explore), explore_budget))
    elif explore:
        explore_budget = total_budget
    else:
        explore_budget = 0
    exploit_budget = total_budget - explore_budget
    _assign_experiment_budgets(exploit, exploit_budget)
    _assign_experiment_budgets(explore, explore_budget)
    experiment_plan = _discriminating_experiment_plan(
        [*exploit, *explore], history, total_budget)
    return {
        "active": [*exploit, *explore],
        "exploit": exploit,
        "explore": explore,
        "backlog": backlog,
        "experiment_plan": experiment_plan,
        "limits": {"active": active_limit, "exploration_slots": exploration_slots},
        "budgets": {
            "total_requests": total_budget,
            "exploit_requests": exploit_budget,
            "explore_requests": explore_budget,
            "adaptive": research_history is not None or adaptive_slots_requested,
            "observed_information_gain": {
                "exploit": round(exploit_gain, 4), "explore": round(explore_gain, 4),
            },
        },
    }


def _select_diverse(rows: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Greedy evidence ranking with diversity as a deliberately small bonus."""
    if limit <= 0:
        return []
    remaining = list(enumerate(rows))
    selected: list[dict[str, Any]] = []
    while remaining and len(selected) < limit:
        seen_objects = {str(row.get("object_type") or "-") for row in selected}
        seen_categories = {str(row.get("category") or "-") for row in selected}
        seen_deltas = {str(row.get("delta") or "-") for row in selected}

        def utility(item: tuple[int, dict[str, Any]]) -> tuple[float, int]:
            index, row = item
            bonus = 0.0
            if selected and str(row.get("object_type") or "-") not in seen_objects:
                bonus += 0.04
            if selected and str(row.get("category") or "-") not in seen_categories:
                bonus += 0.015
            if selected and str(row.get("delta") or "-") not in seen_deltas:
                bonus += 0.01
            return float(row.get("routing_score") or row.get("score") or 0) + bonus, -index

        chosen = max(remaining, key=utility)
        remaining.remove(chosen)
        selected.append(chosen[1])
    return selected


def _select_exploratory(rows: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Give testable unknowns a fair slot without ignoring evidence or diversity."""
    if limit <= 0:
        return []
    remaining = list(enumerate(rows))
    selected: list[dict[str, Any]] = []
    while remaining and len(selected) < limit:
        seen_objects = {str(row.get("object_type") or "-") for row in selected}
        seen_categories = {str(row.get("category") or "-") for row in selected}

        def utility(item: tuple[int, dict[str, Any]]) -> tuple[float, int]:
            index, row = item
            score = (
                float(row.get("novelty") or 0) * 0.5
                + float(row.get("testability") or 0) * 0.3
                + float(row.get("routing_score") or row.get("score") or 0) * 0.2
            )
            if selected and str(row.get("object_type") or "-") not in seen_objects:
                score += 0.04
            if selected and str(row.get("category") or "-") not in seen_categories:
                score += 0.015
            return score, -index

        chosen = max(remaining, key=utility)
        remaining.remove(chosen)
        selected.append(chosen[1])
    return selected


def _reachability(endpoint: dict[str, Any] | None) -> float:
    if not endpoint:
        return 0.4
    if endpoint.get("observed") or endpoint.get("confidence") == "observed":
        return 1.0
    if endpoint.get("confidence") == "documented":
        return 0.7
    return 0.45


def _testability(model: dict[str, Any]) -> float:
    actors = model.get("actors") or []
    return 1.0 if len(actors) >= 2 else 0.45


def _impact_for(side_effect: str, delta: str) -> str:
    if side_effect in IMPACT_WEIGHT:
        return side_effect
    if delta in {"skip_step", "stale_quote", "replay_reward", "race_idempotency"}:
        return "money"
    if delta in {"oauth_redirect"}:
        return "identity"
    if delta in {"bfla_privileged"}:
        return "admin"
    if delta in {"ssrf_webhook"}:
        return "ssrf"
    if delta in {"export_alternate"}:
        return "export"
    if delta in {"tenant_isolation"}:
        return "tenant"
    if delta in {"method_swap", "mass_assignment", "body_id_override", "nested_parent"}:
        return "write"
    return "read"


def _endpoint_for_object(model: dict[str, Any], object_type: str, operation: str | None = None) -> dict[str, Any] | None:
    for obj in model.get("objects") or []:
        if obj.get("type") != object_type:
            continue
        ops = obj.get("operations") or {}
        if operation and ops.get(operation):
            ident = ops[operation]
            for ep in model.get("endpoints") or []:
                if ep.get("id") == ident:
                    return ep
        for ep in model.get("endpoints") or []:
            if object_type in (ep.get("object_types") or []):
                if operation is None or operation == "detail":
                    return ep
                return ep
    for ep in model.get("endpoints") or []:
        if object_type in (ep.get("object_types") or []):
            return ep
    return None


def _add(candidates: list[dict[str, Any]], seen: set[str], hyp: dict[str, Any]) -> None:
    key = _fingerprint(hyp["category"], hyp.get("object_type") or "", hyp.get("operation") or "", hyp.get("delta") or "")
    if key in seen:
        return
    seen.add(key)
    context = hyp.get("target_context") or {}
    if context:
        confidence = str(context.get("confidence") or "inferred").upper()
        claim_type = confidence if confidence in {"OBSERVED", "DOCUMENTED"} else "INFERRED"
        hyp.setdefault("claim_provenance", []).append({
            "claim_type": claim_type,
            "direction": "support",
            "source_id": str(context.get("source_id") or "TARGET-MODEL"),
            "claim": "The target model contains a potentially applicable boundary",
        })
    rank_score(hyp)
    candidates.append(hyp)


def expand_from_model(model: dict[str, Any], *, include_existing: bool = True) -> list[dict[str, Any]]:
    platform, target = model["platform"], model["target"]
    existing = list_hypotheses(platform, target) if include_existing else []
    seen = {_fingerprint(h.get("category", ""), h.get("object_type", ""), h.get("operation", ""), h.get("delta", "")) for h in existing}
    used_ids = [h["id"] for h in existing]
    techs = {t.get("id"): t for t in techniques()}
    testability = _testability(model)
    candidates: list[dict[str, Any]] = []

    def mint(technique_id: str) -> dict[str, Any]:
        ident = next_id(used_ids + [c["id"] for c in candidates], "H")
        tech = techs.get(technique_id) or {"id": technique_id, "category": "other"}
        hyp = _base_from_technique(tech, platform, target, ident)
        hyp["testability"] = testability
        return hyp

    for obj in model.get("objects") or []:
        object_type = obj.get("type") or ""
        ops = obj.get("operations") or {}
        detail_ep = _endpoint_for_object(model, object_type, "detail") or _endpoint_for_object(model, object_type)
        reach = _reachability(detail_ep)
        for delta, technique_id, operation in (
            ("id_swap", "TECH-BOLA-ID-SWAP", "detail"),
            ("method_swap", "TECH-BFLA-METHOD-SWAP", "update"),
            ("query_id_override", "TECH-QUERY-ID-BLINDING", "detail"),
            ("body_id_override", "TECH-BODY-ID-OVERRIDE", "update"),
            ("list_vs_detail", "TECH-LIST-VS-DETAIL", "list"),
            ("nested_parent", "TECH-NESTED-PARENT", "detail"),
            ("export_alternate", "TECH-EXPORT-ALTERNATE", "export"),
            ("tenant_isolation", "TECH-TENANT-ISOLATION", "detail"),
            ("property_authz", "TECH-PROPERTY-AUTHZ", "update"),
        ):
            if delta in {"export_alternate"} and "export" not in ops and not any("export" in (ep.get("path") or "") for ep in model.get("endpoints") or []):
                if object_type not in {"order", "account", "profile", "file"}:
                    continue
            hyp = mint(technique_id)
            hyp["object_type"] = object_type
            hyp["operation"] = operation if operation in ops else (next(iter(ops), "detail"))
            hyp["delta"] = delta
            hyp["title"] = f"{object_type} {delta.replace('_', ' ')}"
            hyp["impact_class"] = _impact_for((detail_ep or {}).get("side_effect") or "read", delta)
            hyp["reachability"] = reach
            hyp["target_context"] = {
                "endpoint": (detail_ep or {}).get("path"),
                "method": (detail_ep or {}).get("method"),
                "confidence": (detail_ep or {}).get("confidence"),
                "source_id": (detail_ep or {}).get("id"),
            }
            hyp["next_research_direction"] = DELTA_BY_EXPANSION.get(delta, "")
            _add(candidates, seen, hyp)

    for obj in model.get("objects") or []:
        if (obj.get("type") or "") in {"order", "account", "user", "profile", "application"}:
            hyp = mint("TECH-MASS-ASSIGNMENT")
            hyp["object_type"] = obj["type"]
            hyp["operation"] = "create"
            hyp["delta"] = "mass_assignment"
            hyp["title"] = f"{obj['type']} mass assignment of owner/role/tenant"
            hyp["impact_class"] = "write"
            hyp["reachability"] = _reachability(_endpoint_for_object(model, obj["type"], "create"))
            hyp["next_research_direction"] = DELTA_BY_EXPANSION["mass_assignment"]
            _add(candidates, seen, hyp)

    for wf in model.get("workflows") or []:
        money = bool(wf.get("money"))
        for delta, technique_id in (
            ("skip_step", "TECH-SKIP-STEP"),
            ("stale_quote", "TECH-STALE-QUOTE"),
            ("replay_reward", "TECH-REPLAY-REWARD"),
            ("race_idempotency", "TECH-RACE-IDEMPOTENCY"),
        ):
            if delta == "stale_quote" and not money:
                continue
            if delta == "replay_reward" and wf.get("id") not in {"WF-REWARD"} and "coupon" not in (wf.get("name") or "").lower():
                if not any("coupon" in (ep.get("path") or "") for ep in model.get("endpoints") or []):
                    if delta == "replay_reward":
                        continue
            hyp = mint(technique_id)
            hyp["object_type"] = wf.get("id", "workflow")
            hyp["operation"] = "transition"
            hyp["delta"] = delta
            hyp["title"] = f"{wf.get('name') or wf.get('id')} {delta.replace('_', ' ')}"
            hyp["impact_class"] = "money" if money else "write"
            hyp["reachability"] = 0.8 if money else 0.5
            hyp["target_context"] = {"workflow": wf.get("id"), "states": wf.get("states")}
            hyp["assumptions"] = list(wf.get("invariants") or hyp["assumptions"])
            hyp["next_research_direction"] = DELTA_BY_EXPANSION[delta]
            _add(candidates, seen, hyp)

    for ep in model.get("endpoints") or []:
        path = (ep.get("path") or "").lower()
        side = ep.get("side_effect")
        if side == "webhook" or "webhook" in path or "callback" in path:
            hyp = mint("TECH-SSRF-WEBHOOK")
            hyp["object_type"] = (ep.get("object_types") or ["webhook"])[0]
            hyp["operation"] = "create"
            hyp["delta"] = "ssrf_webhook"
            hyp["title"] = "Caller-controlled webhook or fetch URL"
            hyp["impact_class"] = "ssrf"
            hyp["reachability"] = _reachability(ep)
            hyp["target_context"] = {"endpoint": ep.get("path")}
            _add(candidates, seen, hyp)
        if "graphql" in path or (ep.get("method") == "POST" and path.endswith("/graphql")):
            hyp = mint("TECH-GRAPHQL-NODE")
            hyp["object_type"] = (ep.get("object_types") or ["node"])[0]
            hyp["operation"] = "detail"
            hyp["delta"] = "graphql_node"
            hyp["title"] = "GraphQL node(id) or nested resolver authorization"
            hyp["impact_class"] = "read"
            hyp["reachability"] = _reachability(ep)
            hyp["target_context"] = {"endpoint": ep.get("path")}
            _add(candidates, seen, hyp)
        if side == "identity" or "oauth" in path or "authorize" in path:
            hyp = mint("TECH-OAUTH-REDIRECT")
            hyp["object_type"] = "session"
            hyp["operation"] = "login"
            hyp["delta"] = "oauth_redirect"
            hyp["title"] = "OAuth redirect/state/PKCE binding"
            hyp["impact_class"] = "identity"
            hyp["reachability"] = _reachability(ep)
            _add(candidates, seen, hyp)
        if side == "admin" or "/admin" in path:
            hyp = mint("TECH-BFLA-PRIVILEGED")
            hyp["object_type"] = (ep.get("object_types") or ["admin"])[0]
            hyp["operation"] = "privileged"
            hyp["delta"] = "bfla_privileged"
            hyp["title"] = f"Privileged operation {ep.get('method')} {ep.get('path')}"
            hyp["impact_class"] = "admin"
            hyp["reachability"] = _reachability(ep)
            hyp["target_context"] = {"endpoint": ep.get("path")}
            _add(candidates, seen, hyp)

    for pair in model.get("cross_feature") or []:
        hyp = mint("TECH-CROSS-FEATURE")
        hyp["object_type"] = pair.get("shared_object") or ""
        hyp["operation"] = "cross"
        hyp["delta"] = "id_swap"
        hyp["title"] = f"Cross-feature {pair.get('a')} × {pair.get('b')}"
        hyp["impact_class"] = "write"
        hyp["reachability"] = 0.6
        hyp["category"] = "api-authz-hunter"
        hyp["notes"] = pair.get("risk") or ""
        hyp["next_research_direction"] = "Test the same object through both features; one may skip the other's authorization."
        _add(candidates, seen, hyp)

    ctx = context_from_model(model)
    for tech in retrieve(ctx["query"], technologies=ctx["technologies"], behaviors=ctx["behaviors"], limit=6):
        expansion = tech.get("expansion") or {}
        delta = expansion.get("delta")
        if not delta or delta not in DELTA_BY_EXPANSION:
            continue
        hyp = mint(tech["id"])
        hyp["delta"] = delta
        hyp["title"] = tech.get("title") or tech["id"]
        hyp["impact_class"] = tech.get("impact_class") or "read"
        hyp["reachability"] = 0.5
        hyp["notes"] = "Seeded from retrieved technique " + tech["id"] + " (not ground truth)."
        _add(candidates, seen, hyp)

    candidates.sort(key=lambda h: h.get("score", 0), reverse=True)
    return candidates


def persist_new(model: dict[str, Any], generated: list[dict[str, Any]]) -> list[Path]:
    written = []
    queue = route_research_queue(generated)
    routed = {hyp["id"]: hyp for hyp in [*queue["active"], *queue["backlog"]]}
    for original in generated:
        hyp = routed[original["id"]]
        hyp.setdefault("status", "untested")
        hyp["target_context"] = {
            **(hyp.get("target_context") or {}),
            "architecture": model.get("architecture", {}).get("style"),
            "actors": [a.get("ref") for a in model.get("actors") or []],
        }
        written.append(save_hypothesis(hyp))
    return written


def similar_tested(hyp: dict[str, Any], others: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        other
        for other in others
        if other.get("id") != hyp.get("id")
        and other.get("delta") == hyp.get("delta")
        and other.get("object_type") == hyp.get("object_type")
        and other.get("status") in {"disproved", "confirmed", "inconclusive"}
    ]


def apply_novelty(hyp: dict[str, Any], others: list[dict[str, Any]]) -> None:
    similar = similar_tested(hyp, others)
    if any(s.get("status") == "disproved" for s in similar):
        hyp["novelty"] = 0.35
        hyp["next_research_direction"] = (
            hyp.get("next_research_direction") or ""
        ) + " A similar test was disproved; change the operation, parser, or feature before repeating."
    elif similar:
        hyp["novelty"] = 0.2
    rank_score(hyp)


def search_hypotheses(platform: str, target: str, query: str) -> list[dict[str, Any]]:
    scored = []
    for hyp in list_hypotheses(platform, target):
        blob = " ".join(
            [
                hyp.get("id", ""),
                hyp.get("title", ""),
                hyp.get("delta", ""),
                hyp.get("object_type", ""),
                hyp.get("notes", ""),
                hyp.get("actual_behavior", ""),
            ]
        )
        score = overlap_score(query, blob)
        if score:
            scored.append((score, hyp))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [h for _, h in scored]
