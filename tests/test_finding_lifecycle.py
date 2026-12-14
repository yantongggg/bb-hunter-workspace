#!/usr/bin/env python3
"""Adversarial acceptance tests for the evidence-bound finding lifecycle state machine."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.finding_lifecycle import (
    DuplicateFindingError,
    FindingState,
    ForgedReceiptError,
    InsufficientEvidenceError,
    InvalidTransitionError,
    StaleApprovalError,
    SubmissionDisabledError,
    advance_state,
    check_duplicate,
    compute_evidence_sha,
    compute_finding_sha,
    load_lifecycle,
)


class TestFindingLifecycle(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.finding_dir = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _write_finding(self, finding_id: str, **overrides) -> dict:
        finding = {
            "schema": "bbintel.finding.v1",
            "id": finding_id,
            "platform": "lab",
            "target": "shop-lab",
            "hypothesis_id": "H-001",
            "title": "Test finding",
            "status": "confirmed",
            "expected": "B cannot read A's data",
            "actual": "B read A's data",
            "invariant": "Authorization is enforced",
        }
        finding.update(overrides)
        path = self.finding_dir / f"{finding_id}.json"
        path.write_text(json.dumps(finding), encoding="utf-8")
        return finding

    def _make_evidence(self, **extra) -> dict:
        """Build evidence dict with correct evidence_sha."""
        body = {k: v for k, v in extra.items() if k != "evidence_sha"}
        return {**body, "evidence_sha": compute_evidence_sha(body)}

    def _full_evidence(self) -> dict:
        """Evidence that passes all 13 confirmation requirements for a lab/shop-lab finding."""
        body = {
            "in_scope": True,
            "reachable_self_owned": True,
            "baseline_recorded": True,
            "single_delta": True,
            "actual_behavior": "B read A's data via swapped id",
            "negative_control": "B reads B-owned object: 200",
            "nonpublic_control_denied": True,
            "persisted_effect": "data stored in DB",
            "sensitive_field": "amount",
            "reproduction_status": "reproduced",
            "artifact_roles": ["delta", "negative_control", "effect", "reproduction"],
            "status_only": False,
            "matches_fp": False,
            "read_delta": False,
        }
        return self._make_evidence(**body)

    def _artifact_hash(self) -> str:
        return "a" * 64

    def _advance_to_reproduced(self, finding_id: str) -> dict:
        evidence = self._make_evidence(artifact_hash=self._artifact_hash())
        return advance_state(finding_id, self.finding_dir, FindingState.REPRODUCED, evidence)

    def _advance_to_ic(self, finding_id: str) -> dict:
        self._advance_to_reproduced(finding_id)
        return advance_state(
            finding_id, self.finding_dir, FindingState.INDEPENDENT_CONFIRMED, self._full_evidence()
        )

    def _advance_to_sr(self, finding_id: str) -> dict:
        self._advance_to_ic(finding_id)
        return advance_state(
            finding_id, self.finding_dir, FindingState.SECONDARY_REVIEWED, self._make_evidence()
        )

    def _set_secondary_review_go(self, finding_id: str) -> None:
        """Simulate an external secondary reviewer approving the finding."""
        sidecar_file = self.finding_dir / f"{finding_id}.lifecycle.json"
        sidecar = json.loads(sidecar_file.read_text(encoding="utf-8"))
        sidecar["secondary_review_pending"] = False
        sidecar["secondary_review_verdict"] = "GO"
        sidecar_file.write_text(json.dumps(sidecar), encoding="utf-8")

    def _advance_to_nr(self, finding_id: str) -> dict:
        self._advance_to_sr(finding_id)
        self._set_secondary_review_go(finding_id)
        return advance_state(
            finding_id, self.finding_dir, FindingState.NOTIFICATION_READY, self._make_evidence()
        )

    # ── Tests 1–16 (original spec) ───────────────────────────────────────────

    def test_lead_to_reproduced_valid(self):
        """artifact_hash is 64-char hex; transition succeeds."""
        self._write_finding("F-001")
        evidence = self._make_evidence(artifact_hash=self._artifact_hash())
        sidecar = advance_state("F-001", self.finding_dir, FindingState.REPRODUCED, evidence)
        self.assertEqual(sidecar["state"], FindingState.REPRODUCED.value)

    def test_reproduced_to_independent_confirmed_all_pass(self):
        """All 13 gate controls pass; state reaches INDEPENDENT_CONFIRMED."""
        self._write_finding("F-001")
        self._advance_to_reproduced("F-001")
        sidecar = advance_state(
            "F-001", self.finding_dir, FindingState.INDEPENDENT_CONFIRMED, self._full_evidence()
        )
        self.assertEqual(sidecar["state"], FindingState.INDEPENDENT_CONFIRMED.value)

    def test_reproduced_blocked_negative_control_fails(self):
        """Evidence without negative_control → InsufficientEvidenceError."""
        self._write_finding("F-001")
        self._advance_to_reproduced("F-001")
        body = {
            "in_scope": True,
            "reachable_self_owned": True,
            "baseline_recorded": True,
            "single_delta": True,
            "actual_behavior": "B read A's data",
            "persisted_effect": "stored",
            "sensitive_field": "amount",
            "reproduction_status": "reproduced",
            # artifact_roles excludes "negative_control"
            "artifact_roles": ["delta", "effect", "reproduction"],
            "status_only": False,
            "matches_fp": False,
            "read_delta": False,
        }
        evidence = self._make_evidence(**body)
        with self.assertRaises(InsufficientEvidenceError):
            advance_state("F-001", self.finding_dir, FindingState.INDEPENDENT_CONFIRMED, evidence)

    def test_reproduced_blocked_out_of_scope(self):
        """Target marked out-of-scope → InsufficientEvidenceError."""
        self._write_finding("F-001")
        self._advance_to_reproduced("F-001")
        body = {k: v for k, v in self._full_evidence().items() if k != "evidence_sha"}
        body["in_scope"] = False
        evidence = self._make_evidence(**{k: v for k, v in body.items()})
        with self.assertRaises(InsufficientEvidenceError) as ctx:
            advance_state("F-001", self.finding_dir, FindingState.INDEPENDENT_CONFIRMED, evidence)
        self.assertIn("out-of-scope", str(ctx.exception))

    def test_independent_to_secondary_reviewed_pending_set(self):
        """INDEPENDENT_CONFIRMED → SECONDARY_REVIEWED sets pending=True, verdict=None."""
        self._write_finding("F-001")
        sidecar = self._advance_to_sr("F-001")
        self.assertTrue(sidecar["secondary_review_pending"])
        self.assertIsNone(sidecar["secondary_review_verdict"])

    def test_notification_ready_blocked_pending_true(self):
        """secondary_review_pending=True → InsufficientEvidenceError on NOTIFICATION_READY."""
        self._write_finding("F-001")
        self._advance_to_sr("F-001")
        # Do NOT call _set_secondary_review_go — pending stays True.
        with self.assertRaises(InsufficientEvidenceError):
            advance_state(
                "F-001", self.finding_dir, FindingState.NOTIFICATION_READY, self._make_evidence()
            )

    def test_notification_ready_blocked_inconclusive_verdict(self):
        """secondary_review_verdict='INCONCLUSIVE' → InsufficientEvidenceError."""
        self._write_finding("F-001")
        self._advance_to_sr("F-001")
        sidecar_file = self.finding_dir / "F-001.lifecycle.json"
        sidecar = json.loads(sidecar_file.read_text(encoding="utf-8"))
        sidecar["secondary_review_pending"] = False
        sidecar["secondary_review_verdict"] = "INCONCLUSIVE"
        sidecar_file.write_text(json.dumps(sidecar), encoding="utf-8")
        with self.assertRaises(InsufficientEvidenceError):
            advance_state(
                "F-001", self.finding_dir, FindingState.NOTIFICATION_READY, self._make_evidence()
            )

    def test_human_review_requires_token(self):
        """No token → InsufficientEvidenceError; valid token → state reaches HUMAN_REVIEW."""
        self._write_finding("F-001")
        self._advance_to_nr("F-001")
        with self.assertRaises(InsufficientEvidenceError):
            advance_state(
                "F-001", self.finding_dir, FindingState.HUMAN_REVIEW, self._make_evidence()
            )
        sidecar = advance_state(
            "F-001", self.finding_dir, FindingState.HUMAN_REVIEW, self._make_evidence(),
            human_approval_token="secure-token-abc123",
        )
        self.assertEqual(sidecar["state"], FindingState.HUMAN_REVIEW.value)

    def test_submitted_raises_disabled(self):
        """HUMAN_REVIEW → SUBMITTED always raises SubmissionDisabledError."""
        self._write_finding("F-001")
        self._advance_to_nr("F-001")
        advance_state(
            "F-001", self.finding_dir, FindingState.HUMAN_REVIEW, self._make_evidence(),
            human_approval_token="token-xyz",
        )
        with self.assertRaises(SubmissionDisabledError):
            advance_state("F-001", self.finding_dir, FindingState.SUBMITTED, self._make_evidence())

    def test_forged_receipt_rejected(self):
        """Tampered evidence_sha field → ForgedReceiptError."""
        self._write_finding("F-001")
        evidence = {"artifact_hash": self._artifact_hash(), "evidence_sha": "00" * 32}
        with self.assertRaises(ForgedReceiptError):
            advance_state("F-001", self.finding_dir, FindingState.REPRODUCED, evidence)

    def test_stale_approval_rejected(self):
        """Modify F-<id>.json bytes after bound_sha is set → StaleApprovalError."""
        self._write_finding("F-001")
        self._advance_to_reproduced("F-001")
        # Modify the finding after the lifecycle transition committed the sha.
        finding_file = self.finding_dir / "F-001.json"
        data = json.loads(finding_file.read_text(encoding="utf-8"))
        data["title"] = "modified"
        finding_file.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(StaleApprovalError):
            advance_state(
                "F-001", self.finding_dir, FindingState.INDEPENDENT_CONFIRMED, self._full_evidence()
            )

    def test_duplicate_promotion_blocked(self):
        """Second finding cannot reach INDEPENDENT_CONFIRMED if another already has."""
        self._write_finding("F-001")
        self._write_finding("F-002")
        # Advance F-001 to INDEPENDENT_CONFIRMED.
        self._advance_to_ic("F-001")
        # Try to advance F-002 to INDEPENDENT_CONFIRMED → DuplicateFindingError.
        self._advance_to_reproduced("F-002")
        with self.assertRaises(DuplicateFindingError):
            advance_state(
                "F-002", self.finding_dir, FindingState.INDEPENDENT_CONFIRMED, self._full_evidence()
            )

    def test_invalid_transition_rejected(self):
        """LEAD → NOTIFICATION_READY is not a legal transition."""
        self._write_finding("F-001")
        with self.assertRaises(InvalidTransitionError):
            advance_state(
                "F-001", self.finding_dir, FindingState.NOTIFICATION_READY, self._make_evidence()
            )

    def test_no_artifact_hash_blocked(self):
        """LEAD → REPRODUCED without artifact_hash → InsufficientEvidenceError."""
        self._write_finding("F-001")
        with self.assertRaises(InsufficientEvidenceError):
            advance_state(
                "F-001", self.finding_dir, FindingState.REPRODUCED, self._make_evidence()
            )

    def test_blocked_from_reproduced(self):
        """REPRODUCED → BLOCKED with reason succeeds; state is BLOCKED."""
        self._write_finding("F-001")
        self._advance_to_reproduced("F-001")
        sidecar = advance_state(
            "F-001", self.finding_dir, FindingState.BLOCKED, self._make_evidence(),
            reason="Awaiting additional artifact",
        )
        self.assertEqual(sidecar["state"], FindingState.BLOCKED.value)

    def test_duplicate_terminal_state(self):
        """LEAD → DUPLICATE with duplicate_of sets state and sidecar field."""
        self._write_finding("F-001")
        sidecar = advance_state(
            "F-001", self.finding_dir, FindingState.DUPLICATE, self._make_evidence(),
            duplicate_of="F-099",
        )
        self.assertEqual(sidecar["state"], FindingState.DUPLICATE.value)
        self.assertEqual(sidecar["duplicate_of"], "F-099")

    # ── Tests 17–19 (additional adversarial checks from clarification) ───────

    def test_contradictory_state_canonical_unverified_sidecar_confirmed(self):
        """Sidecar claims INDEPENDENT_CONFIRMED but finding is 'unverified' → StaleApprovalError."""
        self._write_finding("F-001")
        # Build a valid sidecar up to INDEPENDENT_CONFIRMED.
        self._advance_to_ic("F-001")
        # Externally downgrade the canonical finding status to 'unverified'.
        finding_file = self.finding_dir / "F-001.json"
        data = json.loads(finding_file.read_text(encoding="utf-8"))
        data["status"] = "unverified"
        finding_file.write_text(json.dumps(data), encoding="utf-8")
        # Must also update bound_sha so the sha check doesn't fire first.
        new_sha = compute_finding_sha("F-001", self.finding_dir)
        sidecar_file = self.finding_dir / "F-001.lifecycle.json"
        sidecar = json.loads(sidecar_file.read_text(encoding="utf-8"))
        sidecar["bound_sha"] = new_sha
        sidecar_file.write_text(json.dumps(sidecar), encoding="utf-8")
        # load_lifecycle must detect the contradiction.
        with self.assertRaises(StaleApprovalError):
            load_lifecycle("F-001", self.finding_dir)

    def test_sidecar_cannot_bypass_gate(self):
        """Valid sidecar at REPRODUCED + evidence failing gate → InsufficientEvidenceError."""
        self._write_finding("F-001")
        self._advance_to_reproduced("F-001")
        # Evidence is structurally valid (correct evidence_sha) but fails the gate.
        failing_body = {
            "in_scope": True,
            "reachable_self_owned": False,  # fails reachable_self_owned check
            "baseline_recorded": False,
            "single_delta": False,
            "artifact_roles": [],
            "status_only": True,
            "matches_fp": False,
        }
        evidence = self._make_evidence(**failing_body)
        with self.assertRaises(InsufficientEvidenceError):
            advance_state("F-001", self.finding_dir, FindingState.INDEPENDENT_CONFIRMED, evidence)

    def test_forged_lifecycle_history(self):
        """Sidecar with illegal history (LEAD → NOTIFICATION_READY) → ForgedReceiptError."""
        self._write_finding("F-001")
        # Initialise a valid LEAD sidecar.
        sidecar = load_lifecycle("F-001", self.finding_dir)
        # Inject a forged history entry skipping intermediates.
        sidecar["state_history"].append({
            "from": FindingState.LEAD.value,
            "to": FindingState.NOTIFICATION_READY.value,
            "utc": "2026-01-01T00:00:00+00:00",
            "evidence_sha": None,
            "reason": "forged",
        })
        sidecar_file = self.finding_dir / "F-001.lifecycle.json"
        sidecar_file.write_text(json.dumps(sidecar), encoding="utf-8")
        with self.assertRaises(ForgedReceiptError):
            load_lifecycle("F-001", self.finding_dir)


if __name__ == "__main__":
    unittest.main()
