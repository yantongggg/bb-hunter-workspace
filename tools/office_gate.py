"""Pure, fail-closed eligibility decision for an Agent Office report package."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class GateDecision:
    allow: bool
    missing: tuple[str, ...]


def delivery_gate(package: dict[str, Any], mission: dict[str, Any]) -> GateDecision:
    """Evaluate a package without I/O, mutation, or submission side effects."""
    missing: list[str] = []
    policy = package.get("policy") or {}
    target = package.get("target") or {}
    evidence = package.get("evidence") or {}
    visual = package.get("visual") or {}
    review = package.get("review") or {}
    program = target.get("program")

    if not (policy.get("current") is True and policy.get("record_id")
            and policy.get("program") == program and not policy.get("ambiguous")
            and all(target.get(key) in (policy.get("allowed") or {}).get(key, ())
                    for key in ("asset", "path", "bug_class", "method"))
            and all(target.get(key) not in (policy.get("excluded") or {}).get(key, ())
                    for key in ("asset", "path", "bug_class", "method"))):
        missing.append("current_program_policy")
    if not evidence.get("replayable_poc"):
        missing.append("replayable_poc")
    if not evidence.get("baseline"):
        missing.append("baseline")
    if not evidence.get("negative_control"):
        missing.append("negative_control")
    if not evidence.get("linked_effect"):
        missing.append("linked_effect")
    if evidence.get("evidence_gate_passed") is not True:
        missing.append("evidence_gate")

    screenshot = visual.get("screenshot") or {}
    equivalent = visual.get("nonvisual") or {}
    # A run_dir with results.jsonl counts as nonvisual replayable evidence for API findings.
    run_dir_evidence = package.get("run_dir") and package.get("evidence", {}).get("replayable_poc")
    if not ((screenshot.get("artifact_ref") and screenshot.get("redacted") is True
             and screenshot.get("claude_check_passed") is True)
            or (equivalent.get("reason") and equivalent.get("replayable_evidence_ref"))
            or run_dir_evidence):
        missing.append("visual_or_equivalent_proof")

    if not (review.get("receipt_id") and review.get("reviewer_id")):
        missing.append("independent_review")
    if not (review.get("severity") in {"P0", "P1", "P2"}
            and review.get("program_scale") == program
            and review.get("program_class_allowed") is True):
        missing.append("program_severity")
    # Cleanup only required for write/destructive bug classes; read-only findings skip it.
    _write_classes = {"rce", "injection", "sqli", "xss", "csrf", "ssrf", "write",
                      "file-upload", "account-takeover", "privilege-escalation"}
    if (target.get("bug_class") or "").lower() in _write_classes:
        if package.get("cleanup_resolved") is not True:
            missing.append("cleanup_resolved")
    if package.get("submitted_before") is not False:
        missing.append("not_previously_submitted")
    if not (mission.get("submit_external") is True
            and program in (mission.get("submit_programs") or ())):
        missing.append("submit_external_grant")
    return GateDecision(not missing, tuple(missing))
