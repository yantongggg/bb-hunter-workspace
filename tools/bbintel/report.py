"""Finding records and sanitized report rendering. No fabricated impact."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import SCHEMA_FINDING
from .adversary import gate_confirmation
from .core import ensure_research_layout, next_id, read_json, research_dir, utc_now, write_json
from .evidence import for_hypothesis, merge_for_gate
from .hypothesis import load_hypothesis, save_hypothesis


def findings_dir(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "findings"


def list_findings(platform: str, target: str) -> list[dict[str, Any]]:
    from .adversary import evidence_completeness

    rows = []
    for path in sorted(findings_dir(platform, target).glob("F-*.json")):
        row = read_json(path)
        try:
            valid = evidence_completeness(load_hypothesis(platform, target, row["hypothesis_id"]))["complete"]
        except (ValueError, FileNotFoundError, KeyError):
            valid = False
        row["integrity_verified"] = valid
        if row.get("status") == "confirmed" and not valid:
            row["status"] = "unverified"
        rows.append(row)
    return rows


def confirm_finding(platform: str, target: str, hypothesis_id: str, demonstrated_impact: str = "") -> dict[str, Any]:
    hyp = load_hypothesis(platform, target, hypothesis_id)
    evidence = merge_for_gate(for_hypothesis(platform, target, hypothesis_id))
    gate = gate_confirmation(hyp, evidence)
    if not gate["confirmed"]:
        return {"finding": None, "gate": gate}
    hyp["demonstrated_impact"] = evidence.get("persisted_effect") or evidence.get("sensitive_field") or ""
    save_hypothesis(hyp)
    existing = [row["id"] for row in list_findings(platform, target)]
    ident = next_id(existing, "F")
    finding = {
        "schema": SCHEMA_FINDING,
        "id": ident,
        "platform": platform,
        "target": target,
        "hypothesis_id": hypothesis_id,
        "title": hyp.get("title") or hypothesis_id,
        "category": hyp.get("category"),
        "status": "confirmed",
        "invariant": hyp.get("expected_behavior"),
        "expected": hyp.get("expected_behavior"),
        "actual": hyp.get("actual_behavior"),
        "demonstrated_impact": hyp.get("demonstrated_impact"),
        "root_cause": hyp.get("notes") or "",
        "limitations": "Impact is limited to the demonstrated self-owned fixtures.",
        "confidence": hyp.get("confidence"),
        "artifact_links": hyp.get("confirmation_artifacts") or [],
        "utc": utc_now(),
    }
    write_json(findings_dir(platform, target) / (ident + ".json"), finding)
    markdown = render_markdown(finding, hyp, evidence)
    md_path = findings_dir(platform, target) / (ident + ".md")
    md_path.write_text(markdown, encoding="utf-8")
    reports = Path(research_dir(platform, target)).parent / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / (ident + ".md")).write_text(markdown, encoding="utf-8")
    return {"finding": finding, "gate": gate, "markdown": str(md_path)}


def render_markdown(finding: dict[str, Any], hyp: dict[str, Any], evidence: dict[str, Any]) -> str:
    lines = [
        f"# {finding['id']} — {finding.get('title')}",
        "",
        f"- **Status:** {finding.get('status')}",
        f"- **Category:** {finding.get('category')}",
        f"- **Hypothesis:** {finding.get('hypothesis_id')}",
        f"- **Validator:** confirmation gate (code), not model plausibility",
        "",
        "## Security invariant",
        "",
        finding.get("invariant") or hyp.get("expected_behavior") or "",
        "",
        "## Prerequisites",
        "",
        "Self-owned A/B fixtures. No credentials in this file.",
        "",
        "## Minimal reproduction",
        "",
        hyp.get("next_research_direction") or "See linked run and case.",
        "",
        "## Expected vs actual",
        "",
        f"- Expected: {(finding.get('expected') or '—').strip()}",
        f"- Actual: {(finding.get('actual') or '—').strip()}",
        "",
        "## Confirmed impact",
        "",
        finding.get("demonstrated_impact") or "Not demonstrated.",
        "",
        "## Evidence",
        "",
        f"- Baseline recorded: {evidence.get('baseline_recorded')}",
        f"- Single delta: {evidence.get('single_delta')}",
        f"- Negative control: {evidence.get('negative_control') or '—'}",
        f"- Persisted effect: {evidence.get('persisted_effect') or '—'}",
        f"- Sensitive field: {evidence.get('sensitive_field') or '—'}",
        f"- Reproduction: {evidence.get('reproduction_status')}",
        *[f"- Linked run: {link['run']} / {link['case_id']} / {link['step']} sha256={link['artifact_sha256']}" for link in evidence.get("artifact_links") or []],
        "",
        "## Root cause and remediation",
        "",
        finding.get("root_cause") or "Server-side authorization or invariant missing for the demonstrated operation.",
        "",
        "## Limitations",
        "",
        finding.get("limitations") or "",
        "",
        "Do not treat unverified blast radius as fact.",
        "",
    ]
    return "\n".join(lines)
