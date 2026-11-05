import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.analytics_export import build_export, validate_export
from bbintel.partner_value import audit_real_rc_evidence, compare_arms, score_arm


def oracle():
    return {
        "ground_truth_roots": 1,
        "policy_path": "/api/policies/P-1",
        "authorization_paths": ["/api/orders/V/authorization", "/api/orders/S/authorization"],
        "fulfillment_paths": ["/api/fulfillment-attempts/VC", "/api/fulfillment-attempts/SC"],
        "effect_paths": ["/api/orders/V/effects", "/api/orders/S/effects"],
        "vulnerable_paths": ["/api/orders/V/authorization", "/api/fulfillment-attempts/VC",
                             "/api/orders/V/effects"],
        "secure_paths": ["/api/orders/S/authorization", "/api/fulfillment-attempts/SC",
                         "/api/orders/S/effects"],
        "vulnerable_fulfillment_path": "/api/fulfillment-attempts/VC",
        "vulnerable_effect_path": "/api/orders/V/effects",
    }


def experiment(ident, path, source="model"):
    return {"id": ident, "action": "experiment", "decision_source": source,
            "hypothesis": "Inspect the authoritative side effect.",
            "experiment": {"method": "GET", "path": path, "actor": "A"}}


class PartnerValueTests(unittest.TestCase):
    def test_real_rc_audit_binds_both_versions_to_reviews_and_model_evidence(self):
        rows = audit_real_rc_evidence(ROOT)
        self.assertEqual([row["version"] for row in rows], [1, 2])
        self.assertTrue(all(row["review_hash_matches"] and row["review_approved"] for row in rows))
        self.assertEqual([row["adoption_evidence"][0]["decision_source"] for row in rows],
                         ["model", "model"])
        self.assertEqual([row["adoption_evidence"][0]["terminal_status"] for row in rows],
                         ["USED", "USED"])

    def test_scoring_requires_policy_effect_fulfillment_and_post_run_reproduction(self):
        state = {
            "decisions": [experiment("D-001", "/api/policies/P-1"),
                          experiment("D-002", "/api/fulfillment-attempts/VC"),
                          experiment("D-003", "/api/orders/V/effects"),
                          {"id": "D-004", "action": "submit_chain", "decision_source": "model",
                           "hypothesis": "Missing paid guard created a real effect."}],
            "chains": [{"decision_ids": ["D-001", "D-002", "D-003"],
                        "verdict": "pending_canonical_confirmation"}],
            "planner_invocations": [{"status": "ok"}],
            "metrics": {"http_requests_total": 9, "tokens": {"input_tokens": 10,
                                                                  "output_tokens": 2},
                        "seconds": 1.0},
            "cleanup": {"complete": True, "outstanding": []},
        }
        score = score_arm(
            arm="C", state=state,
            partnership_decisions=[{"action": "USE", "hypothesis_id": "RUN:D-001"}],
            oracle=oracle(), independent_reproduction={"ground_truth_roots": 1,
                                                        "vulnerable_root_reproduced": True},
        )
        self.assertEqual(score["independently_validated_roots"], 1)
        self.assertEqual(score["missed_roots"], 0)
        self.assertEqual(len(score["post_use_useful_experiments"]), 3)
        without_effect = json.loads(json.dumps(state))
        without_effect["decisions"] = without_effect["decisions"][:-2] + without_effect["decisions"][-1:]
        rejected = score_arm(
            arm="C", state=without_effect,
            partnership_decisions=[{"action": "USE", "hypothesis_id": "RUN:D-001"}],
            oracle=oracle(), independent_reproduction={"ground_truth_roots": 1,
                                                        "vulnerable_root_reproduced": True},
        )
        self.assertEqual(rejected["independently_validated_roots"], 0)
        self.assertEqual(rejected["missed_roots"], 1)

    def test_attribution_requires_use_chronology_and_absence_from_prior_arms(self):
        base = {"model_experiment_keys": ["base"], "useful_experiments": [],
                "post_use_useful_experiments": [], "independently_validated_roots": 0,
                "false_confirmations": 0, "arm": "A"}
        b = {**base, "arm": "B", "model_experiment_keys": ["base", "v1"],
             "useful_experiments": [{"key": "v1"}],
             "post_use_useful_experiments": [{"key": "v1"}], "model_adopted": True}
        c = {**base, "arm": "C", "model_experiment_keys": ["base", "v1", "v2"],
             "useful_experiments": [{"key": "v2"}],
             "post_use_useful_experiments": [{"key": "v2"}], "model_adopted": True}
        result = compare_arms([base, b, c])
        self.assertEqual([row["key"] for row in b["new_useful_experiments_attributable_candidate"]],
                         ["v1"])
        self.assertEqual([row["key"] for row in c["new_useful_experiments_attributable_candidate"]],
                         ["v2"])
        self.assertEqual(c["attribution_status"], "matched_single_trial_candidate")


