"""Regression checks for competition-critical WBT copilot guardrails."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents/skills/wbt-tester/SKILL.md"
RAPID = ROOT / "wbt-training/final/RAPID_REFERENCE.md"
CHECKLIST = ROOT / "wbt-training/final/COMPETITION_DAY_CHECKLIST.md"
RESULTS = ROOT / "wbt-training/metrics/training-results.jsonl"


class WbtSkillContractTests(unittest.TestCase):
    def test_fragile_leads_have_mandatory_closure_gates(self) -> None:
        text = SKILL.read_text()
        self.assertIn("Repeat the native double-click once", text)
        self.assertIn("50ms two-click control", text)
        self.assertIn("does **not** close the lead", text)
        self.assertIn("9999-12-31", text)
        self.assertIn("including filters and search controls", text)

    def test_fp_and_severity_calibration_are_explicit(self) -> None:
        text = " ".join(SKILL.read_text().split())
        self.assertIn("name the confidentiality oracle", text)
        self.assertIn("Omission from a list of roles that *can view* is not itself an explicit deny", text)
        self.assertIn("`must not see`, `restricted`, `confidential`", text)
        self.assertIn("Self-approval changes only local/demo status", text)
        self.assertIn("Stale/wrong display-only aggregate", text)
        self.assertIn("Page-level 375px overflow", text)

    def test_r18_nfr_gates_are_independent_and_measured(self) -> None:
        text = " ".join(SKILL.read_text().split())
        self.assertIn("Keyboard reachability", text)
        self.assertIn("Visible focus", text)
        self.assertIn("two independent results", text)
        self.assertIn("performance.now()", text)
        self.assertIn('"Feels fast" is not a result', text)
        self.assertIn("Future-filter acceptance is a clarification", text)

    def test_procedures_are_frozen_before_execution(self) -> None:
        text = " ".join(SKILL.read_text().split())
        self.assertIn("freeze the procedure", text)
        self.assertIn("UTC timestamp plus file hash", text)
        self.assertIn("Do not retroactively call", text)
        self.assertIn("`EX-<n>`", text)

    def test_final_submission_audits_cannot_be_omitted(self) -> None:
        skill = SKILL.read_text()
        rapid = RAPID.read_text()
        checklist = CHECKLIST.read_text()
        self.assertIn("TP-ID/procedure parity", skill)
        self.assertIn("Every TP-ID in the execution ledger", rapid)
        self.assertIn("AI-use disclosure is present", checklist)

    def test_live_money_and_state_lessons_are_operationalized(self) -> None:
        text = " ".join(SKILL.read_text().split())
        self.assertIn("refund budget = captured amount - all prior refunds", text)
        self.assertIn("Parent/child race plus forbidden follow-up", text)
        self.assertIn("The defect is the forbidden durable state", text)
        self.assertIn("For `at most N`, test N-1, N and N+1", text)
        self.assertIn("submitted-not-adjudicated", text)

    def test_training_results_are_valid_jsonl_and_include_codex_rounds(self) -> None:
        rows = [json.loads(line) for line in RESULTS.read_text().splitlines() if line.strip()]
        r17 = next(row for row in rows if row.get("round") == "17-codex")
        self.assertEqual(r17["weighted_recall_pct"], 86)
        self.assertEqual(r17["false_positives"], 1)
        self.assertFalse(r17["success_condition_met"])
        r18 = next(row for row in rows if row.get("round") == "18-codex")
        self.assertEqual(r18["weighted_recall_pct"], 79)
        self.assertEqual(r18["severity_exact"], 8)
        self.assertEqual(r18["false_positives"], 1)


if __name__ == "__main__":
    unittest.main()
