"""Deadline-aware Software Testing Competition Mode.

This module manages testing artifacts; it does not confirm security findings or
pretend that planned tests were executed.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .core import ROOT, read_json, utc_now, write_json

COMPETITION_ROOT = ROOT / "competition" / "runs"
SCHEMA = "bbintel.competition_run.v1"
RUN_ID = re.compile(r"[A-Z0-9][A-Z0-9._-]{2,79}")
EXECUTION_STATUSES = ("PASS", "FAIL", "BLOCKED", "INCONCLUSIVE")
VERIFICATION_STATUSES = ("VERIFIED", "UNVERIFIED")
DEFECT_STATUSES = ("CANDIDATE", "REPRODUCED", "REJECTED", "DUPLICATE")
SCHEDULE = (
    (0, 10, "TEST_PLANNING"),
    (10, 30, "ANALYSIS_AND_DESIGN"),
    (30, 100, "CORE_EXECUTION"),
    (100, 130, "NEGATIVE_SECURITY_NONFUNCTIONAL"),
    (130, 155, "REPRODUCTION_AND_EVIDENCE"),
    (155, 172, "SUMMARY_REPORTING"),
    (172, 180, "SUBMISSION_VALIDATION"),
)


class CompetitionError(RuntimeError):
    pass


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def _run_dir(run_id: str, root: Path | None = None) -> Path:
    if not RUN_ID.fullmatch(run_id):
        raise CompetitionError("Invalid competition run ID")
    return (root or COMPETITION_ROOT) / run_id


def _state_path(run_id: str, root: Path | None = None) -> Path:
    return _run_dir(run_id, root) / "run.json"


def load_run(run_id: str, root: Path | None = None) -> dict[str, Any]:
    state = read_json(_state_path(run_id, root))
    if state.get("schema") != SCHEMA or state.get("run_id") != run_id:
        raise CompetitionError("Invalid competition run record")
    return state


def init_run(
    run_id: str,
    application: str,
    environment: str,
    *,
    duration_minutes: int = 180,
    root: Path | None = None,
    now: str | None = None,
) -> dict[str, Any]:
    if duration_minutes < 30 or duration_minutes > 360:
        raise CompetitionError("Competition duration must be between 30 and 360 minutes")
    path = _state_path(run_id, root)
    if path.exists():
        raise FileExistsError(str(path))
    started = _parse_time(now or utc_now())
    state = {
        "schema": SCHEMA,
        "run_id": run_id,
        "application": application.strip()[:300],
        "environment": environment.strip()[:500],
        "started_utc": started.isoformat().replace("+00:00", "Z"),
        "deadline_utc": (started + timedelta(minutes=duration_minutes)).isoformat().replace("+00:00", "Z"),
        "duration_minutes": duration_minutes,
        "status": "RUNNING",
        "plan": None,
        "planning_freeze": None,
        "test_conditions": [],
        "test_cases": [],
        "executions": [],
        "defects": [],
        "evidence_reviews": [],
        "nonfunctional_observations": [],
        "summary": None,
        "resource_usage": {
            "measurement_status": "UNAVAILABLE",
            "model_calls": None,
            "tool_calls": None,
            "estimated_cost_usd": None,
        },
        "events": [{"utc": utc_now(), "type": "RUN_INITIALIZED"}],
    }
    if not state["application"] or not state["environment"]:
        raise CompetitionError("Application and environment are required")
    write_json(path, state)
    return state


def phase(state: dict[str, Any], now: str | None = None) -> dict[str, Any]:
    current = _parse_time(now or utc_now())
    started = _parse_time(state["started_utc"])
    deadline = _parse_time(state["deadline_utc"])
    elapsed = max(0.0, (current - started).total_seconds() / 60)
    remaining = max(0.0, (deadline - current).total_seconds() / 60)
    normalized = elapsed * 180 / state["duration_minutes"]
    name = "CLOSED"
    for lower, upper, candidate in SCHEDULE:
        if lower <= normalized < upper:
            name = candidate
            break
    freeze_discovery = normalized >= 172
    priority = (
        "Validate and submit existing artifacts; do not start new exploration"
        if freeze_discovery else
        "Finish required reports before pursuing additional low-confidence defects"
        if normalized >= 155 else
        "Execute the highest-risk unfinished condition and preserve evidence"
    )
    return {
        "phase": name,
        "elapsed_minutes": round(elapsed, 1),
        "remaining_minutes": round(remaining, 1),
        "discovery_frozen": freeze_discovery,
        "priority": priority,
    }


def _save(run_id: str, state: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    state["updated_utc"] = utc_now()
    write_json(_state_path(run_id, root), state)
    return state


def _artifact_sha256(value: Any) -> str:
    body = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(body).hexdigest()


def _design_artifact(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "test_conditions": state["test_conditions"],
        "test_cases": state["test_cases"],
    }


def _is_local_ref(reference: Any) -> bool:
    """A local evidence path is bound by the finalize manifest; a URL is not."""
    return bool(str(reference or "").strip()) and "://" not in str(reference)


def _designed_case_ids(state: dict[str, Any]) -> list[str]:
    return [str(case.get("id")) for case in state["test_cases"] if isinstance(case, dict)]


def _verify_planning_freeze(state: dict[str, Any]) -> None:
    freeze = state.get("planning_freeze")
    if not freeze:
        raise CompetitionError("Planning baseline is not frozen")
    if (
        _artifact_sha256(state["plan"]) != freeze.get("plan_sha256")
        or _artifact_sha256(_design_artifact(state)) != freeze.get("design_sha256")
    ):
        raise CompetitionError("Frozen planning baseline hash mismatch")


def record_plan(run_id: str, plan: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    required = ("objective", "scope", "risks", "approach", "constraints", "schedule", "exit_criteria")
    missing = [key for key in required if not plan.get(key)]
    if missing:
        raise CompetitionError("Test plan missing: " + ", ".join(missing))
    state = load_run(run_id, root)
    if state.get("planning_freeze"):
        raise CompetitionError("The planning baseline is frozen and cannot be replaced")
    state["plan"] = {**plan, "recorded_utc": utc_now()}
    state["events"].append({"utc": utc_now(), "type": "TEST_PLAN_RECORDED"})
    return _save(run_id, state, root)


def record_design(run_id: str, design: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    conditions = design.get("test_conditions")
    cases = design.get("test_cases")
    if not isinstance(conditions, list) or not conditions:
        raise CompetitionError("At least one test condition is required")
    if not isinstance(cases, list) or not cases:
        raise CompetitionError("At least one executable test case is required")
    ids: set[str] = set()
    for case in cases:
        ident = str(case.get("id") or "") if isinstance(case, dict) else ""
        if not re.fullmatch(r"TC-[0-9]{3,5}", ident) or ident in ids:
            raise CompetitionError("Test case IDs must be unique TC-NNN values")
        ids.add(ident)
        for field in ("preconditions", "steps", "expected"):
            if not case.get(field):
                raise CompetitionError(f"{ident} missing {field}")
    state = load_run(run_id, root)
    if state.get("planning_freeze"):
        raise CompetitionError("The planning baseline is frozen and cannot be replaced")
    state["test_conditions"] = conditions
    state["test_cases"] = cases
    state["events"].append({"utc": utc_now(), "type": "TEST_DESIGN_RECORDED"})
    return _save(run_id, state, root)


def record_execution(
    run_id: str,
    *,
    case_id: str,
    status: str,
    actual: str,
    evidence_refs: list[str],
    verification_status: str,
    root: Path | None = None,
) -> dict[str, Any]:
    if status not in EXECUTION_STATUSES or verification_status not in VERIFICATION_STATUSES:
        raise CompetitionError("Invalid execution or verification status")
    state = load_run(run_id, root)
    if case_id not in {case.get("id") for case in state["test_cases"]}:
        raise CompetitionError("Unknown test case ID")
    if verification_status == "VERIFIED" and not evidence_refs:
        raise CompetitionError("Verified execution requires evidence references")
    if verification_status == "VERIFIED" and not any(_is_local_ref(ref) for ref in evidence_refs):
        raise CompetitionError("Verified execution requires at least one local evidence file that finalize can hash")
    if not state.get("plan") or not state.get("test_conditions") or not state.get("test_cases"):
        raise CompetitionError("Complete plan and design are required before execution")
    if not state.get("planning_freeze"):
        frozen = utc_now()
        state["planning_freeze"] = {
            "frozen_utc": frozen,
            "plan_sha256": _artifact_sha256(state["plan"]),
            "design_sha256": _artifact_sha256(_design_artifact(state)),
        }
        state["events"].append({
            "utc": frozen,
            "type": "PLANNING_BASELINE_FROZEN",
            "plan_sha256": state["planning_freeze"]["plan_sha256"],
            "design_sha256": state["planning_freeze"]["design_sha256"],
        })
    else:
        _verify_planning_freeze(state)
    row = {
        "case_id": case_id,
        "executed_utc": utc_now(),
        "status": status,
        "verification_status": verification_status,
        "actual": actual.strip()[:5000],
        "evidence_refs": evidence_refs,
    }
    state["executions"].append(row)
    state["events"].append({"utc": utc_now(), "type": "TEST_EXECUTED", "case_id": case_id})
    return _save(run_id, state, root)


def record_defect(run_id: str, defect: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    required = ("id", "title", "severity", "preconditions", "steps", "expected", "actual", "impact")
    missing = [key for key in required if not defect.get(key)]
    if missing:
        raise CompetitionError("Defect missing: " + ", ".join(missing))
    if not re.fullmatch(r"BUG-[0-9]{3,5}", str(defect["id"])):
        raise CompetitionError("Defect ID must be BUG-NNN")
    status = defect.get("status", "CANDIDATE")
    if status not in DEFECT_STATUSES:
        raise CompetitionError("Invalid defect status")
    evidence = defect.get("evidence_refs") or []
    reproductions = int(defect.get("reproduction_count") or 0)
    if status == "REPRODUCED" and (reproductions < 2 or not evidence):
        raise CompetitionError("Reproduced defect requires two attempts and evidence")
    state = load_run(run_id, root)
    case_ids = defect.get("case_ids", [])
    if not isinstance(case_ids, list) or not all(isinstance(item, str) for item in case_ids):
        raise CompetitionError("Defect case_ids must be a list of test case IDs")
    unknown = sorted(set(case_ids) - set(_designed_case_ids(state)))
    if unknown:
        raise CompetitionError("Defect references unknown test cases: " + ", ".join(unknown))
    defect = {**defect, "case_ids": list(dict.fromkeys(case_ids))}
    if status == "REPRODUCED":
        aligned = any(
            review.get("claim_type") == "DEFECT"
            and review.get("claim_id") == defect["id"]
            and review.get("alignment") == "ALIGNED"
            for review in state.get("evidence_reviews", [])
        )
        if not aligned:
            raise CompetitionError("Reproduced defect requires an aligned primary-evidence review")
    if defect["id"] in {row.get("id") for row in state["defects"]}:
        raise CompetitionError("Duplicate defect ID")
    state["defects"].append({**defect, "status": status, "recorded_utc": utc_now()})
    state["events"].append({"utc": utc_now(), "type": "DEFECT_RECORDED", "defect_id": defect["id"]})
    return _save(run_id, state, root)


def record_evidence_review(run_id: str, review: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    required = ("claim_type", "claim_id", "reviewer", "evidence_refs", "alignment", "disposition", "notes")
    missing = [key for key in required if not review.get(key)]
    if missing:
        raise CompetitionError("Evidence review missing: " + ", ".join(missing))
    if review["claim_type"] not in {"DEFECT", "EXECUTION"}:
        raise CompetitionError("Invalid evidence-review claim type")
    if review["alignment"] not in {"ALIGNED", "CONTRADICTED", "INCONCLUSIVE"}:
        raise CompetitionError("Invalid evidence-review alignment")
    if review.get("native_resolution_reviewed") is not True:
        raise CompetitionError("Primary evidence must be reviewed at native resolution")
    state = load_run(run_id, root)
    if review["claim_type"] == "DEFECT" and review["claim_id"] not in {
        row.get("id") for row in state["defects"]
    }:
        raise CompetitionError("Unknown defect claim")
    if review["claim_type"] == "EXECUTION" and review["claim_id"] not in {
        row.get("case_id") for row in state["executions"]
    }:
        raise CompetitionError("Unknown execution claim")
    state.setdefault("evidence_reviews", []).append({**review, "recorded_utc": utc_now()})
    state["events"].append({
        "utc": utc_now(),
        "type": "PRIMARY_EVIDENCE_REVIEWED",
        "claim_type": review["claim_type"],
        "claim_id": review["claim_id"],
        "alignment": review["alignment"],
    })
    return _save(run_id, state, root)


def reclassify_defect(run_id: str, change: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    required = ("defect_id", "new_status", "reason", "reviewer", "evidence_refs")
    missing = [key for key in required if not change.get(key)]
    if missing:
        raise CompetitionError("Defect reclassification missing: " + ", ".join(missing))
    if change["new_status"] not in DEFECT_STATUSES:
        raise CompetitionError("Invalid defect status")
    state = load_run(run_id, root)
    defect = next((row for row in state["defects"] if row.get("id") == change["defect_id"]), None)
    if defect is None:
        raise CompetitionError("Unknown defect ID")
    old_status = defect["status"]
    old_count = int(defect.get("reproduction_count") or 0)
    old_evidence = list(defect.get("evidence_refs") or [])
    new_count = int(change.get("reproduction_count", old_count) or 0)
    reviews = [
        row for row in state.get("evidence_reviews", [])
        if row.get("claim_type") == "DEFECT" and row.get("claim_id") == defect["id"]
    ]
    if change["new_status"] == "REPRODUCED":
        if new_count < 2:
            raise CompetitionError("Reproduced defect requires two attempts and evidence")
        if not any(row.get("alignment") == "ALIGNED" for row in reviews):
            raise CompetitionError("Reproduced defect requires an aligned primary-evidence review")
    if change["new_status"] == "REJECTED":
        if not any(row.get("alignment") == "CONTRADICTED" for row in reviews):
            raise CompetitionError("Rejected defect requires contradictory primary evidence")
        new_count = 0
    linked_case_id = change.get("linked_case_id")
    execution = None
    if linked_case_id:
        linked_status = change.get("linked_execution_status")
        linked_actual = str(change.get("linked_execution_actual") or "").strip()
        if linked_status not in EXECUTION_STATUSES or not linked_actual:
            raise CompetitionError("Linked execution reconciliation requires a valid status and actual result")
        execution = next(
            (row for row in reversed(state["executions"]) if row.get("case_id") == linked_case_id),
            None,
        )
        if execution is None:
            raise CompetitionError("Unknown linked execution case ID")
        if linked_case_id not in (defect.get("case_ids") or []):
            raise CompetitionError("Linked execution is not one of the defect's test cases")
        if execution["status"] != "FAIL":
            raise CompetitionError(
                "BLOCKED, INCONCLUSIVE, and PASS outcomes require a new verified execution; "
                "defect reclassification cannot rewrite them"
            )
        if execution["status"] == "FAIL" and linked_status != "FAIL" and change["new_status"] != "REJECTED":
            raise CompetitionError(
                "A FAIL execution can only be reconciled away from FAIL by rejecting its defect "
                "with contradictory primary evidence"
            )
    changed = utc_now()
    defect.update({
        "status": change["new_status"],
        "reproduction_count": new_count,
        "evidence_refs": list(change["evidence_refs"]),
        "last_reclassified_utc": changed,
    })
    state["events"].append({
        "utc": changed,
        "type": "DEFECT_RECLASSIFIED",
        "defect_id": defect["id"],
        "from": old_status,
        "to": change["new_status"],
        "prior_reproduction_count": old_count,
        "new_reproduction_count": new_count,
        "prior_evidence_refs": old_evidence,
        "reason": str(change["reason"])[:2000],
        "reviewer": str(change["reviewer"])[:300],
        "evidence_refs": list(change["evidence_refs"]),
    })
    if execution is not None:
        linked_status = change["linked_execution_status"]
        linked_actual = str(change["linked_execution_actual"]).strip()
        old_execution_status = execution["status"]
        execution.update({
            "status": linked_status,
            "actual": linked_actual[:5000],
            "reconciled_utc": changed,
            "reconciled_from": old_execution_status,
            "reconciled_by": str(change["reviewer"])[:300],
            "reconciliation_reason": str(change["reason"])[:2000],
        })
        state["events"].append({
            "utc": changed,
            "type": "EXECUTION_RECONCILED",
            "case_id": linked_case_id,
            "from": old_execution_status,
            "to": linked_status,
            "reason": str(change["reason"])[:2000],
            "reviewer": str(change["reviewer"])[:300],
            "evidence_refs": list(change["evidence_refs"]),
        })
    return _save(run_id, state, root)


def record_nonfunctional(run_id: str, observation: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    if observation.get("category") not in {
        "USABILITY", "ACCESSIBILITY", "RESPONSIVE", "COMPATIBILITY",
        "ERROR_RECOVERY", "RELIABILITY", "SECURITY", "PERFORMANCE",
    }:
        raise CompetitionError("Invalid non-functional category")
    if not observation.get("method") or not observation.get("result"):
        raise CompetitionError("Non-functional observation requires method and result")
    if observation.get("verified") and not observation.get("evidence_refs"):
        raise CompetitionError("Verified non-functional observation requires evidence")
    state = load_run(run_id, root)
    state["nonfunctional_observations"].append({**observation, "recorded_utc": utc_now()})
    state["events"].append({"utc": utc_now(), "type": "NONFUNCTIONAL_RECORDED"})
    return _save(run_id, state, root)


def record_summary(run_id: str, summary: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    required = ("coverage", "results", "residual_risks", "release_recommendation", "confidence")
    missing = [key for key in required if not summary.get(key)]
    if missing:
        raise CompetitionError("Summary missing: " + ", ".join(missing))
    if summary["release_recommendation"] not in {"GO", "CONDITIONAL-GO", "NO-GO"}:
        raise CompetitionError("Invalid release recommendation")
    state = load_run(run_id, root)
    state["summary"] = {**summary, "recorded_utc": utc_now()}
    state["events"].append({"utc": utc_now(), "type": "SUMMARY_RECORDED"})
    return _save(run_id, state, root)


def finalize_run(
    run_id: str,
    manifest_ref: str,
    *,
    root: Path | None = None,
    now: str | None = None,
) -> dict[str, Any]:
    state = load_run(run_id, root)
    if state.get("status") != "RUNNING":
        raise CompetitionError("Competition run is not running")
    _verify_planning_freeze(state)
    current = (now or utc_now())
    if not phase(state, current)["discovery_frozen"]:
        raise CompetitionError("Run can only be finalized during the submission-validation window")
    if not state.get("summary"):
        raise CompetitionError("Final summary is required before closing the run")
    card = scorecard(state)
    if card["complete_core_categories"] != 6:
        raise CompetitionError(
            "All six competition artifact categories must be ready before closing the run"
            + (": " + "; ".join(card["blockers"]) if card["blockers"] else "")
        )
    run_dir = _run_dir(run_id, root).resolve()
    manifest_path = (run_dir / manifest_ref).resolve()
    if manifest_path == run_dir or run_dir not in manifest_path.parents:
        raise CompetitionError("Manifest reference must stay inside the run directory")
    if not manifest_path.is_file():
        raise CompetitionError("Manifest file is missing")
    manifest = read_json(manifest_path)
    if not isinstance(manifest, dict) or not manifest:
        raise CompetitionError("Manifest must be a non-empty JSON object")
    if manifest.get("run_id") != run_id:
        raise CompetitionError("Manifest run_id does not match run")
    entries = manifest.get("files")
    if not isinstance(entries, list) or not entries:
        raise CompetitionError("Manifest must contain at least one file entry")
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or not all(entry.get(key) is not None for key in ("path", "size", "sha256")):
            raise CompetitionError("Manifest contains an invalid file entry")
        relative = str(entry["path"])
        if relative in seen:
            raise CompetitionError("Manifest contains duplicate file paths")
        seen.add(relative)
        artifact = (run_dir / relative).resolve()
        if artifact == run_dir or run_dir not in artifact.parents or not artifact.is_file():
            raise CompetitionError(f"Manifest mismatch for {relative}")
        body = artifact.read_bytes()
        if len(body) != int(entry["size"]) or hashlib.sha256(body).hexdigest() != entry["sha256"]:
            raise CompetitionError(f"Manifest mismatch for {relative}")
    referenced: set[str] = set()
    for collection in ("executions", "defects", "nonfunctional_observations", "evidence_reviews"):
        for row in state.get(collection, []):
            for reference in row.get("evidence_refs") or []:
                value = str(reference)
                if "://" not in value:
                    referenced.add(str(Path(value)))
    uncovered = sorted(referenced - seen)
    if uncovered:
        raise CompetitionError("Evidence references not covered by manifest: " + ", ".join(uncovered))
    completed = _parse_time(current).isoformat().replace("+00:00", "Z")
    state["status"] = "COMPLETE"
    state["completed_utc"] = completed
    state["manifest_ref"] = str(Path(manifest_ref))
    state["events"].append({
        "utc": completed,
        "type": "RUN_COMPLETED",
        "manifest_ref": str(Path(manifest_ref)),
    })
    return _save(run_id, state, root)


def _latest_executions(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for row in state["executions"]:
        latest[row["case_id"]] = row
    return latest


def _sample(ids: list[str], limit: int = 10) -> str:
    return ", ".join(ids[:limit]) + (f" (+{len(ids) - limit} more)" if len(ids) > limit else "")


def scorecard(state: dict[str, Any]) -> dict[str, Any]:
    """Readiness from evidence, not from the mere existence of artifacts.

    * Every designed case needs a disposition: a VERIFIED PASS/FAIL, or an explicit BLOCKED or
      INCONCLUSIVE outcome. Unexecuted or unverified PASS/FAIL cases keep execution open.
    * Every case whose latest outcome is FAIL needs a REPRODUCED defect that names it in case_ids.
    * Non-functional testing needs at least one verified observation with evidence.
    * A GO summary is inconsistent while any case is open, failing, blocked or inconclusive, or
      while any defect is REPRODUCED.
    """
    designed = _designed_case_ids(state)
    latest = _latest_executions(state)
    # Only a verified PASS or FAIL is a tested outcome; a BLOCKED/INCONCLUSIVE row never counts as testing.
    verified = [row for row in latest.values()
                if row["verification_status"] == "VERIFIED" and row.get("status") in {"PASS", "FAIL"}]

    def dispositioned(case_id: str) -> bool:
        row = latest.get(case_id)
        return bool(row) and (row["verification_status"] == "VERIFIED" or row.get("status") in {"BLOCKED", "INCONCLUSIVE"})

    open_cases = [case_id for case_id in designed if not dispositioned(case_id)]
    failing = sorted(case_id for case_id, row in latest.items() if row.get("status") == "FAIL")
    reproduced = [row for row in state["defects"] if row.get("status") == "REPRODUCED"]
    reported_cases = {case_id for row in reproduced for case_id in row.get("case_ids") or []}
    unreported = [case_id for case_id in failing if case_id not in reported_cases]
    not_clean = sorted(case_id for case_id, row in latest.items() if row.get("status") in {"BLOCKED", "INCONCLUSIVE"})
    verified_nfr = [row for row in state["nonfunctional_observations"] if row.get("verified") and row.get("evidence_refs")]
    summary = state["summary"]
    go_conflicts = []
    if summary and summary.get("release_recommendation") == "GO":
        if open_cases:
            go_conflicts.append(f"{len(open_cases)} case(s) without a verified outcome")
        if failing:
            go_conflicts.append(f"{len(failing)} failing case(s)")
        if not_clean:
            go_conflicts.append(f"{len(not_clean)} blocked/inconclusive case(s)")
        if reproduced:
            go_conflicts.append(f"{len(reproduced)} reproduced defect(s)")

    blockers = []
    if open_cases:
        blockers.append(f"{len(open_cases)} of {len(designed)} designed cases have no verified outcome or explicit BLOCKED/INCONCLUSIVE disposition: {_sample(open_cases)}")
    if unreported:
        blockers.append(f"FAIL case(s) without a REPRODUCED defect naming them in case_ids: {_sample(unreported)}")
    if not verified:
        blockers.append("No verified PASS or FAIL execution")
    if state["nonfunctional_observations"] and not verified_nfr:
        blockers.append("Non-functional observations are all unverified or lack evidence")
    if go_conflicts:
        blockers.append("Summary recommends GO despite " + "; ".join(go_conflicts))

    execution_ready = bool(designed and verified and not open_cases and not unreported)
    categories = {
        "test_plan": "PASS" if state["plan"] else "PENDING",
        "analysis_and_design": "PASS" if state["test_conditions"] else "PENDING",
        "test_implementation": "PASS" if state["test_cases"] else "PENDING",
        "execution_and_bug_reporting": "PASS" if execution_ready else "INCONCLUSIVE",
        "summary_report": "PENDING" if not summary else ("INCONCLUSIVE" if go_conflicts else "PASS"),
        "nonfunctional_testing": "PASS" if verified_nfr else ("INCONCLUSIVE" if state["nonfunctional_observations"] else "PENDING"),
    }
    return {
        "categories": categories,
        "complete_core_categories": sum(value == "PASS" for value in categories.values()),
        "coverage": {"designed_cases": len(designed), "dispositioned_cases": len(designed) - len(open_cases)},
        "verified_executions": len(verified),
        "reproduced_defects": len(reproduced),
        "blockers": blockers,
        "note": "Category readiness only; this is not an official competition score.",
    }


def execution_outcomes(state: dict[str, Any]) -> dict[str, int]:
    return {
        status: sum(1 for row in state["executions"] if row.get("status") == status)
        for status in EXECUTION_STATUSES
    }


def planning_baseline(state: dict[str, Any]) -> dict[str, Any]:
    freeze = state.get("planning_freeze")
    if not freeze:
        return {"status": "PENDING", "integrity": "PENDING"}
    matches = (
        _artifact_sha256(state["plan"]) == freeze.get("plan_sha256")
        and _artifact_sha256(_design_artifact(state)) == freeze.get("design_sha256")
    )
    return {
        "status": "FROZEN" if matches else "TAMPERED",
        "integrity": "PASS" if matches else "FAIL",
        "frozen_utc": freeze.get("frozen_utc"),
        "plan_sha256": freeze.get("plan_sha256"),
        "design_sha256": freeze.get("design_sha256"),
    }


def status(run_id: str, root: Path | None = None, now: str | None = None) -> dict[str, Any]:
    state = load_run(run_id, root)
    return {
        "run_id": run_id,
        "application": state["application"],
        "clock": phase(state, now),
        "scorecard": scorecard(state),
        "planning_baseline": planning_baseline(state),
        "execution_outcomes": execution_outcomes(state),
        "counts": {
            "conditions": len(state["test_conditions"]),
            "cases": len(state["test_cases"]),
            "executions": len(state["executions"]),
            "defects": len(state["defects"]),
            "nonfunctional": len(state["nonfunctional_observations"]),
        },
    }


def render_report(run_id: str, root: Path | None = None) -> str:
    state = load_run(run_id, root)
    card = scorecard(state)
    baseline = planning_baseline(state)
    lines = [
        f"# Competition Test Report — {state['application']}", "",
        f"Run: `{run_id}`", f"Environment: {state['environment']}", "",
        f"Planning baseline: **{baseline['status']}**", "",
        "## Readiness", "",
        "| Category | Status |", "| --- | --- |",
    ]
    lines.extend(f"| {key.replace('_', ' ').title()} | {value} |" for key, value in card["categories"].items())
    coverage = card["coverage"]
    lines.extend(["", f"Coverage: {coverage['dispositioned_cases']} of {coverage['designed_cases']} designed cases dispositioned"])
    if card["blockers"]:
        lines.extend(["", "Readiness blockers:", ""])
        lines.extend(f"- {blocker}" for blocker in card["blockers"])
    outcomes = execution_outcomes(state)
    lines.extend([
        "", "## Executions", "",
        " | ".join(f"{status}: {outcomes[status]}" for status in EXECUTION_STATUSES), "",
    ])
    for row in state["executions"]:
        line = f"- {row['case_id']}: {row['status']} / {row['verification_status']} — {row['actual']}"
        if row.get("reconciled_from"):
            line += (f" (reconciled from {row['reconciled_from']} by {row.get('reconciled_by', 'unknown')}: "
                     f"{row.get('reconciliation_reason', '')})")
        lines.append(line)
    lines.extend(["", "## Defects", ""])
    for row in state["defects"]:
        lines.append(f"- {row['id']} [{row['severity']}] {row['title']} — {row['status']}")
    lines.extend(["", "## Non-functional observations", ""])
    for row in state["nonfunctional_observations"]:
        lines.append(f"- {row['category']}: {row['result']}")
    lines.extend(["", "## Test summary", ""])
    if state["summary"]:
        summary = state["summary"]
        lines.extend([
            str(summary["results"]), "",
            f"Residual risks: {summary['residual_risks']}",
            f"Release recommendation: **{summary['release_recommendation']}**",
            f"Confidence: {summary['confidence']}",
        ])
    else:
        lines.append("Not yet recorded.")
    lines.append("")
    return "\n".join(lines)
