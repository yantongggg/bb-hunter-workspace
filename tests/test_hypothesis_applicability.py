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
            "supporting_evidence": [{
                "claim_type": "OBSERVED",
                "source_id": "OBS-BOUNDARY-001",
                "claim": "Two interfaces expose the same resource type",
            }],
            "contradicting_evidence": [{
                "claim_type": "OBSERVED",
                "source_id": "CONTROL-PUBLIC-001",
                "claim": "The allegedly private field is present in the anonymous control",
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
