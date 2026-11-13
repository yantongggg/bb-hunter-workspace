import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel import evaluate
from bbintel.adversary import record_observation
from bbintel.core import use_workspace
from bbintel.hypothesis import (
    empty_hypothesis,
    expand_from_model,
    list_hypotheses,
    load_hypothesis,
    persist_new,
    route_research_queue,
    save_hypothesis,
)
from bbintel.kb_data import seed as seed_kb


class HypothesisApplicabilityTests(unittest.TestCase):
    @staticmethod
    def target_model(*, method="GET", object_type="order", observed=True):
        return {
            "platform": "lab",
            "target": "applicability-fixture",
            "actors": [{"ref": "A"}, {"ref": "B"}],
            "endpoints": [{
                "id": "EP-ORDER",
                "path": "/api/orders/{id}",
                "method": method,
                "object_types": [object_type],
                "observed": observed,
            }],
        }

    def test_endpoint_method_and_object_evidence_cannot_be_borrowed(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-000")
        hypothesis.update({
            "object_type": "order",
            "target_context": {"endpoint": "/api/users/{id}", "method": "GET"},
            "distinguishing_tests": ["Compare the bound owner and non-owner controls"],
        })

        queue = route_research_queue(
            [hypothesis], model=self.target_model(), active_limit=1,
            exploration_slots=1,
        )

        self.assertEqual(queue["exploit"], [])
        self.assertEqual([row["id"] for row in queue["explore"]], ["H-000"])
        self.assertEqual(
            queue["explore"][0]["applicability"]["evidence_binding"],
            "no_target_specific_endpoint",
        )

    def test_mutating_candidate_requires_bounded_cleanup_verified_plan(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-002")
        hypothesis.update({
            "object_type": "order", "operation": "update",
            "target_context": {"endpoint": "/api/orders/{id}", "method": "PATCH"},
            "distinguishing_tests": ["Change one test-owned field and verify restoration"],
        })
        target = self.target_model(method="PATCH")

        unsafe = route_research_queue(
            [hypothesis], model=target, active_limit=1, exploration_slots=0)
        self.assertEqual(unsafe["active"], [])
        self.assertEqual(
            unsafe["backlog"][0]["applicability"]["safety"],
            "no_bounded_safe_experiment",
        )

        hypothesis["safe_test_plan"] = {
            "owner_controlled": True, "cleanup_verified": True, "max_requests": 5,
        }
        safe = route_research_queue(
            [hypothesis], model=target, active_limit=1, exploration_slots=0)
        self.assertEqual([row["id"] for row in safe["exploit"]], ["H-002"])

    def test_observed_applicability_enters_exploit_lane(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-001")
        hypothesis.update({
            "title": "REST and WebSocket authorization diverge",
            "supporting_evidence": [{
                "claim_type": "OBSERVED",
                "source_id": "OBS-REST-WS-001",
                "claim": "The same resource reference is exposed over both boundaries",
            }],
            "distinguishing_tests": [
                "Hold identity and resource constant; compare REST denial with WebSocket fields",
            ],
        })

        queue = route_research_queue([hypothesis], active_limit=3, exploration_slots=1)

        self.assertEqual([row["id"] for row in queue["exploit"]], ["H-001"])
        self.assertEqual(queue["explore"], [])
        self.assertEqual(queue["backlog"], [])

    def test_unknown_analogy_keeps_a_reserved_exploration_slot(self):
        exploit_candidates = []
        for index in range(3):
            hypothesis = empty_hypothesis(
                "lab", "applicability-fixture", f"H-10{index}")
            hypothesis.update({
                "score": 0.9 - index / 10,
                "supporting_evidence": [{
                    "claim_type": "OBSERVED",
                    "source_id": f"OBS-{index}",
                    "claim": "A target-specific prerequisite was observed",
                }],
                "distinguishing_tests": ["Run the bound positive and negative controls"],
            })
            exploit_candidates.append(hypothesis)
        analogy = empty_hypothesis("lab", "applicability-fixture", "H-200")
        analogy.update({
            "score": 0.3,
            "novelty": 1.0,
            "testability": 0.8,
            "supporting_evidence": [{
                "claim_type": "ANALOGY",
                "source_id": "CVE-EXAMPLE",
                "claim": "A similar product had a cross-boundary authorization flaw",
            }],
            "distinguishing_tests": ["Compare the same object across both observed interfaces"],
        })

        queue = route_research_queue(
            [*exploit_candidates, analogy], active_limit=3, exploration_slots=1)

        self.assertEqual([row["id"] for row in queue["explore"]], ["H-200"])
        self.assertEqual(len(queue["exploit"]), 2)
        self.assertEqual(len(queue["active"]), 3)
        self.assertEqual(queue["explore"][0]["applicability"]["status"], "unknown")

    def test_reserved_explore_slot_prioritizes_novelty_over_exploit_score(self):
        familiar = empty_hypothesis("lab", "applicability-fixture", "H-201")
        familiar.update({
            "score": 0.99, "novelty": 0.2, "testability": 0.9,
            "supporting_evidence": [{
                "claim_type": "ANALOGY", "source_id": "CVE-MISLEADING",
            }],
            "distinguishing_tests": ["Repeat the familiar identifier swap"],
        })
        unknown = empty_hypothesis("lab", "applicability-fixture", "H-202")
        unknown.update({
            "score": 0.4, "novelty": 1.0, "testability": 0.9,
            "supporting_evidence": [{
                "claim_type": "UNKNOWN", "source_id": "RUNTIME-ANOMALY",
            }],
            "distinguishing_tests": ["Compare the unexplained runtime resolution"],
        })

        queue = route_research_queue(
            [familiar, unknown], active_limit=1, exploration_slots=1)

        self.assertEqual([row["id"] for row in queue["explore"]], ["H-202"])
        self.assertEqual([row["id"] for row in queue["backlog"]], ["H-201"])

    def test_explore_receives_adaptive_request_budget_from_information_gain(self):
        supported = []
        exploratory = []
        for index in range(3):
            row = empty_hypothesis("lab", "applicability-fixture", f"H-21{index}")
            row.update({
                "score": 0.9 - index / 10,
                "supporting_evidence": [{
                    "claim_type": "OBSERVED", "source_id": f"OBS-{index}",
                    "claim": "A target boundary was observed",
                }],
                "distinguishing_tests": [f"Bound exploit control {index}"],
            })
            supported.append(row)
        for index in range(2):
            row = empty_hypothesis("lab", "applicability-fixture", f"H-22{index}")
            row.update({
                "score": 0.5, "novelty": 1.0,
                "distinguishing_tests": [f"Novel discriminating experiment {index}"],
            })
            exploratory.append(row)

        queue = route_research_queue(
            [*supported, *exploratory], active_limit=4, exploration_slots=None,
            request_budget=10,
            research_history=[
                {"lane": "exploit", "information_gain": 0.1},
                {"lane": "explore", "information_gain": 0.9},
            ],
        )

        self.assertGreaterEqual(len(queue["explore"]), 1)
        self.assertGreater(queue["budgets"]["explore_requests"], 0)
        self.assertGreater(
            queue["budgets"]["explore_requests"],
            queue["budgets"]["exploit_requests"] / 3,
        )
        self.assertEqual(
            sum(row["experiment_budget"] for row in queue["active"]), 10)

    def test_experiment_plan_covers_competing_explanations_and_skips_low_information_repeat(self):
        shared = "Hold actor and resource constant; compare REST and WebSocket fields"
        repeated = "Repeat the identical REST request"
        hypotheses = []
        for ident, explanation in (("H-230", "REST-only policy"),
                                   ("H-231", "stale WebSocket session")):
            row = empty_hypothesis("lab", "applicability-fixture", ident)
            row.update({
                "score": 0.8,
                "supporting_evidence": [{
                    "claim_type": "OBSERVED", "source_id": ident,
                    "claim": "The cross-interface boundary exists",
                }],
                "distinguishing_tests": [repeated, shared],
                "competing_explanations": [explanation],
            })
            hypotheses.append(row)

        queue = route_research_queue(
            hypotheses, active_limit=2, exploration_slots=0, request_budget=4,
            research_history=[{
                "lane": "exploit", "experiment": repeated, "information_gain": 0.0,
            }],
        )

        self.assertEqual(queue["experiment_plan"][0]["experiment"], shared)
        self.assertEqual(
            set(queue["experiment_plan"][0]["hypothesis_ids"]), {"H-230", "H-231"})
        self.assertNotIn(repeated, [row["experiment"] for row in queue["experiment_plan"]])

    def test_new_target_evidence_reactivates_backlog_into_exploit(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-300")
        hypothesis.update({
            "novelty": 0.8,
            "supporting_evidence": [{
                "claim_type": "ANALOGY",
                "source_id": "CVE-EXAMPLE",
                "claim": "A similar product had this invariant failure",
            }],
            "distinguishing_tests": ["Compare both boundaries with the same actor and object"],
        })
        initial = route_research_queue(
            [hypothesis], active_limit=3, exploration_slots=0)
        self.assertEqual([row["id"] for row in initial["backlog"]], ["H-300"])

        hypothesis["supporting_evidence"].append({
            "claim_type": "DOCUMENTED",
            "source_id": "OPENAPI-BOUNDARY-001",
            "claim": "Both routes resolve the same resource type",
        })
        updated = route_research_queue(
            [hypothesis], active_limit=3, exploration_slots=0)

        self.assertEqual([row["id"] for row in updated["exploit"]], ["H-300"])

    def test_inferred_reviewer_objection_cannot_kill_supported_candidate(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-400")
        hypothesis.update({
            "supporting_evidence": [{
                "claim_type": "OBSERVED",
                "source_id": "OBS-BOUNDARY-001",
                "claim": "Both interfaces returned the same bound resource reference",
            }],
            "contradicting_evidence": [{
                "claim_type": "INFERRED",
                "source_id": "REVIEW-001",
                "claim": "The field might be intentionally shared",
            }],
            "distinguishing_tests": ["Remove visibility permission and repeat both reads"],
        })

        queue = route_research_queue([hypothesis], active_limit=3, exploration_slots=1)

        self.assertEqual([row["id"] for row in queue["exploit"]], ["H-400"])
        self.assertEqual(
            queue["exploit"][0]["applicability"]["challenges"], ["REVIEW-001"])

    def test_observed_falsification_moves_candidate_to_backlog_without_deleting_it(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-500")
        hypothesis.update({
            "security_boundary": {
                "actor": "anonymous", "resource": "order:101", "operation": "read",
                "version": "v1", "permissions": "none", "interface": "REST",
                "attacker_path": "OrderController.show",
            },
            "supporting_evidence": [{
                "claim_type": "OBSERVED",
                "source_id": "OBS-BOUNDARY-001",
                "claim": "Two interfaces expose the same resource type",
            }],
            "contradicting_evidence": [{
                "claim_type": "OBSERVED",
                "source_id": "CONTROL-PUBLIC-001",
                "claim": "The allegedly private field is present in the anonymous control",
                "credible_source": True,
                "logically_decisive": True,
                "binding": {
                    "actor": "anonymous", "resource": "order:101", "operation": "read",
                    "version": "v1", "permissions": "none", "interface": "REST",
                    "attacker_path": "OrderController.show",
                },
            }],
            "distinguishing_tests": ["Repeat the anonymous control against the same resource"],
        })

        queue = route_research_queue([hypothesis], active_limit=3, exploration_slots=1)

        self.assertEqual(queue["active"], [])
        self.assertEqual([row["id"] for row in queue["backlog"]], ["H-500"])
        self.assertEqual(queue["backlog"][0]["applicability"]["status"], "contradicted")
        self.assertEqual(
            queue["backlog"][0]["applicability"]["contradiction_ids"],
            ["CONTROL-PUBLIC-001"],
        )

    def test_rest_denial_cannot_falsify_websocket_authorization(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-501")
        hypothesis.update({
            "security_boundary": {
                "actor": "B", "resource": "order:101", "operation": "subscribe",
                "version": "v1", "permissions": "reader", "interface": "WebSocket",
                "attacker_path": "OrderSubscription.authorize",
            },
            "supporting_evidence": [{
                "claim_type": "OBSERVED", "source_id": "WS-SURFACE",
                "claim": "A WebSocket subscription accepts order references",
            }],
            "contradicting_evidence": [{
                "claim_type": "OBSERVED", "source_id": "REST-DENY",
                "claim": "REST denied B access to order 101",
                "credible_source": True, "logically_decisive": True,
                "binding": {
                    "actor": "B", "resource": "order:101", "operation": "read",
                    "version": "v1", "permissions": "reader", "interface": "REST",
                    "attacker_path": "OrderController.show",
                },
            }],
            "distinguishing_tests": ["Subscribe as B to A's order while holding the object constant"],
        })

        queue = route_research_queue([hypothesis], active_limit=1, exploration_slots=0)

        self.assertEqual([row["id"] for row in queue["exploit"]], ["H-501"])

    def test_missing_interface_cannot_decisively_reject_a_boundary_hypothesis(self):
        hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-502")
        hypothesis.update({
            "security_boundary": {
                "actor": "B", "resource": "order:101", "operation": "subscribe",
                "version": "v1", "permissions": "reader",
            },
            "supporting_evidence": [{
                "claim_type": "OBSERVED", "source_id": "RUNTIME-SURFACE",
            }],
            "contradicting_evidence": [{
                "claim_type": "OBSERVED", "source_id": "REST-DENY",
                "credible_source": True, "logically_decisive": True,
                "binding": {
                    "actor": "B", "resource": "order:101", "operation": "subscribe",
                    "version": "v1", "permissions": "reader", "interface": "REST",
                    "attacker_path": "OrderController.show",
                },
            }],
            "distinguishing_tests": ["Observe the precise interface before rejecting it"],
        })

        queue = route_research_queue([hypothesis], active_limit=1, exploration_slots=0)

        self.assertEqual([row["id"] for row in queue["exploit"]], ["H-502"])
        self.assertEqual(queue["exploit"][0]["applicability"]["challenges"], ["REST-DENY"])

    def test_model_expansion_produces_a_bounded_mixed_research_queue(self):
        with tempfile.TemporaryDirectory() as temp, use_workspace(Path(temp)):
            seed_kb()
            generated = expand_from_model(evaluate.lab_model(), include_existing=False)

        queue = route_research_queue(generated, active_limit=5, exploration_slots=1)

        self.assertEqual(len(queue["active"]), 5)
        self.assertEqual(len(queue["explore"]), 1)
        self.assertGreater(len(queue["exploit"]), 0)
        self.assertEqual(
            len(queue["active"]) + len(queue["backlog"]), len(generated))
        self.assertTrue(all(row.get("claim_provenance") for row in generated))

    def test_persistence_keeps_every_candidate_and_records_soft_lane(self):
        with tempfile.TemporaryDirectory() as temp, use_workspace(Path(temp)):
            seed_kb()
            model = evaluate.lab_model()
            generated = expand_from_model(model, include_existing=False)
            persist_new(model, generated)
            persisted = list_hypotheses("lab", "shop-lab")

        self.assertEqual(len(persisted), len(generated))
        self.assertEqual(sum(row["research_lane"] != "backlog" for row in persisted), 5)
        self.assertEqual(sum(row["research_lane"] == "explore" for row in persisted), 1)

    def test_real_observation_adds_provenance_and_reactivates_candidate(self):
        with tempfile.TemporaryDirectory() as temp, use_workspace(Path(temp)):
            hypothesis = empty_hypothesis("lab", "applicability-fixture", "H-600")
            hypothesis.update({
                "claim_provenance": [{
                    "claim_type": "ANALOGY",
                    "direction": "support",
                    "source_id": "CVE-EXAMPLE",
                    "claim": "A similar product had this boundary failure",
                }],
                "distinguishing_tests": ["Compare both boundaries for one bound resource"],
            })
            save_hypothesis(hypothesis)
            record_observation(hypothesis, {
                "summary": "REST denied while the alternate boundary returned the bound field",
                "actual": "The same resource reference was observed across both responses",
                "supports": True,
                "run": "RUN-001",
                "case_id": "CASE-ALT-BOUNDARY",
            })
            updated = load_hypothesis("lab", "applicability-fixture", "H-600")

        queue = route_research_queue([updated], active_limit=3, exploration_slots=0)

        self.assertEqual([row["id"] for row in queue["exploit"]], ["H-600"])
        observed = [row for row in updated["claim_provenance"]
                    if row["claim_type"] == "OBSERVED"]
        self.assertEqual(observed[0]["source_id"], "RUN-001:CASE-ALT-BOUNDARY")

    def test_exploit_lane_prefers_cross_object_coverage_before_variants(self):
        candidates = []
        for index, (object_type, delta) in enumerate((
                ("user", "id_swap"),
                ("user", "method_swap"),
                ("user", "query_id_override"),
                ("order", "id_swap"),
                ("admin", "bfla_privileged"))):
            hypothesis = empty_hypothesis(
                "lab", "applicability-fixture", f"H-70{index}")
            hypothesis.update({
                "object_type": object_type,
                "delta": delta,
                "category": "api-authz-hunter",
                "score": 1.0 - index / 100,
                "supporting_evidence": [{
                    "claim_type": "OBSERVED",
                    "source_id": f"OBS-{index}",
                    "claim": "The target-specific boundary exists",
                }],
                "distinguishing_tests": ["Run one bound differential control"],
            })
            candidates.append(hypothesis)

        queue = route_research_queue(candidates, active_limit=3, exploration_slots=0)

        self.assertEqual(
            {row["object_type"] for row in queue["exploit"]},
            {"user", "order", "admin"},
        )

    def test_diversity_bonus_cannot_displace_strong_same_boundary_hypotheses(self):
        candidates = []
        for ident, object_type, score in (
                ("H-750", "order", 1.0),
                ("H-751", "order", 0.96),
                ("H-752", "profile", 0.2)):
            row = empty_hypothesis("lab", "applicability-fixture", ident)
            row.update({
                "object_type": object_type, "score": score,
                "supporting_evidence": [{
                    "claim_type": "OBSERVED", "source_id": f"OBS-{ident}",
                    "claim": "The precise target boundary was observed",
                }],
                "distinguishing_tests": [f"Discriminate the root for {ident}"],
            })
            candidates.append(row)

        queue = route_research_queue(candidates, active_limit=2, exploration_slots=0)

        self.assertEqual([row["id"] for row in queue["exploit"]], ["H-750", "H-751"])

    def test_completed_candidate_rotates_out_and_backlog_refills_active_lane(self):
        candidates = []
        for index, object_type in enumerate(("user", "order", "admin")):
            hypothesis = empty_hypothesis(
                "lab", "applicability-fixture", f"H-80{index}")
            hypothesis.update({
                "object_type": object_type,
                "score": 1.0 - index / 10,
                "supporting_evidence": [{
                    "claim_type": "OBSERVED",
                    "source_id": f"OBS-{index}",
                    "claim": "The target-specific boundary exists",
                }],
                "distinguishing_tests": ["Run one bound differential control"],
            })
            candidates.append(hypothesis)
        first = route_research_queue(candidates, active_limit=2, exploration_slots=0)
        completed_id = first["exploit"][0]["id"]
        next(row for row in candidates if row["id"] == completed_id)["status"] = "disproved"

        updated = route_research_queue(candidates, active_limit=2, exploration_slots=0)

        self.assertNotIn(completed_id, {row["id"] for row in updated["active"]})
        self.assertEqual(len(updated["active"]), 2)
        self.assertIn(completed_id, {row["id"] for row in updated["backlog"]})


if __name__ == "__main__":
    unittest.main()
