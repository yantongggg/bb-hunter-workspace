"""Turn an observed lab candidate into linked runner controls, then use the gate."""
from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path

import run_cases

from .core import read_json, target_dir, write_json
from .evidence import add_evidence
from .report import confirm_finding


def validate_lab_candidate(target: str, candidate: dict, state: dict) -> dict:
    root = target_dir("lab", target)
    config = read_json(root / "target.json")
    if candidate.get("endpoint_template"):
        declared = [x for x in config.get("research_endpoints", [])
                    if x.get("path_template") == candidate["endpoint_template"] and
                    x.get("access_intent") == "owner_only"]
        if not declared or candidate.get("access_intent") != "owner_only":
            return {"confirmed": False, "failed_controls": [{"role": "semantic_intent", "verdict": "MISSING"}],
                    "runs": []}
    owner, reader = candidate["owner"], candidate["reader"]
    collection = str(config["discovery_path"])
    detail = str(candidate.get("endpoint_template") or config["detail_path_template"])
    suffix = "?" + candidate["path"].split("?", 1)[1] if "?" in candidate["path"] else ""
    owner_rows = next(x["owned_resources"] for x in state["observations"]
                      if x["actor"] == owner and x["path"] == collection)
    reader_rows = next(x["owned_resources"] for x in state["observations"]
                       if x["actor"] == reader and x["path"] == collection)
    own = next(x for x in owner_rows if detail.replace("{id}", str(x["id"])) + suffix == candidate["path"])
    if not reader_rows or not candidate.get("hypothesis_id"):
        raise ValueError("Independent owned control and persisted hypothesis required")
    reader_own = reader_rows[0]
    if reader_own["id"] == own["id"]:
        raise ValueError("Control must be a distinct owned resource")
    base = config["base_url"].rstrip("/")
    cases_dir = root / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)
    nonce = uuid.uuid4().hex[:12]
    specs = {
        "baseline": (owner, candidate["path"], 200, own["owner_id"]),
        "delta": (reader, candidate["path"], 200, own["owner_id"]),
        "negative_control": (reader, detail.replace("{id}", str(reader_own["id"])) + suffix, 200, reader_own["owner_id"]),
        "effect": (reader, candidate["path"], 200, own["owner_id"]),
        "public_control": (None, candidate["path"], 401, None),
    }
    files = {}
    for role, (actor, path, expected_status, expected_owner) in specs.items():
        ident = f"AUTO-{nonce.upper()}-{role.upper()}"
        request = {"method": "GET", "path": path}
        if actor:
            request["headers"] = {"Authorization": "Bearer ${ACTOR_TOKEN}"}
        assertion = {"status": expected_status}
        if expected_owner is not None:
            assertion["json_equals"] = {"owner_id": expected_owner}
        if role == "effect":
            assertion["json_exists"] = ["amount"]
        path_file = cases_dir / (ident + ".json")
        write_json(path_file, {"id": ident, "actor_ref": actor, "request": request, "assert": assertion})
        files[role] = path_file

    run_ids = ["auto-" + uuid.uuid4().hex for _ in range(2)]
    result_rows = {}
    for index, run_id in enumerate(run_ids):
        run_dir = root / "runs" / run_id
        run_dir.mkdir(parents=True, exist_ok=False)
        roles = tuple(specs) if index == 0 else ("delta",)
        credential_groups = {}
        rows = []
        for role in roles:
            path_file = files[role]
            case = read_json(path_file)
            result = run_cases.run_case(base, config, case, 12, "lab", target, credential_groups)
            rows.append({"case_file": path_file.name, "case_id": case["id"], "base_url": base,
                         **result})
            result_rows[(run_id, role)] = rows[-1]
        output = run_dir / "results.jsonl"
        output.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))
    failures = [{"role": role, "verdict": result_rows[(run_ids[0], role)]["verdict"]}
                for role in specs if result_rows[(run_ids[0], role)]["verdict"] != "PASS"]
    if result_rows[(run_ids[1], "delta")]["verdict"] != "PASS":
        failures.append({"role": "reproduction", "verdict": result_rows[(run_ids[1], "delta")]["verdict"]})
    if failures:
        return {"confirmed": False, "failed_controls": failures, "runs": run_ids}
    for role in (*specs, "reproduction"):
        source_role = "delta" if role == "reproduction" else role
        run_id = run_ids[1] if role == "reproduction" else run_ids[0]
        output = root / "runs" / run_id / "results.jsonl"
        case_file = files[source_role]
        add_evidence("lab", target, {"hypothesis_id": candidate["hypothesis_id"],
            "run": run_id, "case_id": read_json(case_file)["id"],
            "step": read_json(case_file)["id"], "role": role,
            "artifact_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
            "case_sha256": hashlib.sha256(case_file.read_bytes()).hexdigest(),
            "in_scope": True, "actual": "Independent actor read owner-listed lab resource",
            "negative_control": "Reader's own resource remained accessible",
            "sensitive_field": "amount" if role == "effect" else "",
            "ownership_path": "owner_id", "reproduction_status": "reproduced",
            "status_only": False})
    result = confirm_finding("lab", target, candidate["hypothesis_id"])
    return {"confirmed": bool(result["gate"]["confirmed"]),
            "finding_id": (result["finding"] or {}).get("id"), "runs": run_ids,
            "failed_controls": []}
