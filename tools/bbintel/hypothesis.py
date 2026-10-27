"""Hypothesis expansion, ranking, and persistence."""
from __future__ import annotations

from pathlib import Path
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
            hyp["target_context"] = {"endpoint": (detail_ep or {}).get("path"), "method": (detail_ep or {}).get("method")}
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
    for hyp in generated:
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
