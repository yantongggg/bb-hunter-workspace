"""Evidence-bound finding lifecycle state machine. Sidecar architecture.

Sidecar files (F-<id>.lifecycle.json) carry lifecycle state without modifying
the existing finding dict format.  Gate checks run live on evidence passed at
each transition — the sidecar stores workflow metadata only.
"""
from __future__ import annotations

import hashlib
import json
from enum import Enum
from pathlib import Path
from typing import Any

from .core import CONFIRMATION_REQUIREMENTS, utc_now


class FindingState(str, Enum):
    LEAD = "LEAD"
    REPRODUCED = "REPRODUCED"
    INDEPENDENT_CONFIRMED = "INDEPENDENT_CONFIRMED"
    SECONDARY_REVIEWED = "SECONDARY_REVIEWED"
    NOTIFICATION_READY = "NOTIFICATION_READY"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    SUBMITTED = "SUBMITTED"       # transitions TO this always raise SubmissionDisabledError
    BLOCKED = "BLOCKED"
    INCONCLUSIVE = "INCONCLUSIVE"
    REJECTED = "REJECTED"         # terminal
    DUPLICATE = "DUPLICATE"       # terminal


LEGAL_FORWARD: dict[FindingState, set[FindingState]] = {
    FindingState.LEAD: {
        FindingState.REPRODUCED, FindingState.BLOCKED,
        FindingState.INCONCLUSIVE, FindingState.REJECTED, FindingState.DUPLICATE,
    },
    FindingState.REPRODUCED: {
        FindingState.INDEPENDENT_CONFIRMED, FindingState.BLOCKED,
        FindingState.INCONCLUSIVE, FindingState.REJECTED,
    },
    FindingState.INDEPENDENT_CONFIRMED: {
        FindingState.SECONDARY_REVIEWED, FindingState.BLOCKED, FindingState.REJECTED,
    },
    FindingState.SECONDARY_REVIEWED: {
        FindingState.NOTIFICATION_READY, FindingState.BLOCKED, FindingState.REJECTED,
    },
    FindingState.NOTIFICATION_READY: {
        FindingState.HUMAN_REVIEW, FindingState.BLOCKED,
    },
    FindingState.HUMAN_REVIEW: {
        FindingState.SUBMITTED,
    },
}

SCHEMA = "finding-lifecycle.v1"

_HEX = frozenset("0123456789abcdef")


class InvalidTransitionError(Exception):
    pass


class SubmissionDisabledError(Exception):
    pass


class StaleApprovalError(Exception):
    pass


class ForgedReceiptError(Exception):
    pass


class DuplicateFindingError(Exception):
    pass


class InsufficientEvidenceError(Exception):
    pass


# ── SHA helpers ──────────────────────────────────────────────────────────────

