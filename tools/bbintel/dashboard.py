"""Dashboard metrics from real files. No hardcoded operational status."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .core import PLATFORMS, read_json, research_dir, utc_now, workspace_root
from .hypothesis import list_hypotheses
from .knowledge import stats as knowledge_stats
from .multi_model_validation import validation_center
from .scope import load_scope
from .session import load_active


def iter_targets() -> list[dict[str, str]]:
    rows = []
    root = workspace_root() / "platforms"
    if not root.is_dir():
        return rows
    for platform in PLATFORMS:
        base = root / platform
        if not base.is_dir():
            continue
        for target in sorted(p for p in base.iterdir() if p.is_dir()):
            if (target / "target.json").is_file():
                rows.append({"platform": platform, "target": target.name, "path": str(target)})
    return rows


def target_metrics(platform: str, target: str) -> dict[str, Any]:
    directory = workspace_root() / "platforms" / platform / target
    config = read_json(directory / "target.json", default={})
    cases = list((directory / "cases").glob("*.json")) if (directory / "cases").is_dir() else []
    runs_dir = directory / "runs"
    run_dirs = [p for p in runs_dir.iterdir() if p.is_dir()] if runs_dir.is_dir() else []
    last_run = max((p.name for p in run_dirs), default="")
    hyps = list_hypotheses(platform, target) if (research_dir(platform, target)).exists() else []
    by_status: dict[str, int] = {}
    for hyp in hyps:
        status = hyp.get("status") or "untested"
        by_status[status] = by_status.get(status, 0) + 1
    findings = list((research_dir(platform, target) / "findings").glob("F-*.json")) if (research_dir(platform, target) / "findings").is_dir() else []
    scope = load_scope(platform, target)
    session = load_active(platform, target)
    model_path = research_dir(platform, target) / "model.json"
    return {
        "platform": platform,
        "target": target,
        "base_url_configured": bool(config.get("base_url")),
        "lab": bool(config.get("lab")),
        "cases": len(cases),
        "runs": len(run_dirs),
        "last_run": last_run,
        "hypotheses": len(hyps),
        "hypotheses_by_status": by_status,
        "findings": len(findings),
        "model": model_path.is_file(),
        "scope_status": (scope or {}).get("retrieval_status") or "missing",
        "scope_source": (scope or {}).get("source_kind") or "unrecorded",
        "session_phase": (session or {}).get("phase") or "no_active_session",
        "session_id": (session or {}).get("id") or "",
        "confirmed": by_status.get("confirmed", 0),
        "likely": by_status.get("likely", 0),
        "disproved": by_status.get("disproved", 0),
    }


def overview() -> dict[str, Any]:
    targets = [target_metrics(row["platform"], row["target"]) for row in iter_targets()]
    return {
        "utc": utc_now(),
        "targets": len(targets),
        "cases": sum(t["cases"] for t in targets),
        "runs": sum(t["runs"] for t in targets),
        "hypotheses": sum(t["hypotheses"] for t in targets),
        "confirmed_findings": sum(t["confirmed"] for t in targets),
        "knowledge": knowledge_stats(),
        "validation_center": validation_center(),
        "items": targets,
        "note": "Counts come from files on disk. Empty research/ means that target has no structured hypotheses yet.",
    }


def render_text(data: dict[str, Any] | None = None) -> str:
    data = data or overview()
    lines = [
        "# BB Hunter status",
        "",
        f"Generated: {data['utc']}",
        f"Targets: {data['targets']}  Cases: {data['cases']}  Runs: {data['runs']}  Hypotheses: {data['hypotheses']}  Confirmed: {data['confirmed_findings']}",
        "",
        "## Knowledge",
        "",
        str(data["knowledge"]),
        "",
        "| Platform | Target | Cases | Runs | Hyps | Confirmed | Scope | Session |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for item in data["items"]:
        lines.append(
            f"| {item['platform']} | {item['target']} | {item['cases']} | {item['runs']} | {item['hypotheses']} | {item['confirmed']} | {item['scope_status']} | {item['session_phase']} |"
        )
    lines.append("")
    validation = data.get("validation_center") or {}
    lines.extend([
        "## Validation Center",
        "",
        f"Candidate: {validation.get('candidate_commit') or 'not frozen'}",
        f"Manifest: {(validation.get('manifest_integrity') or {}).get('status', 'PENDING')}",
        f"Candidate binding: {(validation.get('candidate_binding') or {}).get('status', 'PENDING')}",
        f"DeepSeek evaluation: {(validation.get('deepseek_evaluation') or {}).get('status', 'PENDING')}",
        f"Claude review: {(validation.get('claude_review') or {}).get('status', 'PENDING')}",
        f"Claude independent retest: {(validation.get('claude_retest') or {}).get('status', 'PENDING')}",
        f"Regression: {(validation.get('regression_results') or {}).get('status', 'PENDING')}",
        f"Final readiness: {validation.get('final_readiness_verdict', 'PENDING')}",
        "",
        "Reviewer recommendations are advisory and remain separate from verified test outcomes.",
        "",
    ])
    return "\n".join(lines)
