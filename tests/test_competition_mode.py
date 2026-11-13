import hashlib
import json
import subprocess
import sys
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

    def complete_artifact_set(self):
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
            "status": "CANDIDATE", "reproduction_count": 0,
            "evidence_refs": ["evidence/TC-001.json"], "case_ids": ["TC-001"],
        }, self.root)
        competition.record_evidence_review(self.run_id, {
            "claim_type": "DEFECT", "claim_id": "BUG-001", "reviewer": "reviewer-a",
            "evidence_refs": ["evidence/TC-001.json"], "native_resolution_reviewed": True,
            "alignment": "ALIGNED", "disposition": "SUPPORTS_CLAIM",
            "notes": "Primary evidence shows the duplicate persisted state.",
        }, self.root)
        competition.reclassify_defect(self.run_id, {
            "defect_id": "BUG-001", "new_status": "REPRODUCED",
            "reason": "Two controlled attempts reproduced the state failure.",
            "reviewer": "reviewer-a", "reproduction_count": 2,
            "evidence_refs": ["evidence/TC-001.json"],
        }, self.root)
        competition.record_nonfunctional(self.run_id, {
            "category": "ERROR_RECOVERY", "method": "Retry an owned transition",
            "result": "Duplicate state persisted", "verified": True,
            "evidence_refs": ["evidence/TC-001.json"],
        }, self.root)
        return competition.record_summary(self.run_id, {
            "coverage": "Critical state transition",
            "results": "One reproduced high-severity defect",
            "residual_risks": "Other roles were not tested",
            "release_recommendation": "NO-GO",
            "confidence": "High for the tested transition",
        }, self.root)

    def write_manifest(self):
        evidence = self.root / self.run_id / "evidence" / "TC-001.json"
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text('{"outcome":"duplicate persisted"}\n', encoding="utf-8")
        body = evidence.read_bytes()
        manifest = self.root / self.run_id / "manifest.json"
        manifest.write_text(json.dumps({
            "schema": "test-manifest.v1",
            "run_id": self.run_id,
            "files": [{
                "path": "evidence/TC-001.json",
                "size": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }],
        }) + "\n", encoding="utf-8")
        return manifest, evidence

    def test_deadline_freezes_discovery_during_final_eight_minutes(self):
        state = competition.load_run(self.run_id, self.root)
        clock = competition.phase(state, "2026-11-14T04:53:00Z")
        self.assertEqual(clock["phase"], "SUBMISSION_VALIDATION")
        self.assertTrue(clock["discovery_frozen"])
        self.assertIn("do not start new exploration", clock["priority"])

    def test_uninstrumented_resource_usage_is_explicitly_unavailable(self):
        state = competition.load_run(self.run_id, self.root)
        self.assertEqual(state["resource_usage"]["measurement_status"], "UNAVAILABLE")
        self.assertIsNone(state["resource_usage"]["model_calls"])
        self.assertIsNone(state["resource_usage"]["tool_calls"])
        self.assertIsNone(state["resource_usage"]["estimated_cost_usd"])

    def test_plan_requires_complete_risk_based_fields(self):
        with self.assertRaisesRegex(competition.CompetitionError, "missing"):
            competition.record_plan(self.run_id, {"objective": "partial"}, self.root)
        state = competition.record_plan(self.run_id, self.plan(), self.root)
        self.assertEqual(state["plan"]["objective"], "Assess release risk")

    def test_first_execution_freezes_plan_and_design_hashes_before_execution(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)

        state = competition.record_execution(
            self.run_id, case_id="TC-001", status="PASS", actual="Expected state observed",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )

        freeze = state["planning_freeze"]
        self.assertRegex(freeze["plan_sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(freeze["design_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(state["events"][-2]["type"], "PLANNING_BASELINE_FROZEN")
        self.assertEqual(state["events"][-1]["type"], "TEST_EXECUTED")

        status = competition.status(self.run_id, self.root)
        self.assertEqual(status["planning_baseline"]["status"], "FROZEN")
        self.assertEqual(status["planning_baseline"]["plan_sha256"], freeze["plan_sha256"])
        report = competition.render_report(self.run_id, self.root)
        self.assertIn("Planning baseline: **FROZEN**", report)

    def test_frozen_planning_baseline_rejects_plan_or_design_replacement(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="PASS", actual="Expected state observed",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )

        with self.assertRaisesRegex(competition.CompetitionError, "planning baseline is frozen"):
            competition.record_plan(self.run_id, self.plan(), self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "planning baseline is frozen"):
            competition.record_design(self.run_id, self.design(), self.root)

    def test_subsequent_execution_rejects_tampered_frozen_plan(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="PASS", actual="Expected state observed",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )
        run_path = self.root / self.run_id / "run.json"
        state = json.loads(run_path.read_text(encoding="utf-8"))
        state["plan"]["objective"] = "Tampered after freeze"
        run_path.write_text(json.dumps(state) + "\n", encoding="utf-8")

        with self.assertRaisesRegex(competition.CompetitionError, "planning baseline hash mismatch"):
            competition.record_execution(
                self.run_id, case_id="TC-001", status="PASS", actual="Second observation",
                evidence_refs=["evidence/TC-001-repeat.json"], verification_status="VERIFIED",
                root=self.root,
            )

    def test_unexecuted_case_cannot_be_misreported_as_verified(self):
        competition.record_design(self.run_id, self.design(), self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "evidence"):
            competition.record_execution(
                self.run_id, case_id="TC-001", status="PASS", actual="Observed",
                evidence_refs=[], verification_status="VERIFIED", root=self.root,
            )

    def test_execution_requires_complete_plan_before_freezing(self):
        competition.record_design(self.run_id, self.design(), self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "plan and design"):
            competition.record_execution(
                self.run_id, case_id="TC-001", status="PASS", actual="Observed",
                evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED",
                root=self.root,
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

    def test_primary_evidence_review_requires_native_resolution(self):
        review = {
            "claim_type": "DEFECT",
            "claim_id": "BUG-001",
            "reviewer": "human-tester",
            "evidence_refs": ["screenshots/BUG-001.png"],
            "native_resolution_reviewed": False,
            "alignment": "ALIGNED",
            "disposition": "SUPPORTS_CLAIM",
            "notes": "The visible state matches the report.",
        }
        with self.assertRaisesRegex(competition.CompetitionError, "native resolution"):
            competition.record_evidence_review(self.run_id, review, self.root)

    def test_primary_evidence_review_cannot_target_unknown_claim(self):
        review = {
            "claim_type": "DEFECT", "claim_id": "BUG-999", "reviewer": "human-tester",
            "evidence_refs": ["screenshots/BUG-999.png"], "native_resolution_reviewed": True,
            "alignment": "ALIGNED", "disposition": "SUPPORTS_CLAIM",
            "notes": "No corresponding defect exists.",
        }
        with self.assertRaisesRegex(competition.CompetitionError, "Unknown defect claim"):
            competition.record_evidence_review(self.run_id, review, self.root)

    def test_reproduced_status_requires_aligned_primary_evidence_review(self):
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
            "reproduction_count": 2,
            "evidence_refs": ["evidence/run-1.json", "evidence/run-2.json"],
        }
        with self.assertRaisesRegex(competition.CompetitionError, "aligned primary-evidence review"):
            competition.record_defect(self.run_id, defect, self.root)

    def test_audited_reclassification_preserves_prior_status_and_count(self):
        competition.record_defect(self.run_id, {
            "id": "BUG-001", "title": "Duplicate transition creates duplicate state",
            "severity": "High", "preconditions": ["owned object"],
            "steps": ["Submit twice"], "expected": "One transition",
            "actual": "Two transitions", "impact": "State integrity failure",
            "status": "CANDIDATE", "reproduction_count": 0,
            "evidence_refs": ["evidence/observation.json"],
        }, self.root)
        competition.record_evidence_review(self.run_id, {
            "claim_type": "DEFECT", "claim_id": "BUG-001", "reviewer": "reviewer-a",
            "evidence_refs": ["screenshots/BUG-001.png"],
            "native_resolution_reviewed": True, "alignment": "ALIGNED",
            "disposition": "SUPPORTS_CLAIM", "notes": "Visible duplicate state matches the claim.",
        }, self.root)
        state = competition.reclassify_defect(self.run_id, {
            "defect_id": "BUG-001", "new_status": "REPRODUCED",
            "reason": "Two controlled attempts reproduced the invariant failure.",
            "reviewer": "reviewer-a", "reproduction_count": 2,
            "evidence_refs": ["evidence/run-1.json", "evidence/run-2.json"],
        }, self.root)
        defect = state["defects"][0]
        self.assertEqual((defect["status"], defect["reproduction_count"]), ("REPRODUCED", 2))
        event = state["events"][-1]
        self.assertEqual((event["from"], event["to"], event["prior_reproduction_count"]),
                         ("CANDIDATE", "REPRODUCED", 0))
        self.assertEqual(event["reviewer"], "reviewer-a")
        self.assertEqual(event["prior_evidence_refs"], ["evidence/observation.json"])

    def test_contradictory_review_rejects_defect_and_reconciles_linked_execution(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="FAIL", actual="No feedback observed",
            evidence_refs=["screenshots/TC-001.png"], verification_status="VERIFIED", root=self.root,
        )
        competition.record_defect(self.run_id, {
            "id": "BUG-001", "title": "Missing validation feedback", "severity": "Low",
            "preconditions": ["invalid input"], "steps": ["Submit invalid input"],
            "expected": "Visible validation", "actual": "No feedback observed",
            "impact": "User confusion", "status": "CANDIDATE", "reproduction_count": 0,
            "evidence_refs": ["screenshots/TC-001.png"], "case_ids": ["TC-001"],
        }, self.root)
        competition.record_evidence_review(self.run_id, {
            "claim_type": "DEFECT", "claim_id": "BUG-001", "reviewer": "reviewer-b",
            "evidence_refs": ["screenshots/TC-001.png"], "native_resolution_reviewed": True,
            "alignment": "CONTRADICTED", "disposition": "REJECT_CLAIM",
            "notes": "The screenshot visibly contains the expected validation message.",
        }, self.root)
        state = competition.reclassify_defect(self.run_id, {
            "defect_id": "BUG-001", "new_status": "REJECTED",
            "reason": "Primary screenshot contradicts the no-feedback claim.",
            "reviewer": "reviewer-b", "evidence_refs": ["screenshots/TC-001.png"],
            "linked_case_id": "TC-001", "linked_execution_status": "PASS",
            "linked_execution_actual": "Expected validation was visible in the primary screenshot.",
        }, self.root)
        self.assertEqual(state["defects"][0]["status"], "REJECTED")
        self.assertEqual(state["executions"][0]["status"], "PASS")
        self.assertEqual(state["events"][-1]["type"], "EXECUTION_RECONCILED")
        self.assertEqual(state["events"][-2]["type"], "DEFECT_RECLASSIFIED")

    def test_complete_artifact_set_has_six_ready_categories(self):
        self.complete_artifact_set()
        status = competition.status(self.run_id, self.root, "2026-11-14T04:50:00Z")
        self.assertEqual(status["scorecard"]["complete_core_categories"], 6)
        report = competition.render_report(self.run_id, self.root)
        self.assertIn("Release recommendation: **NO-GO**", report)
        self.assertIn("BUG-001", report)

    def test_verified_clean_run_can_complete_without_manufacturing_a_defect(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="PASS", actual="Invariant held",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED",
            root=self.root,
        )
        competition.record_nonfunctional(self.run_id, {
            "category": "RELIABILITY", "method": "Repeat the owned transition",
            "result": "Invariant held", "verified": True,
            "evidence_refs": ["evidence/TC-001.json"],
        }, self.root)
        competition.record_summary(self.run_id, {
            "coverage": "Critical owned transition",
            "results": "The verified case passed and no defect was observed",
            "residual_risks": "Other transitions were not tested",
            "release_recommendation": "CONDITIONAL-GO",
            "confidence": "Moderate for the tested transition",
        }, self.root)
        self.write_manifest()

        status = competition.status(self.run_id, self.root, "2026-11-14T04:53:00Z")
        self.assertEqual(
            status["scorecard"]["categories"]["execution_and_bug_reporting"], "PASS"
        )
        self.assertEqual(status["scorecard"]["complete_core_categories"], 6)
        state = competition.finalize_run(
            self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:53:00Z"
        )
        self.assertEqual(state["status"], "COMPLETE")

    def test_verified_failure_without_reproduced_defect_stays_inconclusive(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="FAIL", actual="Invariant failed",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED",
            root=self.root,
        )

        status = competition.status(self.run_id, self.root, "2026-11-14T04:50:00Z")
        self.assertEqual(
            status["scorecard"]["categories"]["execution_and_bug_reporting"],
            "INCONCLUSIVE",
        )

    def test_finalize_requires_freeze_window_and_records_audited_close(self):
        self.complete_artifact_set()
        self.write_manifest()
        with self.assertRaisesRegex(competition.CompetitionError, "submission-validation window"):
            competition.finalize_run(
                self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:50:00Z"
            )
        state = competition.finalize_run(
            self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:53:00Z"
        )
        self.assertEqual(state["status"], "COMPLETE")
        self.assertEqual(state["completed_utc"], "2026-11-14T04:53:00Z")
        self.assertEqual(state["events"][-1]["type"], "RUN_COMPLETED")
        self.assertEqual(state["events"][-1]["manifest_ref"], "manifest.json")

    def test_finalize_rejects_evidence_changed_after_manifest(self):
        self.complete_artifact_set()
        _, evidence = self.write_manifest()
        evidence.write_text('{"outcome":"tampered"}\n', encoding="utf-8")
        with self.assertRaisesRegex(competition.CompetitionError, "Manifest mismatch"):
            competition.finalize_run(
                self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:53:00Z"
            )

    def test_finalize_rejects_planning_content_changed_after_freeze(self):
        self.complete_artifact_set()
        run_path = self.root / self.run_id / "run.json"
        state = json.loads(run_path.read_text(encoding="utf-8"))
        state["test_cases"][0]["expected"] = "Tampered after the first execution"
        run_path.write_text(json.dumps(state) + "\n", encoding="utf-8")
        self.write_manifest()

        with self.assertRaisesRegex(competition.CompetitionError, "planning baseline hash mismatch"):
            competition.finalize_run(
                self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:53:00Z"
            )

    def test_finalize_rejects_evidence_reference_missing_from_manifest(self):
        self.complete_artifact_set()
        competition.record_nonfunctional(self.run_id, {
            "category": "ACCESSIBILITY", "method": "Keyboard traversal",
            "result": "Focus order observed", "verified": True,
            "evidence_refs": ["evidence/accessibility.md"],
        }, self.root)
        self.write_manifest()
        with self.assertRaisesRegex(competition.CompetitionError, "not covered by manifest"):
            competition.finalize_run(
                self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:53:00Z"
            )

    def test_finalize_rejects_manifest_for_another_run(self):
        self.complete_artifact_set()
        manifest, _ = self.write_manifest()
        payload = json.loads(manifest.read_text(encoding="utf-8"))
        payload["run_id"] = "MTC-OTHER-001"
        manifest.write_text(json.dumps(payload) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(competition.CompetitionError, "does not match run"):
            competition.finalize_run(
                self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:53:00Z"
            )

    def test_status_and_report_separate_every_execution_outcome(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        cases = []
        for number in range(1, 5):
            cases.append({
                "id": f"TC-{number:03d}", "preconditions": ["owned fixture"],
                "steps": ["Execute bounded check"], "expected": "Recorded outcome",
            })
        competition.record_design(self.run_id, {
            "test_conditions": [{"risk": "coverage", "technique": "use case"}],
            "test_cases": cases,
        }, self.root)
        for number, outcome in enumerate(("PASS", "FAIL", "BLOCKED", "INCONCLUSIVE"), 1):
            competition.record_execution(
                self.run_id, case_id=f"TC-{number:03d}", status=outcome,
                actual=f"Observed {outcome}", evidence_refs=[f"evidence/TC-{number:03d}.md"],
                verification_status="VERIFIED", root=self.root,
            )
        status = competition.status(self.run_id, self.root)
        self.assertEqual(status["execution_outcomes"], {
            "PASS": 1, "FAIL": 1, "BLOCKED": 1, "INCONCLUSIVE": 1,
        })
        report = competition.render_report(self.run_id, self.root)
        self.assertIn("PASS: 1 | FAIL: 1 | BLOCKED: 1 | INCONCLUSIVE: 1", report)

    def many_cases(self, count):
        return {
            "test_conditions": [{"risk": "coverage", "technique": "use case"}],
            "test_cases": [{
                "id": f"TC-{number:03d}", "preconditions": ["owned fixture"],
                "steps": ["Execute bounded check"], "expected": "Recorded outcome",
            } for number in range(1, count + 1)],
        }

    def test_unexecuted_designed_cases_block_readiness_and_finalize(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.many_cases(20), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="PASS", actual="ok",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )
        competition.record_nonfunctional(self.run_id, {
            "category": "RELIABILITY", "method": "Repeat", "result": "Held", "verified": True,
            "evidence_refs": ["evidence/TC-001.json"],
        }, self.root)
        competition.record_summary(self.run_id, {
            "coverage": "1 case", "results": "1 PASS", "residual_risks": "19 cases unexecuted",
            "release_recommendation": "NO-GO", "confidence": "Low",
        }, self.root)
        card = competition.status(self.run_id, self.root)["scorecard"]
        self.assertEqual(card["categories"]["execution_and_bug_reporting"], "INCONCLUSIVE")
        self.assertEqual(card["coverage"], {"designed_cases": 20, "dispositioned_cases": 1})
        self.assertIn("19 of 20 designed cases", card["blockers"][0])
        self.write_manifest()
        with self.assertRaisesRegex(competition.CompetitionError, "19 of 20 designed cases"):
            competition.finalize_run(self.run_id, "manifest.json", root=self.root, now="2026-11-14T04:53:00Z")

    def test_blocked_and_inconclusive_cases_count_as_dispositioned_but_unverified_pass_does_not(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.many_cases(3), self.root)
        for case_id, status, verification in (("TC-001", "PASS", "VERIFIED"), ("TC-002", "BLOCKED", "UNVERIFIED"),
                                              ("TC-003", "PASS", "UNVERIFIED")):
            competition.record_execution(
                self.run_id, case_id=case_id, status=status, actual=f"Observed {status}",
                evidence_refs=[f"evidence/{case_id}.json"] if verification == "VERIFIED" else [],
                verification_status=verification, root=self.root,
            )
        card = competition.status(self.run_id, self.root)["scorecard"]
        self.assertEqual(card["coverage"]["dispositioned_cases"], 2)
        self.assertIn("TC-003", card["blockers"][0])

    def test_run_where_every_case_is_blocked_is_not_execution_ready(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.many_cases(2), self.root)
        for case_id in ("TC-001", "TC-002"):
            competition.record_execution(
                self.run_id, case_id=case_id, status="BLOCKED", actual="Fixture unavailable",
                evidence_refs=[f"evidence/{case_id}.json"], verification_status="VERIFIED", root=self.root,
            )
        card = competition.status(self.run_id, self.root)["scorecard"]
        self.assertEqual(card["coverage"]["dispositioned_cases"], 2)
        self.assertEqual(card["categories"]["execution_and_bug_reporting"], "INCONCLUSIVE")
        self.assertIn("No verified PASS or FAIL execution", card["blockers"])

    def test_unverified_nonfunctional_note_is_not_ready(self):
        competition.record_nonfunctional(self.run_id, {
            "category": "USABILITY", "method": "glance", "result": "fine",
        }, self.root)
        card = competition.status(self.run_id, self.root)["scorecard"]
        self.assertEqual(card["categories"]["nonfunctional_testing"], "INCONCLUSIVE")

    def test_go_summary_conflicting_with_outcomes_is_not_ready(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.many_cases(2), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="BLOCKED", actual="Account unavailable",
            evidence_refs=[], verification_status="UNVERIFIED", root=self.root,
        )
        competition.record_summary(self.run_id, {
            "coverage": "x", "results": "x", "residual_risks": "x",
            "release_recommendation": "GO", "confidence": "x",
        }, self.root)
        card = competition.status(self.run_id, self.root)["scorecard"]
        self.assertEqual(card["categories"]["summary_report"], "INCONCLUSIVE")
        self.assertTrue(any(b.startswith("Summary recommends GO despite") for b in card["blockers"]))

    def test_unrelated_reproduced_defect_does_not_cover_a_failure(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.many_cases(2), self.root)
        for case_id in ("TC-001", "TC-002"):
            competition.record_execution(
                self.run_id, case_id=case_id, status="FAIL", actual="Invariant failed",
                evidence_refs=[f"evidence/{case_id}.json"], verification_status="VERIFIED", root=self.root,
            )
        competition.record_defect(self.run_id, {
            "id": "BUG-001", "title": "TC-001 failure", "severity": "High", "preconditions": ["p"],
            "steps": ["s"], "expected": "e", "actual": "a", "impact": "i",
            "evidence_refs": ["evidence/TC-001.json"], "case_ids": ["TC-001"],
        }, self.root)
        competition.record_evidence_review(self.run_id, {
            "claim_type": "DEFECT", "claim_id": "BUG-001", "reviewer": "reviewer-a",
            "evidence_refs": ["evidence/TC-001.json"], "native_resolution_reviewed": True,
            "alignment": "ALIGNED", "disposition": "SUPPORTS_CLAIM", "notes": "Matches.",
        }, self.root)
        competition.reclassify_defect(self.run_id, {
            "defect_id": "BUG-001", "new_status": "REPRODUCED", "reason": "Two attempts",
            "reviewer": "reviewer-a", "reproduction_count": 2, "evidence_refs": ["evidence/TC-001.json"],
        }, self.root)
        card = competition.status(self.run_id, self.root)["scorecard"]
        self.assertEqual(card["categories"]["execution_and_bug_reporting"], "INCONCLUSIVE")
        self.assertIn("TC-002", " ".join(card["blockers"]))
        self.assertNotIn("TC-001", " ".join(card["blockers"]))

    def test_fail_cannot_be_reconciled_to_pass_without_rejecting_its_defect(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="FAIL", actual="HTTP 500 on checkout",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )
        competition.record_defect(self.run_id, {
            "id": "BUG-001", "title": "500 on checkout", "severity": "Critical", "preconditions": ["p"],
            "steps": ["s"], "expected": "200", "actual": "500", "impact": "No orders",
            "evidence_refs": ["evidence/TC-001.json"], "case_ids": ["TC-001"],
        }, self.root)
        for new_status in ("DUPLICATE", "CANDIDATE"):
            with self.assertRaisesRegex(competition.CompetitionError, "only be reconciled away from FAIL"):
                competition.reclassify_defect(self.run_id, {
                    "defect_id": "BUG-001", "new_status": new_status, "reason": "probably known",
                    "reviewer": "anyone", "evidence_refs": ["none"], "linked_case_id": "TC-001",
                    "linked_execution_status": "PASS", "linked_execution_actual": "fine now",
                }, self.root)
        state = competition.load_run(self.run_id, self.root)
        self.assertEqual(state["executions"][0]["status"], "FAIL")
        self.assertEqual(state["defects"][0]["status"], "CANDIDATE", "a refused change must not mutate the defect")

    def test_defect_without_case_ids_cannot_reconcile_an_execution(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="FAIL", actual="Invariant failed",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )
        competition.record_defect(self.run_id, {
            "id": "BUG-001", "title": "Unrelated observation", "severity": "Low",
            "preconditions": ["p"], "steps": ["s"], "expected": "e", "actual": "a",
            "impact": "i", "evidence_refs": ["evidence/unrelated.json"],
        }, self.root)
        competition.record_evidence_review(self.run_id, {
            "claim_type": "DEFECT", "claim_id": "BUG-001", "reviewer": "reviewer-a",
            "evidence_refs": ["evidence/unrelated.json"], "native_resolution_reviewed": True,
            "alignment": "CONTRADICTED", "disposition": "REJECT_CLAIM", "notes": "Not a defect.",
        }, self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "not one of the defect's test cases"):
            competition.reclassify_defect(self.run_id, {
                "defect_id": "BUG-001", "new_status": "REJECTED", "reason": "Contradicted",
                "reviewer": "reviewer-a", "evidence_refs": ["evidence/unrelated.json"],
                "linked_case_id": "TC-001", "linked_execution_status": "PASS",
                "linked_execution_actual": "Rewritten without a case binding",
            }, self.root)
        state = competition.load_run(self.run_id, self.root)
        self.assertEqual(state["executions"][0]["status"], "FAIL")

    def test_non_failure_execution_cannot_be_rewritten_to_verified_pass(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        competition.record_execution(
            self.run_id, case_id="TC-001", status="INCONCLUSIVE", actual="Effect was not observable",
            evidence_refs=["evidence/TC-001.json"], verification_status="VERIFIED", root=self.root,
        )
        competition.record_defect(self.run_id, {
            "id": "BUG-001", "title": "Uncertain behavior", "severity": "Low",
            "preconditions": ["p"], "steps": ["s"], "expected": "e", "actual": "unknown",
            "impact": "i", "evidence_refs": ["evidence/TC-001.json"], "case_ids": ["TC-001"],
        }, self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "new verified execution"):
            competition.reclassify_defect(self.run_id, {
                "defect_id": "BUG-001", "new_status": "CANDIDATE", "reason": "Treat as passing",
                "reviewer": "author", "evidence_refs": ["evidence/TC-001.json"],
                "linked_case_id": "TC-001", "linked_execution_status": "PASS",
                "linked_execution_actual": "Rewritten without re-execution",
            }, self.root)
        state = competition.load_run(self.run_id, self.root)
        self.assertEqual(state["executions"][0]["status"], "INCONCLUSIVE")
        self.assertEqual(state["executions"][0]["verification_status"], "VERIFIED")

    def test_reconciliation_is_visible_in_the_rendered_report(self):
        self.test_contradictory_review_rejects_defect_and_reconciles_linked_execution()
        report = competition.render_report(self.run_id, self.root)
        self.assertIn("reconciled from FAIL by reviewer-b", report)

    def test_verified_execution_requires_local_evidence(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "local evidence file"):
            competition.record_execution(
                self.run_id, case_id="TC-001", status="PASS", actual="ok",
                evidence_refs=["https://example.test/screenshot.png"], verification_status="VERIFIED", root=self.root,
            )

    def test_defect_case_ids_must_reference_designed_cases(self):
        competition.record_plan(self.run_id, self.plan(), self.root)
        competition.record_design(self.run_id, self.design(), self.root)
        with self.assertRaisesRegex(competition.CompetitionError, "unknown test cases: TC-999"):
            competition.record_defect(self.run_id, {
                "id": "BUG-001", "title": "t", "severity": "Low", "preconditions": ["p"], "steps": ["s"],
                "expected": "e", "actual": "a", "impact": "i", "case_ids": ["TC-999"],
            }, self.root)

    def test_cli_supports_external_competition_root(self):
        external = self.root / "external-runs"
        cli = Path(__file__).resolve().parents[1] / "tools" / "bbctl.py"
        subprocess.run([
            sys.executable, str(cli), "competition", "init", "--run", "MTC-CLI-001",
            "--application", "fixture", "--environment", "isolated",
            "--root", str(external),
        ], check=True, capture_output=True, text=True)
        result = subprocess.run([
            sys.executable, str(cli), "competition", "status", "--run", "MTC-CLI-001",
            "--root", str(external),
        ], check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout)["run_id"], "MTC-CLI-001")

    def test_cli_records_review_and_audited_reclassification(self):
        external = self.root / "cli-integrity-runs"
        competition.init_run("MTC-CLI-002", "fixture", "isolated", root=external)
        competition.record_defect("MTC-CLI-002", {
            "id": "BUG-002", "title": "Candidate", "severity": "Low",
            "preconditions": ["owned fixture"], "steps": ["Observe"],
            "expected": "Expected state", "actual": "Candidate state",
            "impact": "Unknown until reviewed", "status": "CANDIDATE",
            "evidence_refs": ["screenshots/BUG-002.png"],
        }, external)
        review_file = self.root / "review.json"
        review_file.write_text(json.dumps({
            "claim_type": "DEFECT", "claim_id": "BUG-002", "reviewer": "reviewer-cli",
            "evidence_refs": ["screenshots/BUG-002.png"], "native_resolution_reviewed": True,
            "alignment": "CONTRADICTED", "disposition": "REJECT_CLAIM",
            "notes": "Primary evidence contradicts the candidate.",
        }), encoding="utf-8")
        change_file = self.root / "change.json"
        change_file.write_text(json.dumps({
            "defect_id": "BUG-002", "new_status": "REJECTED",
            "reason": "Primary evidence contradicts the candidate.",
            "reviewer": "reviewer-cli", "evidence_refs": ["screenshots/BUG-002.png"],
        }), encoding="utf-8")
        cli = Path(__file__).resolve().parents[1] / "tools" / "bbctl.py"
        subprocess.run([
            sys.executable, str(cli), "competition", "review-evidence", "--run", "MTC-CLI-002",
            "--from-file", str(review_file), "--root", str(external),
        ], check=True, capture_output=True, text=True)
        result = subprocess.run([
            sys.executable, str(cli), "competition", "reclassify", "--run", "MTC-CLI-002",
            "--from-file", str(change_file), "--root", str(external),
        ], check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(result.stdout)["defects"][0]["status"], "REJECTED")


if __name__ == "__main__":
    unittest.main()
