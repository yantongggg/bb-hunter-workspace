import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.coverage import CoverageLedger, reconcile_research_coverage
from bbintel.surface import SurfaceCatalog


class ClosureCoverageTests(unittest.TestCase):
    def test_open_proof_gap_is_persisted_and_updated_in_place(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = CoverageLedger(
                Path(directory) / "coverage.json",
                verified_evidence_refs={"VAL-001"},
            )
            first = ledger.record(
                surface="WebSocket /orders/{id}",
                risk_area="cross-interface authorization",
                closure="open_proof_gap",
                assertion_source="RESEARCHER_CLAIM",
                evidence={"missing": ["same-resource non-owner control"]},
            )
            second = ledger.record(
                surface="WebSocket /orders/{id}",
                risk_area="cross-interface authorization",
                closure="validated_candidate",
                assertion_source="MACHINE_OBSERVED",
                evidence={"independent_validation_ref": "VAL-001"},
            )

            artifact = CoverageLedger(Path(directory) / "coverage.json").artifact()

        self.assertEqual(first["entry_id"], second["entry_id"])
        self.assertEqual(len(artifact["entries"]), 1)
        self.assertEqual(artifact["entries"][0]["closure"], "validated_candidate")
        self.assertEqual(artifact["entries"][0]["history"][0]["closure"], "open_proof_gap")
        self.assertEqual(artifact["summary"]["validated_candidate"], 1)

    def test_ruled_out_requires_a_control_on_the_precise_attacker_path(self):
        boundary = {
            "actor": "B", "resource": "order:101", "operation": "subscribe",
            "version": "v1", "permissions": "reader", "interface": "WebSocket",
            "attacker_path": "OrderSubscription.authorize",
        }
        rest_control = {
            "claim_type": "OBSERVED", "source_id": "REST-403",
            "location": "OrderController.show", "action": "deny non-owner read",
            "before_sink": True, "covers_attacker_path": True,
            "binding": {**boundary, "operation": "read", "interface": "REST"},
        }
        with tempfile.TemporaryDirectory() as directory:
            ledger = CoverageLedger(
                Path(directory) / "coverage.json",
                verified_evidence_refs={"REST-403"},
            )
            with self.assertRaisesRegex(ValueError, "precise attacker path"):
                ledger.record(
                    surface="WebSocket /orders/{id}", risk_area="authorization",
                    closure="ruled_out", assertion_source="RESEARCHER_CLAIM",
                    evidence={"expected_binding": boundary, "control": rest_control},
                )

            exact_control = {**rest_control, "binding": boundary,
                             "location": "OrderSubscription.authorize"}
            row = ledger.record(
                surface="WebSocket /orders/{id}", risk_area="authorization",
                closure="ruled_out", assertion_source="RESEARCHER_CLAIM",
                evidence={"expected_binding": boundary, "control": exact_control},
            )

        self.assertEqual(row["closure"], "ruled_out")
        self.assertEqual(row["evidence"]["control"]["source_id"], "REST-403")

    def test_ruled_out_rejects_a_control_without_bound_attacker_path(self):
        boundary = {
            "actor": "B", "resource": "order:101", "operation": "subscribe",
            "version": "v1", "permissions": "reader", "interface": "WebSocket",
            "attacker_path": "OrderSubscription.authorize",
        }
        control = {
            "claim_type": "OBSERVED", "source_id": "WS-DENY",
            "location": "OrderSubscription.authorize", "action": "deny non-owner",
            "before_sink": True, "covers_attacker_path": True,
            "binding": {key: value for key, value in boundary.items()
                        if key != "attacker_path"},
        }
        with tempfile.TemporaryDirectory() as directory:
            ledger = CoverageLedger(Path(directory) / "coverage.json")
            with self.assertRaisesRegex(ValueError, "precise attacker path"):
                ledger.record(
                    surface="WebSocket /orders/{id}", risk_area="authorization",
                    closure="ruled_out", assertion_source="RESEARCHER_CLAIM",
                    evidence={"expected_binding": boundary, "control": control},
                )

    def test_ruled_out_control_source_must_exist_in_verified_evidence_index(self):
        boundary = {
            "actor": "B", "resource": "order:101", "operation": "subscribe",
            "interface": "WebSocket", "version": "v1", "permissions": "reader",
            "attacker_path": "OrderSubscription.authorize",
        }
        evidence = {"expected_binding": boundary, "control": {
            "claim_type": "OBSERVED", "source_id": "WS-DENY",
            "location": "OrderSubscription.authorize", "action": "deny non-owner",
            "before_sink": True, "covers_attacker_path": True, "binding": boundary,
        }}
        with tempfile.TemporaryDirectory() as directory:
            gap = CoverageLedger(Path(directory) / "unverified.json").record(
                surface="WebSocket /orders/{id}", risk_area="authorization",
                closure="ruled_out", assertion_source="RESEARCHER_CLAIM",
                evidence=evidence,
            )
            closed = CoverageLedger(
                Path(directory) / "verified.json",
                verified_evidence_refs={"WS-DENY"},
            ).record(
                surface="WebSocket /orders/{id}", risk_area="authorization",
                closure="ruled_out", assertion_source="RESEARCHER_CLAIM",
                evidence=evidence,
            )

        self.assertEqual(gap["closure"], "open_proof_gap")
        self.assertEqual(closed["closure"], "ruled_out")

    def test_only_runtime_observation_can_claim_a_validated_or_clean_result(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = CoverageLedger(
                Path(directory) / "coverage.json",
                verified_evidence_refs={"D-001", "D-002"},
            )
            for closure, evidence in (
                ("validated_candidate", {"independent_validation_ref": "VAL-1"}),
                ("no_issue_observed", {"experiment_refs": ["D-1"]}),
            ):
                with self.subTest(closure=closure):
                    with self.assertRaisesRegex(ValueError, "MACHINE_OBSERVED"):
                        ledger.record(
                            surface=f"GET /{closure}", risk_area="authorization",
                            closure=closure, assertion_source="RESEARCHER_CLAIM",
                            evidence=evidence,
                        )
            ledger.record(
                surface="GET /orders/{id}", risk_area="authorization",
                closure="no_issue_observed", assertion_source="MACHINE_OBSERVED",
                evidence={"experiment_refs": ["D-001", "D-002"]},
            )
            ledger.record(
                surface="Worker order resolver", risk_area="authorization",
                closure="open_proof_gap", assertion_source="RESEARCHER_CLAIM",
                evidence={"missing": ["runtime worker fixture"]},
            )
            artifact = ledger.artifact()

        self.assertFalse(artifact["complete"])
        self.assertEqual(artifact["provenance"]["MACHINE_OBSERVED"], 1)
        self.assertEqual(artifact["provenance"]["RESEARCHER_CLAIM"], 1)
        self.assertEqual(artifact["gaps"][0]["closure"], "open_proof_gap")

    def test_unsupported_not_applicable_claim_remains_an_open_proof_gap(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = CoverageLedger(Path(directory) / "coverage.json")
            row = ledger.record(
                surface="WebSocket /private", risk_area="authorization",
                closure="not_applicable", assertion_source="RESEARCHER_CLAIM",
                evidence={},
            )
            artifact = ledger.artifact(run_status="completed")

        self.assertEqual(row["closure"], "open_proof_gap")
        self.assertIn("verified not-applicable evidence", row["evidence"]["missing"])
        self.assertFalse(artifact["complete"])
        self.assertEqual(artifact["summary"], {"open_proof_gap": 1})

    def test_not_applicable_requires_a_reference_in_the_verified_evidence_index(self):
        evidence = {
            "claim_type": "DOCUMENTED",
            "applicability_refs": ["SCOPE-001"],
        }
        with tempfile.TemporaryDirectory() as directory:
            unverified = CoverageLedger(Path(directory) / "unverified.json")
            gap = unverified.record(
                surface="Worker resolver", risk_area="browser-only boundary",
                closure="not_applicable", assertion_source="RESEARCHER_CLAIM",
                evidence=evidence,
            )
            verified = CoverageLedger(
                Path(directory) / "verified.json",
                verified_evidence_refs={"SCOPE-001"},
            )
            closed = verified.record(
                surface="Worker resolver", risk_area="browser-only boundary",
                closure="not_applicable", assertion_source="RESEARCHER_CLAIM",
                evidence=evidence,
            )

        self.assertEqual(gap["closure"], "open_proof_gap")
        self.assertEqual(closed["closure"], "not_applicable")

    def test_declared_validation_reference_does_not_close_coverage_until_verified(self):
        evidence = {"independent_validation_ref": "VAL-001"}
        with tempfile.TemporaryDirectory() as directory:
            gap = CoverageLedger(Path(directory) / "unverified.json").record(
                surface="GET /private", risk_area="authorization",
                closure="validated_candidate", assertion_source="MACHINE_OBSERVED",
                evidence=evidence,
            )
            closed = CoverageLedger(
                Path(directory) / "verified.json",
                verified_evidence_refs={"VAL-001"},
            ).record(
                surface="GET /private", risk_area="authorization",
                closure="validated_candidate", assertion_source="MACHINE_OBSERVED",
                evidence=evidence,
            )

        self.assertEqual(gap["closure"], "open_proof_gap")
        self.assertEqual(closed["closure"], "validated_candidate")

    def test_research_runtime_exposes_unvisited_source_surface_as_a_gap(self):
        catalog = SurfaceCatalog()
        order = catalog.add(
            "/api/orders/{id}", methods=["GET"], source="routes.py:20",
            source_type="source", confidence="documented")
        admin = catalog.add(
            "/api/admin/{id}", methods=["GET"], source="routes.py:40",
            source_type="source", confidence="documented")
        state = {
            "phase": "paused",
            "decisions": [{
                "id": "D-001", "action": "experiment",
                "hypothesis": "Cross-actor order read",
                "experiment": {"endpoint": order["id"]},
            }],
            "candidates": [{
                "id": "C-001", "decision_id": "D-001",
                "source_endpoint": order["id"], "verdict": "validated_candidate",
            }],
            "validations": [{
                "candidate_id": "C-001", "independently_validated": True,
                "verdict": "validated_candidate",
            }],
        }
        with tempfile.TemporaryDirectory() as directory:
            artifact = reconcile_research_coverage(
                Path(directory) / "coverage.json", state, catalog)

        by_surface = {row["surface"]: row for row in artifact["entries"]}
        self.assertEqual(by_surface["GET /api/orders/{id}"]["closure"],
                         "validated_candidate")
        self.assertEqual(by_surface["GET /api/admin/{id}"]["closure"],
                         "open_proof_gap")
        self.assertIn("runtime experiment", by_surface["GET /api/admin/{id}"]["evidence"]["missing"])
        self.assertFalse(artifact["complete"])
        self.assertEqual(artifact["run_status"], "paused")

    def test_resume_does_not_turn_identical_coverage_into_fake_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "coverage.json"
            ledger = CoverageLedger(path)
            kwargs = {
                "surface": "GET /api/orders/{id}",
                "risk_area": "authorization",
                "closure": "open_proof_gap",
                "assertion_source": "MACHINE_OBSERVED",
                "evidence": {"missing": ["independent reproduction"]},
            }
            ledger.record(**kwargs)
            CoverageLedger(path).record(**kwargs)
            artifact = CoverageLedger(path).artifact()

        self.assertEqual(artifact["entries"][0]["history"], [])

    def test_get_validation_cannot_close_patch_coverage(self):
        catalog = SurfaceCatalog()
        endpoint = catalog.add(
            "/api/orders/{id}", methods=["GET", "PATCH"], source="routes.py:20",
            source_type="source", confidence="documented")
        state = {
            "phase": "completed",
            "decisions": [{
                "id": "D-001", "action": "experiment",
                "experiment": {"endpoint": endpoint["id"], "method": "GET"},
            }],
            "candidates": [{"id": "C-001", "decision_id": "D-001"}],
            "validations": [{"candidate_id": "C-001", "independently_validated": True}],
        }
        with tempfile.TemporaryDirectory() as directory:
            artifact = reconcile_research_coverage(
                Path(directory) / "coverage.json", state, catalog)

        by_surface = {row["surface"]: row for row in artifact["entries"]}
        self.assertEqual(by_surface["GET /api/orders/{id}"]["closure"],
                         "validated_candidate")
        self.assertEqual(by_surface["PATCH /api/orders/{id}"]["closure"],
                         "open_proof_gap")


if __name__ == "__main__":
    unittest.main()
