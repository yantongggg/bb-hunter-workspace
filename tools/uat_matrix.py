#!/usr/bin/env python3
"""Append-only UAT case matrix. Empty observations are untested, never pass."""
from __future__ import annotations

from pathlib import Path
from typing import Any


def normalize_result(row: dict[str, Any]) -> str:
    observed = str(row.get("observed") or "").strip()
    result = str(row.get("result") or "").strip().lower() or "untested"
    if not observed:
        return "untested"
    if result in {"pass", "fail", "blocked", "untested"}:
        return result
    return "untested"


def render(rows: list[dict[str, Any]]) -> str:
    normalized = []
    for row in rows:
        item = dict(row)
        item["result"] = normalize_result(item)
        normalized.append(item)
    ran = sum(1 for row in normalized if row["result"] in {"pass", "fail"})
    failed = sum(1 for row in normalized if row["result"] == "fail")
    blocked = sum(1 for row in normalized if row["result"] == "blocked")
    lines = [
        "## UAT cases",
        "",
        f"ran: {ran}",
        f"failed: {failed}",
        f"blocked: {blocked}",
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
    path.write_text(prior + render(rows), encoding="utf-8")
