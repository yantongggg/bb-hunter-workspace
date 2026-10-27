"""Four-layer security knowledge: sources, verified cases, techniques, skills."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import SCHEMA_SOURCE, SCHEMA_TECHNIQUE, SCHEMA_VERIFIED
from .core import KNOWLEDGE, KNOWLEDGE_STATUSES, overlap_score, read_json, require_record_id, utc_now, write_json

LAYER_DIRS = {
    1: KNOWLEDGE / "layer1-sources",
    2: KNOWLEDGE / "layer2-verified",
    3: KNOWLEDGE / "layer3-techniques",
    4: KNOWLEDGE / "layer4-skills",
}

PIPELINE = (
    "source_recorded",
    "classified",
    "extracted",
    "reproduced",
    "validated",
    "reviewed",
    "promoted",
)


def layer_dir(layer: int) -> Path:
    if layer not in LAYER_DIRS:
        raise ValueError("layer must be 1..4")
    path = LAYER_DIRS[layer]
    path.mkdir(parents=True, exist_ok=True)
    return path


def _load_dir(path: Path) -> list[dict[str, Any]]:
    if not path.is_dir():
        return []
    rows = []
    for file in sorted(path.glob("*.json")):
        if file.name == "catalog.json":
            continue
        data = read_json(file)
        if isinstance(data, list):
            rows.extend(data)
        else:
            data.setdefault("_file", file.name)
            rows.append(data)
    catalog = path / "catalog.json"
    if catalog.is_file() and not rows:
        data = read_json(catalog)
        if isinstance(data, list):
            rows = data
        elif isinstance(data, dict) and "items" in data:
            rows = data["items"]
    return rows


def sources() -> list[dict[str, Any]]:
    return _load_dir(layer_dir(1))


def verified_cases() -> list[dict[str, Any]]:
    return _load_dir(layer_dir(2))


def techniques() -> list[dict[str, Any]]:
    return _load_dir(layer_dir(3))


def failed_records() -> list[dict[str, Any]]:
    path = KNOWLEDGE / "failed"
    path.mkdir(parents=True, exist_ok=True)
    return _load_dir(path)


def is_ground_truth(record: dict[str, Any]) -> bool:
    if record.get("verification_status") not in {"lab-validated", "experimentally-validated"}:
        return False
    if record.get("layer") == 2 or record.get("schema") == SCHEMA_VERIFIED:
        return verified_case_artifacts(record)
    linked = record.get("verified_case_id")
    return bool(linked and any(case.get("id") == linked and verified_case_artifacts(case) for case in verified_cases()))


def retrieve(query: str, *, technologies: list[str] | None = None, behaviors: list[str] | None = None, limit: int = 8) -> list[dict[str, Any]]:
    """Rank techniques for a target context. Unverified records stay labeled as such."""
    technologies = [t.lower() for t in (technologies or [])]
    behaviors = [b.lower() for b in (behaviors or [])]
    scored = []
    for tech in techniques():
        blob = " ".join(
            [
                tech.get("id", ""),
                tech.get("title", ""),
                tech.get("principles", ""),
                " ".join(tech.get("tags") or []),
                " ".join(tech.get("technologies") or []),
                " ".join(tech.get("behaviors") or []),
                tech.get("category", ""),
            ]
        )
        score = overlap_score(query, blob)
        tech_techs = [t.lower() for t in tech.get("technologies") or []]
        tech_behaviors = [b.lower() for b in tech.get("behaviors") or []]
        if technologies and set(technologies) & set(tech_techs):
            score += 0.25
        if behaviors and set(behaviors) & set(tech_behaviors):
            score += 0.25
        if is_ground_truth(tech):
            score += 0.1
        scored.append((score, tech))
    scored.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, tech in scored[:limit]:
        if score <= 0:
            continue
        item = dict(tech)
        item["retrieval_score"] = round(score, 4)
        item["treat_as_ground_truth"] = False
        item["usable_as_hypothesis_seed"] = True
        item["usable_as_confirmed_behavior"] = is_ground_truth(tech)
        results.append(item)
    return results


def save_source(record: dict[str, Any]) -> Path:
    record.setdefault("schema", SCHEMA_SOURCE)
    record.setdefault("layer", 1)
    record.setdefault("verification_status", "unverified")
    record.setdefault("pipeline_status", "source_recorded")
    record.setdefault("recorded_utc", utc_now())
    if record["verification_status"] not in KNOWLEDGE_STATUSES:
        raise ValueError("Unknown verification_status")
    if record.get("pipeline_status") in {"validated", "reviewed", "promoted"} or record.get("verification_status") in {"lab-validated", "experimentally-validated"}:
        linked = record.get("verified_case_id")
        if not linked or not any(case.get("id") == linked and verified_case_artifacts(case) for case in verified_cases()):
            raise ValueError("Validated knowledge requires a linked verified case")
    ident = record.get("id") or "SRC-UNKNOWN"
    require_record_id(ident, "SRC")
    path = layer_dir(1) / (ident + ".json")
    write_json(path, record)
    return path


def save_technique(record: dict[str, Any]) -> Path:
    record.setdefault("schema", SCHEMA_TECHNIQUE)
    record.setdefault("layer", 3)
    record.setdefault("verification_status", "unverified")
    if record.get("verification_status") in {"lab-validated", "experimentally-validated"}:
        linked = record.get("verified_case_id")
        if not linked or not any(case.get("id") == linked and verified_case_artifacts(case) for case in verified_cases()):
            raise ValueError("Validated technique requires a verified case with execution artifacts")
    ident = record.get("id") or "TECH-UNKNOWN"
    require_record_id(ident, "TECH")
    path = layer_dir(3) / (ident + ".json")
    write_json(path, record)
    return path


def save_verified(record: dict[str, Any]) -> Path:
    record.setdefault("schema", SCHEMA_VERIFIED)
    record.setdefault("layer", 2)
    if record.get("verification_status") not in {"lab-validated", "experimentally-validated"}:
        raise ValueError("Verified cases require explicit validation status")
    if not verified_case_artifacts(record):
        raise ValueError("Verified case requires linked execution artifacts")
    ident = record.get("id") or "VER-UNKNOWN"
    require_record_id(ident, "VER")
    path = layer_dir(2) / (ident + ".json")
    write_json(path, record)
    return path


def verified_case_artifacts(record: dict[str, Any]) -> bool:
    from .evidence import verify_artifact
    from .adversary import evidence_completeness
    from .hypothesis import load_hypothesis
    from .report import list_findings

    platform, target = record.get("platform"), record.get("target")
    links = record.get("artifact_links") or []
    roles = {link.get("role") for link in links}
    if not (platform and target and {"baseline", "delta", "negative_control", "reproduction", "effect"} <= roles and
            all(verify_artifact(platform, target, link) for link in links)):
        return False
    finding = next((item for item in list_findings(platform, target) if item.get("id") == record.get("finding_id") and
                    item.get("status") == "confirmed"), None)
    if not finding or finding.get("hypothesis_id") != record.get("hypothesis_id"):
        return False
    identity = lambda link: (link.get("role"), link.get("run"), link.get("case_id"), link.get("step"), link.get("artifact_sha256"))
    if {identity(link) for link in links} != {identity(link) for link in finding.get("artifact_links") or []}:
        return False
    try:
        return evidence_completeness(load_hypothesis(platform, target, record["hypothesis_id"]))["complete"]
    except (ValueError, FileNotFoundError):
        return False


def save_failed(record: dict[str, Any]) -> Path:
    record.setdefault("layer", 2)
    record.setdefault("verification_status", "failed")
    record.setdefault("recorded_utc", utc_now())
    ident = record.get("id") or "FAIL-UNKNOWN"
    require_record_id(ident, "FAIL")
    path = KNOWLEDGE / "failed"
    path.mkdir(parents=True, exist_ok=True)
    dest = path / (ident + ".json")
    write_json(dest, record)
    return dest


def advance_pipeline(record: dict[str, Any], new_status: str) -> dict[str, Any]:
    current = record.get("pipeline_status") or "source_recorded"
    if new_status not in PIPELINE:
        raise ValueError("Unknown pipeline status")
    if PIPELINE.index(new_status) > PIPELINE.index(current) + 1:
        raise ValueError(f"Cannot skip from {current} to {new_status}")
    if new_status == "promoted" and record.get("verification_status") not in {"lab-validated", "experimentally-validated"}:
        raise ValueError("Cannot promote knowledge that is not experimentally validated")
    record["pipeline_status"] = new_status
    record["pipeline_updated_utc"] = utc_now()
    return record


def context_from_model(model: dict[str, Any]) -> dict[str, Any]:
    techs = []
    behaviors = []
    if model.get("architecture", {}).get("style") in {"graphql", "mixed"}:
        techs.append("GraphQL")
        behaviors.append("graphql")
    if any(ep.get("side_effect") == "money" for ep in model.get("endpoints") or []):
        behaviors.extend(["money", "workflow"])
        techs.append("payments")
    if any(ep.get("side_effect") == "webhook" for ep in model.get("endpoints") or []):
        behaviors.append("ssrf")
        techs.append("webhooks")
    if any(ep.get("side_effect") == "identity" for ep in model.get("endpoints") or []):
        behaviors.append("auth")
        techs.append("OAuth")
    if model.get("objects"):
        behaviors.append("object-crud")
        techs.append("REST")
    if len(model.get("actors") or []) >= 2:
        behaviors.append("multi-tenant")
    query_parts = [obj.get("type", "") for obj in model.get("objects") or []]
    query_parts.extend(ep.get("side_effect", "") for ep in model.get("endpoints") or [])
    query_parts.extend(wf.get("name", "") for wf in model.get("workflows") or [])
    return {
        "query": " ".join(part for part in query_parts if part) or "api authorization business logic",
        "technologies": sorted(set(techs)),
        "behaviors": sorted(set(behaviors)),
    }


def stats() -> dict[str, Any]:
    tech = techniques()
    src = sources()
    verified = verified_cases()
    failed = failed_records()
    by_status: dict[str, int] = {}
    for row in tech + src + verified:
        status = row.get("verification_status") or "unverified"
        by_status[status] = by_status.get(status, 0) + 1
    return {
        "sources": len(src),
        "verified_cases": len(verified),
        "techniques": len(tech),
        "failed": len(failed),
        "by_verification_status": by_status,
        "unverified_distinct_from_validated": True,
    }
