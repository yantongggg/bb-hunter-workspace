"""Evidence records. Status codes alone are not evidence of a vulnerability."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import SCHEMA_EVIDENCE
from .core import ensure_research_layout, next_id, read_json, research_dir, utc_now, write_json


def evidence_dir(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "evidence"


def list_evidence(platform: str, target: str) -> list[dict[str, Any]]:
    return [read_json(path) for path in sorted(evidence_dir(platform, target).glob("E-*.json"))]


def add_evidence(platform: str, target: str, payload: dict[str, Any]) -> dict[str, Any]:
    existing = [row["id"] for row in list_evidence(platform, target)]
    ident = payload.get("id") or next_id(existing, "E")
    record = {
        "schema": SCHEMA_EVIDENCE,
        "id": ident,
        "platform": platform,
        "target": target,
        "hypothesis_id": payload.get("hypothesis_id") or "",
        "utc": utc_now(),
        "run": payload.get("run") or "",
        "case_id": payload.get("case_id") or "",
        "actor": payload.get("actor") or "",
        "resource": payload.get("resource") or "",
        "invariant": payload.get("invariant") or "",
        "expected": payload.get("expected") or "",
        "actual": payload.get("actual") or "",
        "baseline_recorded": bool(payload.get("baseline_recorded")),
        "single_delta": bool(payload.get("single_delta")),
        "reachable_self_owned": bool(payload.get("reachable_self_owned")),
        "in_scope": payload.get("in_scope", True),
        "negative_control": payload.get("negative_control") or "",
        "persisted_effect": payload.get("persisted_effect") or "",
        "sensitive_field": payload.get("sensitive_field") or "",
        "reproduction_status": payload.get("reproduction_status") or "unreproduced",
        "request_meta": payload.get("request_meta") or {},
        "response_meta": payload.get("response_meta") or {},
        "status_only": bool(payload.get("status_only")),
        "matches_fp": bool(payload.get("matches_fp")),
        "same_owner": bool(payload.get("same_owner")),
        "public_data": bool(payload.get("public_data")),
        "notes": payload.get("notes") or "No raw bodies or credentials.",
    }
    if record["reproduction_status"] not in {"unreproduced", "reproduced", "failed", "blocked"}:
        raise ValueError("Invalid reproduction_status")
    write_json(evidence_dir(platform, target) / (ident + ".json"), record)
    return record


def for_hypothesis(platform: str, target: str, hypothesis_id: str) -> list[dict[str, Any]]:
    return [row for row in list_evidence(platform, target) if row.get("hypothesis_id") == hypothesis_id]


def merge_for_gate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    merged: dict[str, Any] = {
        "reachable_self_owned": False,
        "baseline_recorded": False,
        "single_delta": False,
        "in_scope": True,
        "negative_control": "",
        "persisted_effect": "",
        "sensitive_field": "",
        "reproduction_status": "unreproduced",
        "actual_behavior": "",
        "invariant": "",
        "status_only": True,
        "matches_fp": False,
        "same_owner": False,
        "public_data": False,
    }
    for row in rows:
        for flag in ("reachable_self_owned", "baseline_recorded", "single_delta"):
            merged[flag] = merged[flag] or bool(row.get(flag))
        merged["in_scope"] = merged["in_scope"] and row.get("in_scope", True)
        for field in ("negative_control", "persisted_effect", "sensitive_field", "invariant"):
            if row.get(field) and not merged[field]:
                merged[field] = row[field]
        if row.get("actual"):
            merged["actual_behavior"] = row["actual"]
        if row.get("reproduction_status") == "reproduced":
            merged["reproduction_status"] = "reproduced"
        merged["status_only"] = merged["status_only"] and bool(row.get("status_only"))
        merged["matches_fp"] = merged["matches_fp"] or bool(row.get("matches_fp"))
        merged["same_owner"] = merged["same_owner"] or bool(row.get("same_owner"))
        merged["public_data"] = merged["public_data"] or bool(row.get("public_data"))
    if merged["persisted_effect"] or merged["sensitive_field"]:
        merged["status_only"] = False
    return merged
