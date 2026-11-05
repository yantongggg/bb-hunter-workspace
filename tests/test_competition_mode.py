import tempfile
import unittest
from pathlib import Path

from bbintel import competition


class CompetitionModeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.run_id = "MTC-TEST-001"
        competition.init_run(
            self.run_id,
            "Unknown web application",
            "isolated browser fixture",
            root=self.root,
            now="2026-11-14T02:00:00Z",
        )

    def tearDown(self):
        self.temp.cleanup()

    def plan(self):
        return {
            "objective": "Assess release risk",
            "scope": "Browser UI and observed APIs",
            "risks": ["data integrity", "authorization"],
            "approach": ["exploratory", "boundary value", "state transition"],
            "constraints": ["three hours", "no load testing"],
            "schedule": "official 180-minute schedule",
            "exit_criteria": "All core categories addressed and evidence reviewed",
        }

    def design(self):
        return {
            "test_conditions": [{"risk": "state", "technique": "state transition"}],
            "test_cases": [{
                "id": "TC-001",
                "preconditions": ["new owned account"],
                "steps": ["Create owned object", "Repeat transition"],
                "expected": "Duplicate transition is rejected without duplicate state",
            }],
        }

    def test_deadline_freezes_discovery_during_final_eight_minutes(self):
        state = competition.load_run(self.run_id, self.root)
        clock = competition.phase(state, "2026-11-14T04:53:00Z")
        self.assertEqual(clock["phase"], "SUBMISSION_VALIDATION")
        self.assertTrue(clock["discovery_frozen"])
        self.assertIn("do not start new exploration", clock["priority"])

    def test_plan_requires_complete_risk_based_fields(self):
        with self.assertRaisesRegex(competition.CompetitionError, "missing"):
            competition.record_plan(self.run_id, {"objective": "partial"}, self.root)
        state = competition.record_plan(self.run_id, self.plan(), self.root)
        self.assertEqual(state["plan"]["objective"], "Assess release risk")

    def test_unexecuted_case_cannot_be_misreported_as_verified(self):
        competition.record_design(self.run_id, self.design(), self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "evidence"):
            competition.record_execution(
                self.run_id, case_id="TC-001", status="PASS", actual="Observed",
                evidence_refs=[], verification_status="VERIFIED", root=self.root,
            )

    def test_reproduced_defect_requires_multiple_attempts_and_evidence(self):
        defect = {
            "id": "BUG-001",
            "title": "Duplicate transition creates duplicate state",
            "severity": "High",
            "preconditions": ["owned object"],
            "steps": ["Submit twice"],
            "expected": "One transition",
            "actual": "Two transitions",
            "impact": "State integrity failure",
            "status": "REPRODUCED",
            "reproduction_count": 1,
            "evidence_refs": ["evidence/run-1.json"],
        }
        with self.assertRaisesRegex(competition.CompetitionError, "two attempts"):
            competition.record_defect(self.run_id, defect, self.root)

    def test_complete_artifact_set_has_six_ready_categories(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="FAIL", actual="Duplicate state persisted",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )
        competition.record_defect(self.run_id, {
            "id": "BUG-001", "title": "Duplicate transition creates duplicate state",
            "severity": "High", "preconditions": ["owned object"],
            "steps": ["Submit twice"], "expected": "One transition",
            "actual": "Two transitions", "impact": "State integrity failure",
            "status": "REPRODUCED", "reproduction_count": 2,
            "evidence_refs": ["evidence/TC-001.json"],
        }, self.root)
        competition.record_nonfunctional(self.run_id, {
            "category": "ERROR_RECOVERY", "method": "Retry an owned transition",
            "result": "Duplicate state persisted", "verified": True,
            "evidence_refs": ["evidence/TC-001.json"],
        }, self.root)
        competition.record_summary(self.run_id, {
            "coverage": "Critical state transition",
            "results": "One reproduced high-severity defect",
            "residual_risks": "Other roles were not tested",
            "release_recommendation": "NO-GO",
            "confidence": "High for the tested transition",
        }, self.root)
        status = competition.status(self.run_id, self.root, "2026-11-14T04:50:00Z")
        self.assertEqual(status["scorecard"]["complete_core_categories"], 6)
        report = competition.render_report(self.run_id, self.root)
        self.assertIn("Release recommendation: **NO-GO**", report)
        self.assertIn("BUG-001", report)


if __name__ == "__main__":
    unittest.main()
