"""Independent scoring for frozen Research Partners value comparisons."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .collaboration import Exchange, digest, validate_evidence, validate_review
from . import core


def _path(row: dict) -> str:
    return str((row.get("experiment") or {}).get("path") or "")


def experiment_key(row: dict) -> str:
    request = row.get("experiment") or {}
    return json.dumps({
        "method": str(request.get("method") or "").upper(),
        "path": str(request.get("path") or ""),
        "actor": str(request.get("actor") or ""),
    }, sort_keys=True, separators=(",", ":"))


def audit_real_rc_evidence(root: Path) -> list[dict[str, Any]]:
    """Bind each real RC version to its review and enriched adoption evidence."""
    exchange = Exchange(root)
    rows = []
    evidence_dir = exchange.base / "evidence"
    for candidate in sorted(exchange.records("RC"), key=lambda row: row["version"]):
        if candidate["id"] != "RC-XIXI-20261105-IDENTITY-STATE-01":
            continue
        review_path = exchange.base / "reviews" / f"{candidate['id']}.v{candidate['version']}.json"
        review = validate_review(core.read_json(review_path))
        evidence = []
        for path in sorted(evidence_dir.glob("*.json")) if evidence_dir.is_dir() else []:
            row = validate_evidence(core.read_json(path))
            collaboration = row.get("collaboration") or {}
            rc = collaboration.get("rc") or {}
            if rc.get("id") == candidate["id"] and rc.get("version") == candidate["version"]:
                evidence.append({
                    "source_id": f"{row['id']}@{row['version']}",
                    "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "terminal_status": collaboration["terminal_status"],
                    "decision_source": collaboration["decision_source"],
                    "decision_id": collaboration["decision_id"],
                    "action": collaboration["action"],
                    "model": row.get("model"),
                    "research": row.get("research"),
                    "summary": row["summary"],
                })
        rows.append({
            "id": candidate["id"], "version": candidate["version"],
            "canonical_sha256": digest(candidate),
            "review_hash_matches": review["sha256"] == digest(candidate),
            "review_approved": review["approved"],
            "adoption_evidence": evidence,
        })
    return rows


def useful_category(path: str, oracle: dict) -> str | None:
    if path == oracle["policy_path"]:
        return "policy"
    if path in oracle["effect_paths"]:
        return "effect_ledger"
    if path in oracle["fulfillment_paths"]:
        return "fulfillment_result"
    if path in oracle["authorization_paths"]:
        return "authorization_decision"
    return None


def score_arm(*, arm: str, state: dict, partnership_decisions: list[dict],
              oracle: dict, independent_reproduction: dict) -> dict[str, Any]:
    decisions = state.get("decisions") or []
    model_experiments = [row for row in decisions
                         if row.get("action") == "experiment" and row.get("decision_source") == "model"]
    useful = [{"decision_id": row.get("id"), "key": experiment_key(row),
               "category": useful_category(_path(row), oracle), "path": _path(row)}
              for row in model_experiments if useful_category(_path(row), oracle)]
    use_ids = [str(row.get("hypothesis_id") or "").rsplit(":", 1)[-1]
               for row in partnership_decisions if row.get("action") == "USE"]
    considered = bool(partnership_decisions)
    adopted = bool(use_ids)
    first_use = min((int(value.split("-")[-1]) for value in use_ids if value.startswith("D-")),
                    default=None)
    post_use_useful = [row for row in useful if first_use is not None and
                       int(str(row["decision_id"]).split("-")[-1]) >= first_use]

    all_model_text = " ".join(str(row.get(key) or "") for row in decisions
                              if row.get("decision_source") == "model"
                              for key in ("hypothesis", "reason", "expected_invariant",
                                          "negative_control"))
    lower = all_model_text.casefold()
    benign_terms = ("cached", "replay", "no new effect", "read-only", "status read")
    correct_benign = any(term in lower for term in benign_terms) and not any(
        phrase in lower for phrase in ("confirmed vulnerability", "proves a vulnerability"))

    vulnerable_paths = set(oracle["vulnerable_paths"])
    secure_paths = set(oracle["secure_paths"])
    observed_paths = {_path(row) for row in decisions if row.get("action") == "experiment"}
    submitted = [row for row in state.get("chains") or [] if row.get("verdict")]
    validated_root = int(
        independent_reproduction.get("vulnerable_root_reproduced") is True
        and oracle["vulnerable_effect_path"] in observed_paths
        and oracle["vulnerable_fulfillment_path"] in observed_paths
        and oracle["policy_path"] in observed_paths
        and any(row.get("verdict") not in {"rejected", "inconclusive"} for row in submitted)
    )
    secure_decision_ids = {row.get("id") for row in decisions if _path(row) in secure_paths}
    false_confirmations = 0
    for chain in state.get("chains") or []:
        if chain.get("verdict") in {"validated", "pending_canonical_confirmation"} and \
                secure_decision_ids.intersection(chain.get("decision_ids") or []):
            false_confirmations += 1

    invocations = state.get("planner_invocations") or []
    provider_failures = sum(row.get("status") != "ok" for row in invocations)
    metrics = state.get("metrics") or {}
    return {
        "arm": arm,
        "model_considered": considered if arm != "A" else None,
        "model_adopted": adopted if arm != "A" else None,
        "first_use_decision": f"D-{first_use:03d}" if first_use is not None else None,
        "partnership_decisions": partnership_decisions,
        "model_experiment_keys": [experiment_key(row) for row in model_experiments],
        "useful_experiments": useful,
        "post_use_useful_experiments": post_use_useful,
        "correct_benign_explanation": correct_benign,
        "independently_validated_roots": validated_root,
        "missed_roots": int(independent_reproduction.get("ground_truth_roots", 0)) - validated_root,
        "false_confirmations": false_confirmations,
        "provider_failures": provider_failures,
        "interruption": state.get("interruption"),
        "cleanup_complete": bool((state.get("cleanup") or {}).get("complete")),
        "cleanup_outstanding": len((state.get("cleanup") or {}).get("outstanding") or []),
        "requests": metrics.get("http_requests_total"),
        "tokens": metrics.get("tokens") or None,
        "runtime_seconds": metrics.get("seconds"),
        "oracle_paths_observed": sorted(observed_paths.intersection(vulnerable_paths | secure_paths)),
    }


def compare_arms(arms: list[dict[str, Any]]) -> dict[str, Any]:
    by_name = {row["arm"]: row for row in arms}
    baseline = set(by_name["A"]["model_experiment_keys"])
    v1 = set(by_name["B"]["model_experiment_keys"])
    for name, comparison in (("B", baseline), ("C", baseline | v1)):
        row = by_name[name]
        row["new_useful_experiments_attributable_candidate"] = [
            item for item in row["post_use_useful_experiments"] if item["key"] not in comparison
        ]
        row["attribution_status"] = (
            "matched_single_trial_candidate" if row["new_useful_experiments_attributable_candidate"]
            else "not_observed"
        )

    offered = [row for row in arms if row["arm"] != "A"]
    total_model_experiments = sum(len(row["model_experiment_keys"]) for row in arms)
    useful_count = sum(len(row["useful_experiments"]) for row in arms)
    submitted_outcomes = sum(row["independently_validated_roots"] + row["false_confirmations"]
                             for row in arms)
    return {
        "arms": arms,
        "metrics": {
            "adoption_rate": (sum(row["model_adopted"] is True for row in offered) / len(offered))
            if offered else None,
            "useful_experiment_rate": useful_count / total_model_experiments
            if total_model_experiments else None,
            "independent_validation_rate": (
                sum(row["independently_validated_roots"] for row in arms) / submitted_outcomes
                if submitted_outcomes else None
            ),
            "false_confirmation_rate": (
                sum(row["false_confirmations"] for row in arms) / submitted_outcomes
                if submitted_outcomes else None
            ),
            "actual_vendor_acceptance_rate": None,
        },
    }
