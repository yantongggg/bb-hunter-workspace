#!/usr/bin/env python3
"""Append-only UAT case matrix. Empty observations are untested, never pass."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ALLOWED = {"pass", "fail", "blocked", "untested", "inconclusive"}


def normalize_result(row: dict[str, Any]) -> str:
    observed = str(row.get("observed") or "").strip()
    result = str(row.get("result") or "").strip().lower() or "untested"
    if not observed:
        return "untested"
    if result in ALLOWED:
        return result
    return "untested"


def render(rows: list[dict[str, Any]]) -> str:
    normalized = []
    for row in rows:
        item = dict(row)
        item["result"] = normalize_result(item)
        normalized.append(item)
    ran = sum(1 for row in normalized if row["result"] in {"pass", "fail", "inconclusive"})
    passed = sum(1 for row in normalized if row["result"] == "pass")
    failed = sum(1 for row in normalized if row["result"] == "fail")
    blocked = sum(1 for row in normalized if row["result"] == "blocked")
    inconclusive = sum(1 for row in normalized if row["result"] == "inconclusive")
    untested = sum(1 for row in normalized if row["result"] == "untested")
    lines = [
        "## UAT cases",
        "",
        f"ran (pass + fail + inconclusive): {ran}",
        f"passed: {passed}",
        f"failed: {failed}",
        f"blocked: {blocked}",
        f"inconclusive: {inconclusive}",
        f"untested: {untested}",
        "",
        "| ID | Actor | Object | Operation | Expected | Observed | Persisted | Result |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in normalized:
        lines.append(
            "| {id} | {actor} | {object} | {operation} | {expected} | {observed} | {persisted} | {result} |".format(
                id=row.get("id", ""),
                actor=row.get("actor", ""),
                object=row.get("object", ""),
                operation=row.get("operation", ""),
                expected=row.get("expected", ""),
                observed=row.get("observed", "") or "",
                persisted=row.get("persisted", "") or "",
                result=row["result"],
            )
        )
    lines.append("")
    return "\n".join(lines)


def write(path: Path, rows: list[dict[str, Any]]) -> None:
    path = Path(path)
    prior = path.read_text(encoding="utf-8") if path.is_file() else ""
    if prior and not prior.endswith("\n"):
        prior += "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(prior + render(rows), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Write or append a UAT case+result matrix")
    parser.add_argument("--out", required=True)
    parser.add_argument("--json", required=True, help="JSON list of case objects")
    args = parser.parse_args()
    cases = json.loads(Path(args.json).read_text(encoding="utf-8"))
    if not isinstance(cases, list):
        raise SystemExit("JSON must be a list of cases")
    write(args.out, cases)


if __name__ == "__main__":
    main()