def compute_finding_sha(finding_id: str, finding_dir: str | Path) -> str:
    path = Path(finding_dir) / f"{finding_id}.json"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compute_evidence_sha(evidence: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()


# ── Internal helpers ─────────────────────────────────────────────────────────

def _sidecar_path(finding_id: str, finding_dir: Path) -> Path:
    return finding_dir / f"{finding_id}.lifecycle.json"


def _write_sidecar(sidecar: dict[str, Any], path: Path) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
    tmp.rename(path)


def _validate_history(history: list[dict[str, Any]]) -> None:
    if not history:
        return
    first = history[0]
    if first.get("from") is not None or first.get("to") != FindingState.LEAD.value:
        raise ForgedReceiptError("Invalid initial state_history entry")
    for i in range(1, len(history)):
        prev_to = history[i - 1].get("to")
        entry = history[i]
        curr_from = entry.get("from")
        curr_to = entry.get("to")
        if curr_from != prev_to:
            raise ForgedReceiptError(
                f"state_history 'from' mismatch at index {i}: expected {prev_to!r}, got {curr_from!r}"
            )
        try:
            from_state = FindingState(curr_from)
            to_state = FindingState(curr_to)
        except ValueError as exc:
            raise ForgedReceiptError(f"Unknown state in history: {exc}") from exc
        if to_state not in LEGAL_FORWARD.get(from_state, set()):
            raise ForgedReceiptError(
                f"Illegal transition in state_history: {curr_from} → {curr_to}"
            )


# States where sidecar claiming them while finding is "unverified" is contradictory.
_CONTRADICTORY_THRESHOLD = {
    FindingState.INDEPENDENT_CONFIRMED,
    FindingState.SECONDARY_REVIEWED,
    FindingState.NOTIFICATION_READY,
    FindingState.HUMAN_REVIEW,
    FindingState.SUBMITTED,
}


def _check_evidence_requirements(finding: dict[str, Any], evidence: dict[str, Any]) -> list[str]:
    """Mirror adversary.evidence_completeness using the passed evidence dict (live gate check)."""
    artifact_roles = set(evidence.get("artifact_roles") or [])
    expected_behavior = str(finding.get("expected") or finding.get("invariant") or "")
    actual_behavior = str(evidence.get("actual_behavior") or finding.get("actual") or "")
    platform = finding.get("platform", "")

    checks: dict[str, bool] = {
        "invariant_stated": bool(expected_behavior.strip() or evidence.get("invariant")),
        "in_scope": evidence.get("in_scope") is True,
        "reachable_self_owned": bool(evidence.get("reachable_self_owned")),
        "baseline_recorded": bool(evidence.get("baseline_recorded")),
        "single_delta": bool(evidence.get("single_delta")),
        "expected_vs_actual": bool(
            expected_behavior and actual_behavior and "delta" in artifact_roles
        ),
        "negative_control": bool(
            evidence.get("negative_control") and "negative_control" in artifact_roles
        ),
        "nonpublic_control": not evidence.get("read_delta") or bool(evidence.get("nonpublic_control_denied")),
        "semantic_intent_review": platform == "lab",
        "persisted_effect_or_sensitive_field": bool(
            "effect" in artifact_roles
            and (evidence.get("persisted_effect") or evidence.get("sensitive_field"))
        ),
        "not_status_only": not bool(evidence.get("status_only")),
        "not_matching_fp": not bool(evidence.get("matches_fp")),
        "reproduced": (
            evidence.get("reproduction_status") == "reproduced"
            and "reproduction" in artifact_roles
        ),
    }
    return [name for name in CONFIRMATION_REQUIREMENTS if not checks.get(name)]


# ── Public API ───────────────────────────────────────────────────────────────

def load_lifecycle(finding_id: str, finding_dir: str | Path) -> dict[str, Any]:
    """Load (or initialise) the lifecycle sidecar for a finding.

    Raises:
        ValueError:         Finding JSON not found.
        StaleApprovalError: bound_sha mismatch on a non-LEAD sidecar, or sidecar
                            claims a confirmed state while finding is "unverified".
        ForgedReceiptError: state_history contains an illegal transition.
    """
    finding_dir = Path(finding_dir)
    sidecar_file = _sidecar_path(finding_id, finding_dir)
    finding_file = finding_dir / f"{finding_id}.json"

    if not finding_file.is_file():
        raise ValueError(f"Finding file not found: {finding_file}")

    if not sidecar_file.is_file():
        sha = compute_finding_sha(finding_id, finding_dir)
        sidecar: dict[str, Any] = {
            "schema": SCHEMA,
            "finding_id": finding_id,
            "state": FindingState.LEAD.value,
            "bound_sha": sha,
            "secondary_review_pending": False,
            "secondary_review_verdict": None,
            "human_approval_token": None,
            "duplicate_of": None,
            "state_history": [
                {"from": None, "to": FindingState.LEAD.value, "utc": utc_now(),
                 "evidence_sha": None, "reason": None}
            ],
        }
        _write_sidecar(sidecar, sidecar_file)
        return sidecar

    sidecar = json.loads(sidecar_file.read_text(encoding="utf-8"))

    # Validate history integrity before trusting any other fields.
    _validate_history(sidecar.get("state_history") or [])

    state = FindingState(sidecar.get("state", FindingState.LEAD.value))

    # Contradictory-state check: sidecar claims confirmed but finding canonical status disagrees.
    if state in _CONTRADICTORY_THRESHOLD:
        try:
            finding_data = json.loads(finding_file.read_text(encoding="utf-8"))
            if finding_data.get("status") == "unverified":
                raise StaleApprovalError(
                    f"Sidecar claims {state.value} but canonical finding {finding_id} is 'unverified'"
                )
        except (json.JSONDecodeError, OSError):
            pass

    # bound_sha check: skip for LEAD (finding may not be finalised yet).
    if state != FindingState.LEAD:
        current_sha = compute_finding_sha(finding_id, finding_dir)
        if sidecar.get("bound_sha") != current_sha:
            raise StaleApprovalError(
                f"Finding {finding_id} was modified since the last lifecycle transition"
            )

    return sidecar


def check_duplicate(finding_id: str, finding_dir: str | Path) -> bool:
    """Return True if any OTHER finding in finding_dir is at or above INDEPENDENT_CONFIRMED."""
    finding_dir = Path(finding_dir)
    above_ic = {
        FindingState.INDEPENDENT_CONFIRMED,
        FindingState.SECONDARY_REVIEWED,
        FindingState.NOTIFICATION_READY,
        FindingState.HUMAN_REVIEW,
    }
    own_sidecar_name = f"{finding_id}.lifecycle.json"
    for path in finding_dir.glob("*.lifecycle.json"):
        if path.name == own_sidecar_name:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if FindingState(data.get("state", "LEAD")) in above_ic:
                return True
        except (ValueError, KeyError, OSError):
            continue
    return False


def advance_state(
    finding_id: str,
    finding_dir: str | Path,
    to_state: FindingState | str,
    evidence: dict[str, Any],
    **kwargs: Any,
) -> dict[str, Any]:
    """Advance finding_id to to_state, enforcing all evidence and integrity gates.

    Raises:
        InvalidTransitionError:    Attempted transition is not in LEGAL_FORWARD.
        SubmissionDisabledError:   to_state == SUBMITTED (permanently disabled).
        ForgedReceiptError:        evidence_sha does not match evidence contents.
        StaleApprovalError:        bound_sha mismatch (finding modified since last advance).
        InsufficientEvidenceError: State-specific evidence requirements not met.
        DuplicateFindingError:     Duplicate promotion attempt.
    """
    finding_dir = Path(finding_dir)
    to_state = FindingState(to_state)

    # 1. Load sidecar — validates sha, history, contradictory state.
    sidecar = load_lifecycle(finding_id, finding_dir)
    current_state = FindingState(sidecar["state"])

    # 2. Legal-transition check.
    if to_state not in LEGAL_FORWARD.get(current_state, set()):
        raise InvalidTransitionError(
            f"Cannot transition from {current_state.value} to {to_state.value}"
        )

    # 3. SUBMITTED is permanently disabled.
    if to_state == FindingState.SUBMITTED:
        raise SubmissionDisabledError(
            "Autonomous submission is permanently disabled; human action required"
        )

    # 4. Evidence-receipt integrity.
    evidence_body = {k: v for k, v in evidence.items() if k != "evidence_sha"}
    if evidence.get("evidence_sha") != compute_evidence_sha(evidence_body):
        raise ForgedReceiptError("evidence_sha does not match evidence contents")

    # 5. Finding-integrity check (defence-in-depth; also covers LEAD transitions).
    current_sha = compute_finding_sha(finding_id, finding_dir)
    if sidecar.get("bound_sha") != current_sha:
        raise StaleApprovalError(
            f"Finding {finding_id} was modified since the lifecycle was last updated"
        )

    # 6. State-specific gates.
    if to_state == FindingState.REPRODUCED:
        artifact_hash = evidence.get("artifact_hash", "")
        if not (
            isinstance(artifact_hash, str)
            and len(artifact_hash) == 64
            and artifact_hash == artifact_hash.lower()
            and all(c in _HEX for c in artifact_hash)
        ):
            raise InsufficientEvidenceError(
                "artifact_hash must be a 64-character lowercase hexadecimal string"
            )

    elif to_state == FindingState.INDEPENDENT_CONFIRMED:
        finding_data = json.loads(
            (finding_dir / f"{finding_id}.json").read_text(encoding="utf-8")
        )
        # Scope check is live; evidence must attest in_scope=True.
        if evidence.get("in_scope") is not True:
            raise InsufficientEvidenceError("out-of-scope")
        # Full 13-requirement gate — mirrors adversary.evidence_completeness.
        failing = _check_evidence_requirements(finding_data, evidence)
        if failing:
            raise InsufficientEvidenceError(f"Missing: {', '.join(failing)}")
        # Duplicate check.
        if check_duplicate(finding_id, finding_dir):
            raise DuplicateFindingError(
                "Another finding is already at or above INDEPENDENT_CONFIRMED"
            )

    elif to_state == FindingState.SECONDARY_REVIEWED:
        sidecar["secondary_review_pending"] = True
        sidecar["secondary_review_verdict"] = None

    elif to_state == FindingState.NOTIFICATION_READY:
        if sidecar.get("secondary_review_pending") or sidecar.get("secondary_review_verdict") != "GO":
            raise InsufficientEvidenceError(
                "secondary_review_pending must be False and secondary_review_verdict must be 'GO'"
            )

    elif to_state == FindingState.HUMAN_REVIEW:
        token = kwargs.get("human_approval_token")
        if not token or not isinstance(token, str):
            raise InsufficientEvidenceError("human_approval_token must be a non-empty string")
        sidecar["human_approval_token"] = token

    # Terminal-state metadata.
    if to_state == FindingState.DUPLICATE:
        sidecar["duplicate_of"] = kwargs.get("duplicate_of")

    # 7. Commit transition.
    new_sha = compute_finding_sha(finding_id, finding_dir)
    sidecar["state"] = to_state.value
    sidecar["bound_sha"] = new_sha
    sidecar["state_history"].append({
        "from": current_state.value,
        "to": to_state.value,
        "utc": utc_now(),
        "evidence_sha": evidence.get("evidence_sha"),
        "reason": kwargs.get("reason"),
    })
    _write_sidecar(sidecar, _sidecar_path(finding_id, finding_dir))

    return sidecar
