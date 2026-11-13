"""Adversarial self-review, pivoting, chain reasoning, and confirmation gates."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import SCHEMA_CHAIN, SCHEMA_REVIEW
from .core import (
    CHAIN_STATUSES,
    CONFIRMATION_REQUIREMENTS,
    ensure_research_layout,
    next_id,
    read_json,
    require_record_id,
    research_dir,
    utc_now,
    write_json,
)
from .hypothesis import list_hypotheses, rank_score, save_hypothesis

STATUS_ONLY_MARKERS = {"http 200", "http 204", "status-only", "status only", "scanner hit"}


def reviews_dir(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "reviews"


def chains_dir(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "chains"


def challenge(hyp: dict[str, Any], observations: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    observations = observations or hyp.get("observations") or []
    assumptions = list(hyp.get("assumptions") or [])
    if not assumptions:
        assumptions = [
            "The object is private to its owner.",
            "Authorization is enforced on this operation, not only on a sibling route.",
            "The caller is not intended to have this privilege.",
        ]
    fps = list(hyp.get("false_positive_conditions") or [])
    for extra in (
        "HTTP status alone.",
        "Accessing an object the caller owns.",
        "Public or documented shared fields.",
        "Empty 200 / null fields with no sensitive value.",
        "Out of scope host or excluded class.",
        "Known-issue / previously reported root cause.",
    ):
        if extra not in fps:
            fps.append(extra)
    benign = list(hyp.get("benign_alternatives") or [])
    tests = list(hyp.get("distinguishing_tests") or [])
    if not tests:
        tests = [
            "Record a valid baseline on the owner fixture.",
            "Change one actor, id, verb, field, or order.",
            "Compare response fields and persisted state.",
            "Run the reverse direction (A→B and B→A).",
            "Confirm a negative control on the caller's own object.",
        ]
    supporting = []
    contradicting = []
    for obs in observations:
        summary = str(obs.get("summary") or obs.get("actual") or "")
        if obs.get("supports"):
            supporting.append(summary)
        if obs.get("contradicts") or obs.get("matches_fp"):
            contradicting.append(summary)
        if obs.get("matches_fp"):
            hyp["status"] = "inconclusive" if hyp.get("status") not in {"disproved", "confirmed"} else hyp["status"]
    review = {
        "schema": SCHEMA_REVIEW,
        "hypothesis_id": hyp["id"],
        "platform": hyp["platform"],
        "target": hyp["target"],
        "utc": utc_now(),
        "assumptions": assumptions,
        "contradictory_evidence": contradicting,
        "benign_alternatives": benign,
        "false_positive_conditions": fps,
        "distinguishing_tests": tests,
        "revision_needed": bool(contradicting),
        "notes": "Unusual behavior is not a confirmed vulnerability.",
    }
    hyp["assumptions"] = assumptions
    hyp["false_positive_conditions"] = fps
    hyp["distinguishing_tests"] = tests
    hyp["benign_alternatives"] = benign
    hyp["supporting_evidence"] = list(dict.fromkeys((hyp.get("supporting_evidence") or []) + supporting))
    hyp["contradicting_evidence"] = list(dict.fromkeys((hyp.get("contradicting_evidence") or []) + contradicting))
    if hyp.get("status") == "untested":
        hyp["status"] = "challenged"
    if contradicting and hyp.get("status") not in {"disproved", "confirmed", "out-of-scope"}:
        hyp["status"] = "revised" if hyp.get("actual_behavior") else "challenged"
        hyp["next_research_direction"] = "Revise the hypothesis; observations contradict an assumption or match a false-positive condition."
    path = reviews_dir(hyp["platform"], hyp["target"]) / (hyp["id"] + ".json")
    write_json(path, review)
    save_hypothesis(hyp)
    return review


def evidence_completeness(hyp: dict[str, Any], evidence: dict[str, Any] | None = None) -> dict[str, Any]:
    from .evidence import for_hypothesis, merge_for_gate
    from .scope import require_authorized_execution
    from .core import target_dir

    # Caller supplied observations are advisory. The gate resolves saved artifacts itself.
    evidence = merge_for_gate(for_hypothesis(hyp["platform"], hyp["target"], hyp["id"]))
    config_path = target_dir(hyp["platform"], hyp["target"]) / "target.json"
    if config_path.is_file():
        base = read_json(config_path).get("base_url") or ""
        try:
            scoped = bool(evidence.get("artifact_links"))
            for link in evidence.get("artifact_links") or []:
                require_authorized_execution(hyp["platform"], hyp["target"], base,
                                             lab=hyp["platform"] == "lab", path=link["path"])
        except ValueError:
            scoped = False
    else:
        scoped = False
    roles = set(evidence.get("artifact_roles") or [])
    checks = {
        "invariant_stated": bool(str(hyp.get("expected_behavior") or "").strip() or evidence.get("invariant")),
        "in_scope": scoped and hyp.get("in_scope") is True and evidence.get("in_scope") is True,
        "reachable_self_owned": bool(evidence.get("reachable_self_owned")),
        "baseline_recorded": bool(evidence.get("baseline_recorded")),
        "single_delta": bool(evidence.get("single_delta")),
        "expected_vs_actual": bool(hyp.get("expected_behavior") and evidence.get("actual_behavior") and "delta" in roles),
        "negative_control": bool(evidence.get("negative_control") and "negative_control" in roles),
        "nonpublic_control": not evidence.get("read_delta") or bool(evidence.get("nonpublic_control_denied")),
        # A local HTTP trace cannot establish a live program's intended sharing model.
        # Lab ground truth is defined by the isolated fixture; live results remain candidates.
        "semantic_intent_review": hyp["platform"] == "lab",
        "persisted_effect_or_sensitive_field": bool(
            "effect" in roles and (evidence.get("persisted_effect") or evidence.get("sensitive_field"))
        ),
        "not_status_only": not _is_status_only(hyp, evidence),
        "not_matching_fp": not bool(evidence.get("matches_fp")) and not _matches_known_fp(hyp, evidence),
        "reproduced": evidence.get("reproduction_status") == "reproduced" and "reproduction" in roles,
    }
    missing = [name for name in CONFIRMATION_REQUIREMENTS if not checks.get(name)]
    return {"checks": checks, "missing": missing, "complete": not missing}


def _is_status_only(hyp: dict[str, Any], evidence: dict[str, Any]) -> bool:
    if evidence.get("persisted_effect") or evidence.get("sensitive_field"):
        return False
    actual = (hyp.get("actual_behavior") or evidence.get("actual_behavior") or "").lower()
    if any(marker in actual for marker in STATUS_ONLY_MARKERS):
        return True
    if evidence.get("status_only"):
        return True
    if actual and "http" in actual and "field" not in actual and "state" not in actual and "ledger" not in actual:
        return True
    return not actual


def _matches_known_fp(hyp: dict[str, Any], evidence: dict[str, Any]) -> bool:
    if evidence.get("same_owner"):
        return True
    if evidence.get("public_data"):
        return True
    blob = " ".join([str(hyp.get("actual_behavior") or ""), str(evidence.get("actual_behavior") or "")]).lower()
    for cond in hyp.get("false_positive_conditions") or []:
        token = str(cond).lower()
        if token in blob:
            return True
    return False


def gate_confirmation(hyp: dict[str, Any], evidence: dict[str, Any] | None = None) -> dict[str, Any]:
    """A model plausibility score cannot confirm a finding."""
    completeness = evidence_completeness(hyp, evidence)
    result = {
        "hypothesis_id": hyp["id"],
        "allowed_status": "likely" if completeness["checks"].get("expected_vs_actual") else "hypothesis",
        "confirmed": False,
        "missing": completeness["missing"],
        "reason": "",
        "utc": utc_now(),
    }
    if completeness["complete"]:
        result["allowed_status"] = "confirmed"
        result["confirmed"] = True
        result["reason"] = "All confirmation requirements are present, including reproduction and a non-status effect."
        hyp["status"] = "confirmed"
        hyp["validation_status"] = "confirmed"
        hyp["confidence"] = 0.9
        from .evidence import for_hypothesis, merge_for_gate
        hyp["confirmation_artifacts"] = merge_for_gate(for_hypothesis(hyp["platform"], hyp["target"], hyp["id"]))["artifact_links"]
    else:
        result["reason"] = "Cannot confirm: missing " + ", ".join(completeness["missing"])
        if hyp.get("status") not in {"disproved", "out-of-scope"}:
            hyp["status"] = result["allowed_status"] if result["allowed_status"] in {"likely", "hypothesis"} else "likely"
            if completeness["checks"].get("not_matching_fp") is False:
                hyp["status"] = "inconclusive"
                result["allowed_status"] = "inconclusive"
        hyp["validation_status"] = hyp["status"]
        hyp["confidence"] = 0.35 if hyp["status"] == "likely" else 0.15
    save_hypothesis(hyp)
    return result


def record_observation(hyp: dict[str, Any], observation: dict[str, Any]) -> dict[str, Any]:
    row = {
        "utc": utc_now(),
        "summary": observation.get("summary") or "",
        "expected": observation.get("expected") or hyp.get("expected_behavior"),
        "actual": observation.get("actual") or "",
        "supports": bool(observation.get("supports")),
        "contradicts": bool(observation.get("contradicts")),
        "matches_fp": bool(observation.get("matches_fp")),
        "run": observation.get("run") or "",
        "case_id": observation.get("case_id") or "",
    }
    hyp.setdefault("observations", []).append(row)
    if row["actual"]:
        hyp["actual_behavior"] = row["actual"]
    if row["expected"]:
        hyp["expected_behavior"] = row["expected"]
    if row["supports"]:
        hyp["evidence_support"] = min(1.0, float(hyp.get("evidence_support") or 0) + 0.25)
        hyp["supporting_evidence"] = list(dict.fromkeys((hyp.get("supporting_evidence") or []) + [row["summary"] or row["actual"]]))
        hyp.setdefault("claim_provenance", []).append({
            "claim_type": "OBSERVED",
            "direction": "support",
            "source_id": _observation_source(hyp, row),
            "claim": row["summary"] or row["actual"],
        })
        if hyp.get("status") in {"untested", "challenged", "hypothesis", "testing"}:
            hyp["status"] = "testing"
    if row["contradicts"] or row["matches_fp"]:
        hyp["contradicting_evidence"] = list(dict.fromkeys((hyp.get("contradicting_evidence") or []) + [row["summary"] or row["actual"]]))
        hyp.setdefault("claim_provenance", []).append({
            "claim_type": "OBSERVED",
            "direction": "contradict",
            "source_id": _observation_source(hyp, row),
            "claim": row["summary"] or row["actual"],
        })
        if row["matches_fp"]:
            hyp["status"] = "inconclusive"
        elif hyp.get("status") not in {"confirmed"}:
            hyp["status"] = "revised"
    rank_score(hyp)
    save_hypothesis(hyp)
    return row


def _observation_source(hyp: dict[str, Any], row: dict[str, Any]) -> str:
    bound = ":".join(value for value in (row.get("run"), row.get("case_id")) if value)
    return bound or f'{hyp["id"]}:observation:{len(hyp.get("observations") or [])}'


def pivot(hyp: dict[str, Any], others: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    others = others or []
    actual = (hyp.get("actual_behavior") or "").lower()
    status = hyp.get("status")
    suggestions: list[str] = []
    if status in {"disproved", "inconclusive"} and hyp.get("delta") == "id_swap":
        suggestions.append("Try method_swap on the same object; GET denial does not imply PATCH/DELETE denial.")
        suggestions.append("Try list_vs_detail or export_alternate; collection routes often skip object guards.")
        suggestions.append("Try GraphQL node(id) or a nested child if a twin API exists.")
    if "403" in actual and "body" in actual:
        suggestions.append("Inspect whether the 403 body still contains the other principal's object fields.")
    if "200" in actual and ("empty" in actual or "null" in actual):
        suggestions.append("Follow with a GET or UI reload of the other fixture's persisted state.")
    if status == "disproved" and hyp.get("delta") in {"id_swap", "tenant_isolation"}:
        suggestions.append("Shift to property-level authorization or mass assignment on the same object.")
    if any(o.get("status") == "likely" for o in others) and hyp.get("status") in {"likely", "confirmed"}:
        suggestions.append("Evaluate a chain: separately observed weaknesses may cross an additional boundary together.")
    if not suggestions:
        if status in {"untested", "challenged"}:
            suggestions.append("Run the distinguishing tests already recorded on this hypothesis.")
        else:
            suggestions.append("Change one condition (actor, verb, parser, feature) before repeating the same test.")
    direction = suggestions[0]
    hyp["next_research_direction"] = direction
    save_hypothesis(hyp)
    return {
        "hypothesis_id": hyp["id"],
        "because": status,
        "suggestions": suggestions,
        "do_not_repeat_unchanged": True,
        "utc": utc_now(),
    }


def propose_chains(platform: str, target: str) -> list[dict[str, Any]]:
    hyps = [h for h in list_hypotheses(platform, target) if h.get("status") in {"likely", "confirmed"}]
    existing = [read_json(path) for path in sorted(chains_dir(platform, target).glob("C-*.json"))]
    seen_pairs = {tuple(sorted(c.get("links") or [])) for c in existing}
    used = [c["id"] for c in existing]
    created = []
    for i, left in enumerate(hyps):
        for right in hyps[i + 1 :]:
            if left.get("object_type") != right.get("object_type") and not _related(left, right):
                continue
            pair = tuple(sorted([left["id"], right["id"]]))
            if pair in seen_pairs:
                continue
            status = "hypothetical"
            if {left.get("status"), right.get("status")} & {"likely", "confirmed"}:
                status = "partially_validated" if "confirmed" in {left.get("status"), right.get("status")} else "hypothetical"
            ident = next_id(used + [c["id"] for c in created], "C")
            chain = {
                "schema": SCHEMA_CHAIN,
                "id": ident,
                "platform": platform,
                "target": target,
                "links": [left["id"], right["id"]],
                "status": status,
                "shared_object": left.get("object_type") if left.get("object_type") == right.get("object_type") else "",
                "additional_boundary": _chain_boundary(left, right),
                "impact": "",
                "demonstrated_impact": "" if status != "reproduced" else (left.get("demonstrated_impact") or ""),
                "notes": "Hypothetical chains are not findings. Partially validated chains still need a combined reproduction.",
                "utc": utc_now(),
            }
            if chain["status"] not in CHAIN_STATUSES:
                raise ValueError("Invalid chain status")
            write_json(chains_dir(platform, target) / (ident + ".json"), chain)
            created.append(chain)
            seen_pairs.add(pair)
    return created


def _related(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if left.get("impact_class") == "identity" and right.get("impact_class") in {"read", "write", "admin", "money"}:
        return True
    if {left.get("delta"), right.get("delta")} == {"id_swap", "bfla_privileged"}:
        return True
    if {left.get("delta"), right.get("delta")} & {"skip_step", "stale_quote", "race_idempotency"}:
        return True
    return False


def _chain_boundary(left: dict[str, Any], right: dict[str, Any]) -> str:
    return (
        f"{left.get('delta')} on {left.get('object_type')} plus "
        f"{right.get('delta')} on {right.get('object_type')} may cross an additional control."
    )


def list_chains(platform: str, target: str) -> list[dict[str, Any]]:
    rows = []
    for path in sorted(chains_dir(platform, target).glob("C-*.json")):
        chain = read_json(path)
        if chain.get("status") == "reproduced":
            valid = _chain_reproduced_valid(platform, target, chain)
            chain["integrity_verified"] = valid
            if not valid:
                chain["status"] = "partially_validated"
        rows.append(chain)
    return rows


def _chain_reproduced_valid(platform: str, target: str, chain: dict[str, Any]) -> bool:
    from .evidence import merge_for_gate, verify_artifact
    from .hypothesis import load_hypothesis
    from .core import target_dir

    if len(set(chain.get("links") or [])) < 2:
        return False
    links = chain.get("artifact_links") or []
    if not links or not all(verify_artifact(platform, target, link) for link in links):
        return False
    bundle = merge_for_gate([{**link, "platform": platform, "target": target} for link in links])
    if not {"baseline", "delta", "negative_control", "reproduction", "effect"} <= set(bundle["artifact_roles"]) or not (
        bundle["negative_control"] and (bundle["sensitive_field"] or bundle["persisted_effect"]) and
        bundle["actual_behavior"] and not bundle["status_only"] and bundle["in_scope"]
    ):
        return False
    delta = next(link for link in bundle["artifact_links"] if link["role"] == "delta")
    case_file = target_dir(platform, target) / "cases" / delta["case_file"]
    if set(read_json(case_file).get("chain_links") or []) != set(chain.get("links") or []):
        return False
    try:
        return all(evidence_completeness(load_hypothesis(platform, target, ident))["complete"] for ident in chain["links"])
    except (ValueError, FileNotFoundError, KeyError):
        return False


def set_chain_status(platform: str, target: str, ident: str, status: str, demonstrated_impact: str = "") -> dict[str, Any]:
    require_record_id(ident, "C")
    if status not in CHAIN_STATUSES:
        raise ValueError("Chain status must be hypothetical, partially_validated, or reproduced")
    path = chains_dir(platform, target) / (ident + ".json")
    chain = read_json(path)
    if status == "reproduced":
        if not _chain_reproduced_valid(platform, target, chain):
            raise ValueError("Reproduced chain requires linked combined artifacts, controls, and confirmed hypotheses")
    chain["status"] = status
    if status != "reproduced":
        chain["demonstrated_impact"] = ""
        chain["impact"] = chain.get("impact") or ""
    else:
        chain["demonstrated_impact"] = demonstrated_impact
    chain["utc"] = utc_now()
    write_json(path, chain)
    return chain
