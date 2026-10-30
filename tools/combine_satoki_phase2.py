#!/usr/bin/env python3
"""Combine completed per-arm Phase 2 runs into one sanitized matched artifact."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from eval_satoki_phase2 import summarize
from bbintel.phase2_lab import RevocationLab


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("inputs", nargs=4, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    raw = args.output / "raw"
    raw.mkdir(exist_ok=True)
    rows = []
    for source in args.inputs:
        for result_path in sorted(source.glob("*/result.json")):
            row = json.loads(result_path.read_text())
            if "planner failed with unknown final token usage" in row.get("stop_reason", ""):
                row["interruptions"] = int(row.get("interruptions") or 0) + 1
            rows.append(row)
            destination = raw / row["run_id"]
            destination.mkdir(exist_ok=True)
            events = result_path.with_name("oracle-events.json")
            if events.is_file():
                scorer = object.__new__(RevocationLab)
                scorer.vulnerable = row["variant"] == "vulnerable"
                scorer.events = json.loads(events.read_text())
                oracle = scorer.oracle()
                row["oracle"] = oracle
                row["validated_roots"] = oracle["validated_roots"]
                row["novel_roots"] = oracle["validated_roots"]
                row["false_confirmations"] = oracle["false_confirmations"]
            (destination / "result.json").write_text(
                json.dumps(row, indent=2) + "\n", encoding="utf-8")
            if events.is_file():
                shutil.copy2(events, destination / "oracle-events.json")
    if len(rows) != 8:
        raise SystemExit(f"expected 8 completed runs, found {len(rows)}")
    report = summarize(rows, args.model)
    report["status"] = "complete"
    report["selected_trial_policy"] = (
        "Latest post-fix fresh vulnerable/secure pair per arm; all earlier failures are "
        "listed separately and were not substituted into this matched set.")
    (args.output / "matched-benchmark.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["by_arm"], indent=2))


if __name__ == "__main__":
    main()
