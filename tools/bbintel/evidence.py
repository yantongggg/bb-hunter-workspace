"""Evidence records. Status codes alone are not evidence of a vulnerability."""
from __future__ import annotations

from pathlib import Path
import hashlib
import json
from typing import Any

from . import SCHEMA_EVIDENCE
from .core import ensure_research_layout, next_id, read_json, research_dir, require_record_id, target_dir, utc_now, write_json

ROLES = {"baseline", "delta", "negative_control", "public_control", "reproduction", "effect"}


def verify_artifact(platform: str, target: str, row: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve a sanitized runner result and verify its immutable link and case identity."""
    run = row.get("run") or ""
    if not run or Path(run).name != run or run in {".", ".."}:
        return None
    root = target_dir(platform, target)
    output = root / "runs" / run / "results.jsonl"
    case_id = row.get("case_id")
    expected_hash = row.get("artifact_sha256")
    if not output.is_file() or output.is_symlink() or output.parent.is_symlink() or not case_id or not expected_hash:
        return None
    raw = output.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        return None
    try:
        results = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    except (UnicodeError, ValueError):
        return None
    matches = [item for item in results if isinstance(item, dict) and item.get("case_id") == case_id]
    if len(matches) != 1 or matches[0].get("verdict") != "PASS":
        return None
    result = matches[0]
    try:
        configured_base = str(read_json(root / "target.json").get("base_url") or "").rstrip("/")
    except (OSError, ValueError, AttributeError):
        return None
    if result.get("base_url") != configured_base:
        return None
    case_file = result.get("case_file") or ""
    case_path = root / "cases" / case_file
    if Path(case_file).name != case_file or not case_path.is_file() or case_path.is_symlink():
        return None
    try:
        case = read_json(case_path)
    except (ValueError, OSError):
        return None
    if not isinstance(case, dict) or case.get("id", Path(case_file).stem) != case_id:
        return None
    if hashlib.sha256(case_path.read_bytes()).hexdigest() != row.get("case_sha256"):
        return None
    step_id = row.get("step")
    steps = result.get("steps") or []
    if not isinstance(steps, list):
        return None
    steps = [step for step in steps if isinstance(step, dict) and step.get("step") == step_id]
    if len(steps) != 1 or steps[0].get("verdict") != "PASS" or not steps[0].get("response_sha256"):
        return None
    return {**steps[0], "case_file": case_file}


def _one_request_delta(platform: str, target: str, baseline: dict[str, Any], delta: dict[str, Any]) -> bool:
    root = target_dir(platform, target) / "cases"
    try:
        left = read_json(root / baseline["case_file"])
        right = read_json(root / delta["case_file"])
        def shape(case: dict[str, Any]) -> dict[str, Any]:
            step = (case.get("steps") or [case])[0]
            req = step.get("request") or {}
            return {"actor_ref": step.get("actor_ref") or case.get("actor_ref"),
                    "method": req.get("method", "GET"), "path": req.get("path"), "body": req.get("body")}
        a, b = shape(left), shape(right)
        differences = sum(a[key] != b[key] for key in ("actor_ref", "method", "path"))
        body_a, body_b = a["body"], b["body"]
        if isinstance(body_a, dict) and isinstance(body_b, dict):
            differences += sum(body_a.get(key, object()) != body_b.get(key, object()) for key in set(body_a) | set(body_b))
        else:
            differences += body_a != body_b
        return differences == 1
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return False


def evidence_dir(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "evidence"


def list_evidence(platform: str, target: str) -> list[dict[str, Any]]:
    return [read_json(path) for path in sorted(evidence_dir(platform, target).glob("E-*.json"))]


def add_evidence(platform: str, target: str, payload: dict[str, Any]) -> dict[str, Any]:
    payload = dict(payload)
    if payload.get("role") and payload.get("run") and payload.get("case_id"):
        run = str(payload["run"])
        if Path(run).name == run and run not in {".", ".."}:
            result_path = target_dir(platform, target) / "runs" / run / "results.jsonl"
            if result_path.is_file():
                payload.setdefault("artifact_sha256", hashlib.sha256(result_path.read_bytes()).hexdigest())
                try:
                    results = [json.loads(line) for line in result_path.read_text().splitlines()]
                    matches = [item for item in results if isinstance(item, dict) and item.get("case_id") == payload["case_id"]]
                except ValueError:
                    matches = []
                if len(matches) == 1:
                    case_file = str(matches[0].get("case_file") or "")
                    if Path(case_file).name == case_file:
                        case_path = target_dir(platform, target) / "cases" / case_file
                        if case_path.is_file():
                            payload.setdefault("case_sha256", hashlib.sha256(case_path.read_bytes()).hexdigest())
    existing = [row["id"] for row in list_evidence(platform, target)]
    ident = payload.get("id") or next_id(existing, "E")
    require_record_id(ident, "E")
    if ident in existing:
        raise ValueError("Evidence ID already exists")
    record = {
        "schema": SCHEMA_EVIDENCE,
        "id": ident,
        "platform": platform,
        "target": target,
        "hypothesis_id": payload.get("hypothesis_id") or "",
        "utc": utc_now(),
        "run": payload.get("run") or "",
        "case_id": payload.get("case_id") or "",
        "step": payload.get("step") or "",
        "role": payload.get("role") or "",
        "artifact_sha256": payload.get("artifact_sha256") or "",
        "case_sha256": payload.get("case_sha256") or "",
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
        "ownership_path": payload.get("ownership_path") or "",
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
    if record["role"] and record["role"] not in ROLES:
        raise ValueError("Invalid evidence role")
    if record["role"] and verify_artifact(platform, target, record) is None:
        raise ValueError("Evidence role requires a verified linked execution artifact")
    write_json(evidence_dir(platform, target) / (ident + ".json"), record)
    return record


def for_hypothesis(platform: str, target: str, hypothesis_id: str) -> list[dict[str, Any]]:
    return [row for row in list_evidence(platform, target) if row.get("hypothesis_id") == hypothesis_id]


def merge_for_gate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    merged: dict[str, Any] = {
        "artifact_roles": set(),
        "artifact_links": [],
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
        "nonpublic_control_denied": False,
        "read_delta": False,
    }
    for row in rows:
        step = verify_artifact(row.get("platform", ""), row.get("target", ""), row)
        if step and row.get("role") in ROLES:
            if row["role"] == "effect":
                field = row.get("sensitive_field") or row.get("persisted_effect") or ""
                owner = row.get("ownership_path") or ""
                if (not field or not owner or not (step.get("json_paths") or {}).get(field, {}).get("exists") or
                        not (step.get("assertions") or {}).get("json_equals:" + owner)):
                    continue
            merged["artifact_roles"].add(row["role"])
            merged["artifact_links"].append({"role": row["role"], "run": row["run"], "case_id": row["case_id"], "case_file": step["case_file"], "step": row["step"], "artifact_sha256": row["artifact_sha256"], "case_sha256": row["case_sha256"], "actor_ref": step.get("actor_ref"), "credential_group": step.get("credential_group"), "auth_header_present": step.get("auth_header_present"), "method": step.get("method"), "path": step.get("path"), "status": step.get("status")})
        else:
            continue
        for flag in ("reachable_self_owned", "baseline_recorded", "single_delta"):
            merged[flag] = merged[flag] or bool(row.get(flag))
        merged["in_scope"] = merged["in_scope"] and row.get("in_scope", True)
        for field in ("negative_control", "persisted_effect", "sensitive_field", "invariant"):
            if field == "negative_control" and row["role"] != "negative_control":
                continue
            if field in {"persisted_effect", "sensitive_field"} and row["role"] != "effect":
                continue
            if row.get(field) and not merged[field]:
                merged[field] = row[field]
        if row.get("actual") and row["role"] in {"delta", "effect"}:
            merged["actual_behavior"] = row["actual"]
        if row.get("reproduction_status") == "reproduced":
            merged["reproduction_status"] = "reproduced"
        merged["status_only"] = merged["status_only"] and bool(row.get("status_only"))
        merged["matches_fp"] = merged["matches_fp"] or bool(row.get("matches_fp"))
        merged["same_owner"] = merged["same_owner"] or bool(row.get("same_owner"))
        merged["public_data"] = merged["public_data"] or bool(row.get("public_data"))
    roles = merged["artifact_roles"]
    by_role = {role: [link for link in merged["artifact_links"] if link["role"] == role] for role in roles}
    # A repeat must be a fresh execution. Controls cannot reuse the delta case.
    if not (by_role.get("delta") and by_role.get("reproduction") and
            any(a["run"] != b["run"] and a["case_id"] == b["case_id"] and a["actor_ref"] == b["actor_ref"] for a in by_role["delta"] for b in by_role["reproduction"])):
        roles.discard("reproduction")
    if not (by_role.get("baseline") and by_role.get("delta") and by_role.get("negative_control") and
            any(a["run"] == b["run"] and a["actor_ref"] and b["actor_ref"] and
                a["credential_group"] and b["credential_group"] and
                ((a["actor_ref"] != b["actor_ref"] and a["credential_group"] != b["credential_group"]) or
                 (a["actor_ref"] == b["actor_ref"] and a["credential_group"] == b["credential_group"])) and
                _one_request_delta(rows[0]["platform"], rows[0]["target"], a, b)
                for a in by_role["baseline"] for b in by_role["delta"]) and
            any(c["run"] == b["run"] and c["actor_ref"] == b["actor_ref"] and
                c["credential_group"] and c["credential_group"] == b["credential_group"] and c["case_id"] != b["case_id"]
                for c in by_role["negative_control"] for b in by_role["delta"])):
        roles.difference_update({"baseline", "delta", "negative_control"})
    if not (by_role.get("effect") and by_role.get("delta") and
            any(e["run"] == d["run"] and e["actor_ref"] == d["actor_ref"] and
                e["credential_group"] and e["credential_group"] == d["credential_group"] and
                (e["path"] == d["path"] or
                read_json(target_dir(rows[0]["platform"], rows[0]["target"]) / "cases" / e["case_file"]).get("effect_of") == d["case_id"])
                for e in by_role["effect"] for d in by_role["delta"])):
        roles.discard("effect")
    merged["read_delta"] = any(d["method"] == "GET" for d in by_role.get("delta", []))
    merged["nonpublic_control_denied"] = any(
        c["run"] == d["run"] and c["method"] == d["method"] and c["path"] == d["path"] and
        not c["actor_ref"] and not c["credential_group"] and c["auth_header_present"] is False and
        c["status"] in {401, 403, 404}
        for c in by_role.get("public_control", []) for d in by_role.get("delta", [])
    )
    merged["baseline_recorded"] = "baseline" in roles
    merged["single_delta"] = "delta" in roles
    merged["negative_control"] = merged["negative_control"] if "negative_control" in roles else ""
    merged["reachable_self_owned"] = "baseline" in roles
    merged["reproduction_status"] = "reproduced" if "reproduction" in roles else "unreproduced"
    merged["persisted_effect"] = merged["persisted_effect"] if "effect" in roles else ""
    merged["sensitive_field"] = merged["sensitive_field"] if "effect" in roles else ""
    merged["artifact_roles"] = sorted(roles)
    return merged
