"""Research ingestion pipeline: source → extract → classify → reproduce → validate → review → promote."""
from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from .core import next_id, utc_now
from .knowledge import (
    PIPELINE,
    advance_pipeline,
    save_failed,
    save_source,
    save_technique,
    save_verified,
    sources,
)


def ingest_source(
    title: str,
    url: str,
    *,
    kind: str = "publication",
    published: str = "",
    notes: str = "",
    ident: str = "",
) -> dict[str, Any]:
    existing = [row.get("id", "") for row in sources()]
    ident = ident or next_id(existing, "SRC")
    host = urlsplit(url).hostname or ""
    record = {
        "id": ident,
        "title": title,
        "url": url,
        "kind": kind,
        "published": published,
        "host": host,
        "notes": notes,
        "verification_status": "unverified",
        "pipeline_status": "source_recorded",
        "freshness_utc": utc_now(),
        "applicability": [],
        "extracted_technique_ids": [],
    }
    save_source(record)
    return record


def classify_source(ident: str, classification: str, applicability: list[str]) -> dict[str, Any]:
    record = _require_source(ident)
    record["classification"] = classification
    record["applicability"] = applicability
    advance_pipeline(record, "classified")
    save_source(record)
    return record


def extract_technique_stub(source_id: str, technique: dict[str, Any]) -> dict[str, Any]:
    record = _require_source(source_id)
    if record.get("pipeline_status") not in {"classified", "extracted"}:
        if record.get("pipeline_status") == "source_recorded":
            advance_pipeline(record, "classified")
        else:
            raise ValueError("Source must be classified before extraction")
    technique.setdefault("id", "TECH-" + source_id.replace("SRC-", "") + "-1")
    technique.setdefault("verification_status", "source-extracted")
    technique.setdefault("sources", [source_id])
    technique.setdefault("layer", 3)
    save_technique(technique)
    record.setdefault("extracted_technique_ids", []).append(technique["id"])
    advance_pipeline(record, "extracted")
    save_source(record)
    return technique


def mark_reproduced(source_id: str, lab_case_id: str) -> dict[str, Any]:
    record = _require_source(source_id)
    record["lab_case_id"] = lab_case_id
    advance_pipeline(record, "reproduced")
    save_source(record)
    return record


def mark_validated(source_id: str, verified_case: dict[str, Any]) -> dict[str, Any]:
    record = _require_source(source_id)
    verified_case.setdefault("source_id", source_id)
    save_verified(verified_case)
    record["verified_case_id"] = verified_case.get("id")
    record["verification_status"] = "lab-validated"
    advance_pipeline(record, "validated")
    save_source(record)
    return record


def review_and_promote(source_id: str, *, promote: bool, notes: str = "") -> dict[str, Any]:
    record = _require_source(source_id)
    record["review_notes"] = notes
    advance_pipeline(record, "reviewed")
    if promote:
        advance_pipeline(record, "promoted")
        record["verification_status"] = record.get("verification_status") or "lab-validated"
    save_source(record)
    return record


def record_failed_experiment(ident: str, title: str, reason: str, related_ids: list[str] | None = None) -> dict[str, Any]:
    record = {
        "id": ident,
        "title": title,
        "reason": reason,
        "related_ids": related_ids or [],
        "notes": "Failed experiments are retained as learning material.",
    }
    save_failed(record)
    return record


def _require_source(ident: str) -> dict[str, Any]:
    for row in sources():
        if row.get("id") == ident:
            return row
    raise FileNotFoundError(ident)


def pipeline_allowed() -> tuple[str, ...]:
    return PIPELINE
