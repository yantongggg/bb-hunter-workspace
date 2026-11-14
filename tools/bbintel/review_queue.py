"""Human review queue: a confirmed finding waits here until the researcher accepts or drops it.

Accepting records the decision locally. It does not submit anything to a platform.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import os
import re
import urllib.error
import urllib.request

from .core import PLATFORMS, read_json, require_platform, require_record_id, require_slug, research_dir, utc_now, workspace_root, write_json
from .report import findings_dir, list_findings
from .scope import load_scope
from .visual_evidence import list_visual, verify_visual

DECISIONS = {"accept": "accepted", "drop": "dropped"}
SECRET_PATTERNS = (
    ("bearer token", re.compile(r"(?i)\bbearer\s+[a-z0-9._~+/=-]{16,}")),
    ("authorization header", re.compile(r"(?i)\bauthorization\s*:\s*\S{8,}")),
    ("cookie header", re.compile(r"(?i)\b(?:set-)?cookie\s*:\s*\S{8,}")),
    ("jwt", re.compile(r"\beyJ[a-zA-Z0-9_-]{8,}\.[a-zA-Z0-9_-]{8,}\.[a-zA-Z0-9_-]{8,}")),
    ("aws access key", re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("api key or secret", re.compile(r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\s*[=:]\s*['\"]?[a-z0-9._~+/=-]{12,}")),
)


def _finding_path(platform: str, target: str, finding_id: str) -> Path:
    return findings_dir(platform, target) / (require_record_id(finding_id, "F") + ".json")


def scan_for_secrets(text: str) -> list[str]:
    return sorted({label for label, pattern in SECRET_PATTERNS if pattern.search(text)})


def preflight(platform: str, target: str, finding_id: str) -> dict[str, Any]:
    """Every check that must hold before a finding may be accepted. Returns the failures, not just a boolean."""
    rows = {row["id"]: row for row in list_findings(platform, target)}
    finding = rows.get(finding_id)
    if finding is None:
        return {"ok": False, "checks": {"finding_exists": False}, "failures": ["finding does not exist"]}
    visual = verify_visual(platform, target, finding["hypothesis_id"])
    scope = load_scope(platform, target) or {}
    markdown = findings_dir(platform, target) / (finding_id + ".md")
    text = markdown.read_text(encoding="utf-8") if markdown.is_file() else ""
    text += "\n".join(f"{row.get('step', '')} {row.get('caption', '')}" for row in list_visual(platform, target, finding["hypothesis_id"]))
    leaks = scan_for_secrets(text)
    checks = {
        "gate_confirmed_and_intact": finding.get("status") == "confirmed" and bool(finding.get("integrity_verified")),
        "scope_recorded": (scope.get("retrieval_status") or "missing") != "missing",
        "visual_evidence_verified": visual["ok"],
        "no_secrets_in_report": not leaks,
    }
    failures = [name for name, passed in checks.items() if not passed]
    detail = [*visual["problems"], *[f"possible {label} in report text" for label in leaks]]
    return {"ok": not failures, "checks": checks, "failures": failures, "detail": detail,
            "screenshots": visual["screenshots"], "recordings": visual["recordings"]}


def iter_findings() -> list[tuple[str, str]]:
    root = workspace_root() / "platforms"
    pairs = []
    for platform in PLATFORMS:
        base = root / platform
        if base.is_dir():
            pairs.extend((platform, path.name) for path in sorted(base.iterdir()) if (path / "research" / "findings").is_dir())
    return pairs


def pending() -> list[dict[str, Any]]:
    queue = []
    for platform, target in iter_findings():
        for finding in list_findings(platform, target):
            if (finding.get("review") or {}).get("status") == "pending":
                queue.append({"platform": platform, "target": target, "finding": finding,
                              "preflight": preflight(platform, target, finding["id"])})
    return queue


def decide(platform: str, target: str, finding_id: str, decision: str, note: str = "") -> dict[str, Any]:
    require_platform(platform)
    require_slug(target, "target")
    if decision not in DECISIONS:
        raise ValueError("decision must be accept or drop")
    path = _finding_path(platform, target, finding_id)
    finding = read_json(path)
    if (finding.get("review") or {}).get("status") != "pending":
        raise ValueError("Finding is not awaiting review")
    if decision == "accept":
        checked = preflight(platform, target, finding_id)
        if not checked["ok"]:
            raise ValueError("Preflight failed: " + ", ".join(checked["failures"]))
    finding["review"] = {"status": DECISIONS[decision], "decided_at": utc_now(), "note": note.strip()[:500]}
    if decision == "drop":
        finding["status"] = "dropped"
    write_json(path, finding)
    return finding


def notify_pending(finding: dict[str, Any]) -> dict[str, Any]:
    """Tell the researcher a finding is waiting, through ntfy.

    The message carries only the finding ID and a link. Program names and vulnerability details never leave the machine,
    because the default ntfy server is public. Set BB_NTFY_TOPIC (and BB_NTFY_SERVER for a self-hosted server).
    """
    topic = os.environ.get("BB_NTFY_TOPIC", "").strip()
    if not topic:
        return {"sent": False, "reason": "BB_NTFY_TOPIC is not set"}
    server = os.environ.get("BB_NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    headers = {"Title": "BB Hunter: finding awaiting review", "Priority": "high", "Tags": "mag"}
    dashboard = os.environ.get("BB_REVIEW_URL", "").strip()
    if dashboard:
        headers["Click"] = dashboard
    request = urllib.request.Request(f"{server}/{topic}", data=f"{finding['id']} is ready for accept or drop.".encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=10):
            return {"sent": True}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {"sent": False, "reason": str(exc)}
