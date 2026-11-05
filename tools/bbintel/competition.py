"""Deadline-aware Software Testing Competition Mode.

This module manages testing artifacts; it does not confirm security findings or
pretend that planned tests were executed.
"""
from __future__ import annotations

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
        "test_conditions": [],
        "test_cases": [],
        "executions": [],
        "defects": [],
        "nonfunctional_observations": [],
        "summary": None,
        "resource_usage": {"model_calls": 0, "tool_calls": 0, "estimated_cost_usd": 0.0},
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


def record_plan(run_id: str, plan: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    required = ("objective", "scope", "risks", "approach", "constraints", "schedule", "exit_criteria")
    missing = [key for key in required if not plan.get(key)]
    if missing:
        raise CompetitionError("Test plan missing: " + ", ".join(missing))
    state = load_run(run_id, root)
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
    if defect["id"] in {row.get("id") for row in state["defects"]}:
        raise CompetitionError("Duplicate defect ID")
    state["defects"].append({**defect, "status": status, "recorded_utc": utc_now()})
    state["events"].append({"utc": utc_now(), "type": "DEFECT_RECORDED", "defect_id": defect["id"]})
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


def scorecard(state: dict[str, Any]) -> dict[str, Any]:
    executed = state["executions"]
    verified = [row for row in executed if row["verification_status"] == "VERIFIED"]
    reproduced = [row for row in state["defects"] if row.get("status") == "REPRODUCED"]
    categories = {
        "test_plan": "PASS" if state["plan"] else "PENDING",
        "analysis_and_design": "PASS" if state["test_conditions"] else "PENDING",
        "test_implementation": "PASS" if state["test_cases"] else "PENDING",
        "execution_and_bug_reporting": "PASS" if verified and reproduced else "INCONCLUSIVE",
        "summary_report": "PASS" if state["summary"] else "PENDING",
        "nonfunctional_testing": "PASS" if state["nonfunctional_observations"] else "PENDING",
    }
    return {
        "categories": categories,
        "complete_core_categories": sum(value == "PASS" for value in categories.values()),
        "verified_executions": len(verified),
        "reproduced_defects": len(reproduced),
        "note": "Category readiness only; this is not an official competition score.",
    }


def status(run_id: str, root: Path | None = None, now: str | None = None) -> dict[str, Any]:
    state = load_run(run_id, root)
    return {
        "run_id": run_id,
        "application": state["application"],
        "clock": phase(state, now),
        "scorecard": scorecard(state),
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
    lines = [
        f"# Competition Test Report — {state['application']}", "",
        f"Run: `{run_id}`", f"Environment: {state['environment']}", "",
        "## Readiness", "",
        "| Category | Status |", "| --- | --- |",
    ]
    lines.extend(f"| {key.replace('_', ' ').title()} | {value} |" for key, value in card["categories"].items())
    lines.extend(["", "## Executions", ""])
    for row in state["executions"]:
        lines.append(f"- {row['case_id']}: {row['status']} / {row['verification_status']} — {row['actual']}")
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
