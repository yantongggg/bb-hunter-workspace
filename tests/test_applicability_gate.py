"""Applicability gate regressions: no target traffic, filesystem writes, or model calls."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bbintel.applicability import evaluate, shortlist


def model(observed=True, actors=2, platform="lab", method="GET"):
    return {
        "platform": platform,
        "actors": [{"ref": str(x)} for x in range(actors)],
        "endpoints": [{
            "id": "EP-001", "path": "/api/orders/{id}", "method": method,
            "object_types": ["order"], "id_locations": ["path"],
            "observed": observed,
        }],
        "workflows": [],
        "cross_feature": [],
    }


def hypothesis(ident="H-001", **overrides):
    row = {
        "id": ident, "title": "Order BOLA", "technique_id": "TECH-BOLA",
        "status": "untested", "in_scope": True, "object_type": "order",
        "operation": "detail", "delta": "id_swap",
        "target_context": {"endpoint": "/api/orders/{id}"},
        "expected_behavior": "A cannot read B private order",
        "distinguishing_tests": ["A baseline, B delta, A own control"],
        "negative_controls": ["A reads own order"],
        "impact_class": "read", "score": 0.6,
    }
    row.update(overrides)
    return row


def technique():
    return {"id": "TECH-BOLA", "sources": ["SRC-OWASP-API"],
            "preconditions": ["two independent identities"],
            "root_cause": "missing object access control"}


class ApplicabilityTests(unittest.TestCase):
    def test_observed_endpoint_eligible_but_never_confirmed(self):
        row = evaluate(hypothesis(), model(), technique())
        self.assertEqual(row["queue"], "eligible")
        self.assertEqual(row["target_evidence_refs"], ["model-observed-endpoint:EP-001"])
        self.assertEqual(row["source_provenance"], ["SRC-OWASP-API"])
        self.assertIs(row["finding_confirmed"], False)
        self.assertEqual(row["reviewer_status"], "not_reviewed")

    def test_unobserved_route_is_backlog_even_if_cve_technique_matches(self):
        row = evaluate(hypothesis(), model(observed=False), technique())
        self.assertEqual(row["queue"], "backlog")
        self.assertIn("no_recorded_target_observation", row["reasons"])

    def test_inferred_technology_not_a_proven_authorization_boundary(self):
        row = evaluate(hypothesis(), model(actors=1), technique())
        self.assertIn("missing_distinct_test_identities", row["reasons"])

    def test_missing_object_id_surface(self):
        m = model()
        m["endpoints"][0]["path"] = "/api/orders"
        m["endpoints"][0]["id_locations"] = ["none"]
        h = hypothesis(target_context={"endpoint": "/api/orders"})
        self.assertIn("no_object_identifier_surface", evaluate(h, m)["reasons"])

    def test_wrong_endpoint_cannot_borrow_other_endpoint_observation(self):
        h = hypothesis(target_context={"endpoint": "/api/users/{id}"})
        row = evaluate(h, model())
        self.assertIn("no_target_specific_endpoint", row["reasons"])
        self.assertIn("no_recorded_target_observation", row["reasons"])

    def test_method_and_object_type_must_match_evidence(self):
        m = model()
        h = hypothesis(target_context={
            "endpoint": "/api/orders/{id}", "method": "PATCH"})
        self.assertIn("no_target_specific_endpoint", evaluate(h, m)["reasons"])
        m["endpoints"][0]["object_types"] = ["user"]
        h = hypothesis(target_context={
            "endpoint": "/api/orders/{id}", "method": "GET"})
        self.assertIn("no_target_specific_endpoint", evaluate(h, m)["reasons"])

    def test_terminal_or_contradicted_hypothesis_stays_backlog(self):
        for status in ("disproved", "out-of-scope", "confirmed", "duplicate-suspect"):
            with self.subTest(status=status):
                row = evaluate(hypothesis(status=status), model())
                self.assertIn("terminal_hypothesis_status", row["reasons"])
        row = evaluate(hypothesis(contradicting_evidence=["read is public"]), model())
        self.assertIn("contradicting_evidence_requires_review", row["reasons"])

    def test_requires_actual_falsification_and_negative_controls(self):
        h = hypothesis(distinguishing_tests=[], negative_controls=[])
        row = evaluate(h, model())
        self.assertIn("no_falsification_and_negative_control", row["reasons"])

    def test_mutating_case_requires_bounded_owner_control_and_cleanup(self):
        m = model(method="PATCH")
        h = hypothesis(operation="update")
        self.assertIn("no_bounded_safe_experiment", evaluate(h, m)["reasons"])
        h["safe_test_plan"] = {"owner_controlled": True,
                               "cleanup_verified": True, "max_requests": 5}
        self.assertEqual(evaluate(h, m)["queue"], "eligible")
        h["safe_test_plan"]["max_requests"] = 1000
        self.assertEqual(evaluate(h, m)["queue"], "backlog")

    def test_live_requires_recorded_scope_and_does_not_authorize_transport(self):
        m = model(platform="bugcrowd")
        h = hypothesis()
        self.assertIn("scope_not_verified_for_queue", evaluate(h, m)["reasons"])
        scope = {"source_kind": "official-brief-file",
                 "retrieval_status": "recorded",
                 "in_scope": [{"kind": "host", "value": "example.test"}]}
        self.assertEqual(evaluate(h, m, scope=scope)["queue"], "eligible")

    def test_dedup_and_hard_limits(self):
        m = model()
        m["endpoints"] = [
            {**m["endpoints"][0], "id": "EP-" + str(i),
             "path": "/api/orders/" + str(i) + "/{id}"}
            for i in range(9)
        ]
        rows = [
            hypothesis("H-" + str(i), target_context={
                "endpoint": "/api/orders/" + str(i) + "/{id}"})
            for i in range(9)
        ]
        rows.insert(1, hypothesis("H-duplicate", target_context={
            "endpoint": "/api/orders/0/{id}"}))
        result = shortlist(m, rows, [technique()])
        self.assertEqual(len(result["active"]), 5)
        self.assertEqual(len(result["deep_investigation"]), 2)
        self.assertEqual(result["summary"]["candidates"], 10)
        self.assertEqual(result["summary"]["requests_sent"], 0)
        self.assertEqual(result["summary"]["model_calls"], 0)
        self.assertEqual(result["summary"]["claims_confirmed"], 0)
        self.assertTrue(any("covered_by_active_hypothesis" in r["reasons"]
                            for r in result["backlog"]))

    def test_read_only_and_new_evidence_reactivates_backlog(self):
        m, h = model(observed=False), hypothesis()
        before = (copy.deepcopy(m), copy.deepcopy(h))
        self.assertEqual(evaluate(h, m)["queue"], "backlog")
        self.assertEqual((m, h), before)
        m["endpoints"][0]["observed"] = True
        self.assertEqual(evaluate(h, m)["queue"], "eligible")

    def test_no_source_cve_is_allowed_to_confirm_a_finding(self):
        t = {"id": "TECH-BOLA", "sources": ["CVE-EXAMPLE"],
             "verification_status": "experimentally-validated"}
        row = evaluate(hypothesis(), model(), t)
        self.assertFalse(row["finding_confirmed"])
        self.assertEqual(row["reviewer_status"], "not_reviewed")

    def test_limits_reject_unbounded_queues(self):
        with self.assertRaises(ValueError):
            shortlist(model(), [], active_limit=100)
        with self.assertRaises(ValueError):
            shortlist(model(), [], deep_limit=3)


if __name__ == "__main__":
    unittest.main()