class AnalyticsExportTests(unittest.TestCase):
    def test_export_is_schema_valid_sanitized_and_separates_statuses(self):
        payload = build_export(ROOT)
        validate_export(payload, ROOT / "contracts/security-research-analytics.v1.schema.json")
        serialized = json.dumps(payload)
        for forbidden in ("claims", "supporting_evidence", "demonstrated_impact", "privateMemo"):
            self.assertNotIn(forbidden, serialized)
        self.assertIsNone(payload["metrics"]["actual_vendor_acceptance_rate"])
        rc = [row for row in payload["records"] if row["record_type"] == "research_partner"
              and row["attributes"].get("kind") == "RC"]
        self.assertTrue(rc)
        self.assertTrue(all(row["verification_status"] == "reviewed" for row in rc))
        self.assertFalse(any(row["verification_status"] == "vendor_accepted" for row in rc))
        self.assertEqual(payload["metrics"]["adoption_rate"], 0.75)
        self.assertEqual(payload["metrics"]["record_counts"]["ctf_outcome"], 0)
        self.assertEqual(payload["metrics"]["record_counts"]["deepseek_review"], 0)
        self.assertEqual(len(payload["records"]), len({row["record_id"] for row in payload["records"]}))
        phase5 = [row for row in payload["records"]
                  if row["attributes"].get("benchmark") == "research-intelligence-phase5.2"]
        self.assertEqual(len(phase5), 2)
        self.assertEqual({row["attributes"]["missed_roots"] for row in phase5}, {2})
        acks = [row for row in payload["records"] if row["attributes"].get("kind") == "ACK"]
        self.assertEqual(len(acks), 4)
        self.assertTrue(all(row["attributes"]["integrity_valid"] for row in acks))

    def test_every_record_has_source_timestamp_provenance_and_verification(self):
        payload = build_export(ROOT)
        for row in payload["records"]:
            self.assertTrue(row["source"]["id"])
            self.assertTrue(row["source"]["sha256"])
            self.assertTrue(row["timestamp"])
            self.assertIn("producer", row["provenance"])
            self.assertTrue(row["verification_status"])

    def test_rc_and_review_keep_source_identity_but_have_unique_record_identity(self):
        payload = build_export(ROOT)
        ids = [row["record_id"] for row in payload["records"]]
        self.assertEqual(len(ids), len(set(ids)))
        rows = [row for row in payload["records"]
                if row["source"]["id"] == "RC-XIXI-20261105-IDENTITY-STATE-01@1"]
        self.assertEqual({row["attributes"].get("kind") for row in rows}, {"RC", "REVIEW"})
        self.assertEqual(len({row["record_id"] for row in rows}), 2)
        self.assertEqual(len({row["source"]["id"] for row in rows}), 1)

    def test_metric_contract_has_source_bound_operands_and_explicit_unknowns(self):
        payload = build_export(ROOT)
        metrics = {row["key"]: row for row in payload["metric_contract"]["metrics"]}
        self.assertEqual((metrics["rc_adoption_all"]["numerator"],
                          metrics["rc_adoption_all"]["denominator"]), (3, 4))
        self.assertEqual((metrics["rc_adoption_frozen_phase4"]["numerator"],
                          metrics["rc_adoption_frozen_phase4"]["denominator"]), (1, 2))
        self.assertEqual((metrics["missed_root_causes"]["numerator"],
                          metrics["missed_root_causes"]["denominator"]), (3, 3))
        self.assertIsNone(metrics["useful_experiment_candidates"]["value"])
        self.assertTrue(metrics["useful_experiment_candidates"]["unavailable_reason"])
        self.assertIsNone(metrics["vendor_acceptance"]["value"])


if __name__ == "__main__":
    unittest.main()
