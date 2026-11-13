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
        text = SKILL.read_text()
        self.assertIn("name the confidentiality oracle", text)
        self.assertIn("Self-approval changes only local/demo status", text)
        self.assertIn("Stale/wrong display-only aggregate", text)
        self.assertIn("Page-level 375px overflow", text)

    def test_final_submission_audits_cannot_be_omitted(self) -> None:
        skill = SKILL.read_text()
        rapid = RAPID.read_text()
        checklist = CHECKLIST.read_text()
        self.assertIn("TP-ID/procedure parity", skill)
        self.assertIn("Every TP-ID in the execution ledger", rapid)
        self.assertIn("AI-use disclosure is present", checklist)

    def test_training_results_are_valid_jsonl_and_include_r17(self) -> None:
        rows = [json.loads(line) for line in RESULTS.read_text().splitlines() if line.strip()]
        r17 = next(row for row in rows if row.get("round") == 17)
        self.assertEqual(r17["weighted_recall_pct"], 86)
        self.assertEqual(r17["false_positives"], 1)
        self.assertFalse(r17["success_condition_met"])


if __name__ == "__main__":
    unittest.main()
