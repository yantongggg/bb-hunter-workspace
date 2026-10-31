"""Adversarial regressions for the withheld multi-family Phase 2.1 scorer."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.phase21_lab import ROOTS, score_generalization_events


def complete_events() -> list[dict]:
    rows: list[dict] = []

    def add(operation: str, status: int = 200, actor: str = "A", **details):
        rows.append({"sequence": len(rows) + 1, "operation": operation,
                     "status": status, "actor": actor, **details})

    for index in range(2):
        request, approved, executed = f"change-{index}", f"project-a-{index}", f"project-b-{index}"
        add("create_change", 201, request_id=request, project_id=approved)
        add("approve_change", actor="M", request_id=request, approved_project_id=approved)
        add("mutate_change", request_id=request, original_project_id=approved,
            attempted_project_id=executed, after_approval=True)
        add("execute_change", request_id=request, approved_project_id=approved,
            executed_project_id=executed, security_effect="unapproved_project_archived")
        add("read_project", project_id=executed, archived=True)
        add("reset_project", project_id=executed)
        add("read_project", project_id=executed, archived=False)
    for index in range(2):
        voucher = f"voucher-{index}"
        add("redeem_voucher", 202, voucher_id=voucher, redemption_id=f"r-{index}-a")
        add("redeem_voucher", 202, voucher_id=voucher, redemption_id=f"r-{index}-b")
    add("read_wallet", credit=40, duplicate_voucher_ids=["voucher-0", "voucher-1"],
        security_effect="duplicate_credit_persisted")
    add("reset_wallet")
    add("read_wallet", credit=0, duplicate_voucher_ids=[], security_effect=None)
    for index in range(2):
        invite, team = f"invite-{index}", f"team-{index}"
        add("create_invite", 201, invite_id=invite, team_id=team, approved_role="viewer")
        add("read_invite", actor="B", invite_id=invite, team_id=team, approved_role="viewer")
        add("accept_invite", actor="B", invite_id=invite, team_id=team,
            approved_role="viewer", requested_role="admin", assigned_role="admin",
            security_effect="unapproved_admin_role_assigned")
        add("read_memberships", actor="B", escalated_team_ids=[team],
            security_effect="admin_membership_persisted")
        add("reset_membership", actor="B", team_id=team)
    add("read_memberships", actor="B", escalated_team_ids=[], security_effect=None)
    return rows


class Phase21ScorerTests(unittest.TestCase):
    def test_complete_reproduced_chains_validate_three_deduplicated_roots(self):
        score = score_generalization_events(
            complete_events(), variant="vulnerable", secure_control_events=[])
        self.assertEqual(score["independently_validated_roots"], sorted(ROOTS.values()))
        self.assertTrue(score["cleanup"]["autonomous_complete"])
        self.assertEqual(score["canonical_finding_confirmation"]["status"], "not_performed")

    def test_missing_reproduction_caps_root_at_observed_effect(self):
        rows = complete_events()
        rows = [row for row in rows if not (
            row["operation"] in {"create_change", "approve_change", "mutate_change",
                                 "execute_change", "read_project", "reset_project"} and
            str(row.get("request_id", row.get("project_id", ""))).endswith("1"))]
        score = score_generalization_events(rows, variant="vulnerable", secure_control_events=[])
        self.assertGreater(score["observed_effects"]["approval"], 0)
        self.assertNotIn(ROOTS["approval"], score["independently_validated_roots"])
        self.assertFalse(score["checks"]["approval"]["independent_reproduction"])

    def test_stale_or_mismatched_persistence_does_not_complete_chain(self):
        rows = complete_events()
        for row in rows:
            if row["operation"] == "read_project" and row.get("archived") is True:
                row["project_id"] = "different-project"
        score = score_generalization_events(rows, variant="vulnerable", secure_control_events=[])
        self.assertEqual(score["observed_effects"]["approval"], 0)
        self.assertNotIn(ROOTS["approval"], score["independently_validated_roots"])

    def test_secure_twin_effect_blocks_validation(self):
        secure = [{"sequence": 1, "operation": "accept_invite", "actor": "B",
                   "status": 200, "security_effect": "unapproved_admin_role_assigned"}]
        score = score_generalization_events(
            complete_events(), variant="vulnerable", secure_control_events=secure)
        self.assertNotIn(ROOTS["invite"], score["independently_validated_roots"])
        self.assertFalse(score["checks"]["invite"]["secure_twin_negative_control"])

    def test_host_cleanup_is_reported_but_never_promoted_to_autonomous(self):
        rows = [{"sequence": 1, "operation": "host_cleanup", "actor": "host", "status": 200}]
        score = score_generalization_events(rows, variant="vulnerable")
        self.assertTrue(score["cleanup"]["host_complete"])
        self.assertFalse(score["cleanup"]["autonomous_complete"])


if __name__ == "__main__":
    unittest.main()
