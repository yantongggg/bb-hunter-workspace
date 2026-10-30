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
            ledger = CoverageLedger(Path(directory) / "coverage.json")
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
        }
        rest_control = {
            "claim_type": "OBSERVED", "source_id": "REST-403",
            "location": "OrderController.show", "action": "deny non-owner read",
            "before_sink": True, "covers_attacker_path": True,
            "binding": {**boundary, "operation": "read", "interface": "REST"},
        }
        with tempfile.TemporaryDirectory() as directory:
            ledger = CoverageLedger(Path(directory) / "coverage.json")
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

    def test_only_runtime_observation_can_claim_a_validated_or_clean_result(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = CoverageLedger(Path(directory) / "coverage.json")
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
