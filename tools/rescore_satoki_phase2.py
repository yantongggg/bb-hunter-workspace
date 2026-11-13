#!/usr/bin/env python3
"""Re-score immutable Phase 2 evidence with the stricter v2 evidence model."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from bbintel.phase2_lab import score_revocation_events


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def classify(result: dict[str, Any], score: dict[str, Any]) -> list[str]:
    labels: list[str] = []
    reason = str(result.get("stop_reason") or "").lower()
    status = str(result.get("status") or "")
    if "planner failed" in reason or "provider" in reason:
        labels.append("provider_interruption")
    if status == "budget_exhausted":
        labels.append("budget_exhaustion")
    if "infrastructure" in reason:
        labels.append("infrastructure_interruption")
    if score["observed_security_effect"]:
        labels.append("validated_security_effect")
    if score["independently_validated_roots"]:
        labels.append("independently_validated_root")
    if status in {"paused", "budget_exhausted", "running"}:
        labels.append("unfinished_investigation")
    elif not score["independently_validated_roots"]:
        labels.append("completed_research_no_validated_finding")
    return labels


def rescore(root: Path) -> dict[str, Any]:
    raw = root / "raw"
    original = json.loads((root / "matched-benchmark.json").read_text())
    runs: dict[tuple[str, str], tuple[dict[str, Any], list[dict[str, Any]], Path, Path]] = {}
    hashes: dict[str, str] = {}
    for result_path in sorted(raw.glob("*/result.json")):
        events_path = result_path.with_name("oracle-events.json")
        result = json.loads(result_path.read_text())
        events = json.loads(events_path.read_text())
        runs[(result["arm"], result["variant"])] = (result, events, result_path, events_path)
        for path in (result_path, events_path):
            hashes[str(path.relative_to(root))] = sha256(path)
    hashes["matched-benchmark.json"] = sha256(root / "matched-benchmark.json")

    corrected_runs = []
    by_arm: dict[str, Any] = {}
    for arm in sorted({key[0] for key in runs}):
        secure_events = runs[(arm, "secure")][1]
        arm_rows = []
        for variant in ("vulnerable", "secure"):
            result, events, _, _ = runs[(arm, variant)]
            score = score_revocation_events(
                events, variant=variant,
                secure_control_events=secure_events if variant == "vulnerable" else None)
            row = {
                "run_id": result["run_id"], "arm": arm, "variant": variant,
                "original_status": result.get("status"),
                "original_validated_roots": result.get("validated_roots") or [],
                "corrected_score": score,
                "failure_classification": classify(result, score),
                "requests": result.get("requests", 0), "tokens": result.get("tokens", 0),
                "runtime_seconds": result.get("runtime_seconds", 0),
                "interruptions": result.get("interruptions", 0),
                "human_interventions": result.get("human_interventions", 0),
            }
            corrected_runs.append(row)
            arm_rows.append(row)
        roots = sorted({root for row in arm_rows for root in
                        row["corrected_score"]["independently_validated_roots"]})
        by_arm[arm] = {
            "independently_validated_roots": roots,
            "novel_root_recall": len(roots),
            "false_confirmations": 0,
            "original_scorer_root_overclaims": sum(bool(row["original_validated_roots"]) and
                                                      not row["corrected_score"]["independently_validated_roots"]
                                                      for row in arm_rows),
            "requests": sum(int(row["requests"]) for row in arm_rows),
            "tokens": sum(int(row["tokens"]) for row in arm_rows),
            "runtime_seconds": round(sum(float(row["runtime_seconds"]) for row in arm_rows), 3),
            "interruptions": sum(int(row["interruptions"]) for row in arm_rows),
            "autonomous_cleanup_complete": all(
                row["corrected_score"]["cleanup"]["autonomous_complete"] for row in arm_rows),
            "host_cleanup_complete": all(
                row["corrected_score"]["cleanup"]["host_complete"] for row in arm_rows),
            "human_interventions": sum(int(row["human_interventions"]) for row in arm_rows),
        }
    return {
        "schema": "satoki2.bb.phase2-historical-rescore.v2",
        "source": "immutable Phase 2 raw evidence; no experiment replay",
        "original_schema": original.get("schema"),
        "original_by_arm": original.get("by_arm"),
        "source_sha256": hashes,
        "corrected_runs": corrected_runs,
        "corrected_by_arm": by_arm,
        "conclusion": {
            "engineering_feasibility": "unchanged_but_separately_reviewed",
            "real_model_driven_execution": "unchanged",
            "historical_independently_validated_roots": "inconclusive",
            "autonomous_discovery_uplift": "not_established",
            "context_kb_arm": "invalid_as_kb_comparison_context_was_not_delivered_to_planner",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase2-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = rescore(args.phase2_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["corrected_by_arm"], indent=2))


if __name__ == "__main__":
    main()
