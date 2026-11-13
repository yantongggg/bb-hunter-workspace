"""State-transition reasoning contracts without fixture-specific route names."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.agent_runner import CodexChainResearchPlanner
from bbintel.attack_state import AttackStateGraph, state_transition_frontier
from bbintel.observations import ObservationGraph
from bbintel.research_memory import ResearchMemory
from bbintel.surface import SurfaceCatalog
from bbintel.workflow import discovered_workflows, route_relationship


def _fixture():
    catalog = SurfaceCatalog()
    collection = catalog.add(
        "/api/capabilities", methods=["GET", "POST"], source="fixture.js",
        source_type="javascript", confidence="observed",
    )
    detail = catalog.add(
        "/api/capabilities/{capabilityId}", methods=["GET", "DELETE"],
        source="fixture.js", source_type="javascript", confidence="observed",
    )
    graph = ObservationGraph(expose_semantic_states=True)
    first = graph.observe(
        actor="A", endpoint_id=collection["id"], method="GET", path="/api/capabilities",
        status=200, response_text='{"items":[{"capabilityId":"cap-a","state":"active"}]}',
        request_key="seed-a", legitimate_workflow=True,
    )
    second = graph.observe(
        actor="B", endpoint_id=collection["id"], method="GET", path="/api/capabilities",
        status=200, response_text='{"items":[{"capabilityId":"cap-b","state":"active"}]}',
        request_key="seed-b", legitimate_workflow=True,
    )
    handle_a = next(handle for handle in first["resource_handles"]
                    if graph.resource(handle)["field"] == "capabilityId")
    handle_b = next(handle for handle in second["resource_handles"]
                    if graph.resource(handle)["field"] == "capabilityId")
    graph.mark_created(handle_a, actor="A", action_id="W-001", request_key="create-a",
                       basis_kind="observed_write_response")
    graph.mark_created(handle_b, actor="B", action_id="W-002", request_key="create-b",
                       basis_kind="observed_write_response")
    return catalog, graph, detail["id"], handle_a, handle_b


def _experiment(decision_id, endpoint, method, actor, resource_ref, digest, state="active"):
    return {
        "id": decision_id, "action": "experiment", "phase": "research",
        "hypothesis": "A legitimate lifecycle transition may leave authority effective",
        "experiment": {"endpoint": endpoint, "method": method, "actor": actor,
                       "resource_refs": [resource_ref], "bindings": []},
        "observation": {"status": 200, "response_sha256": digest,
                        "resource_handles": [resource_ref],
                        "semantic_states": [{"field": "state", "value": state}]},
    }


class StatefulFrontierTests(unittest.TestCase):
    def test_unseen_transition_verb_keeps_structural_resource_relationship(self):
        self.assertGreater(
            route_relationship(
                "/api/capabilities/{capabilityId}/sunder",
                "/api/capabilities/{capabilityId}",
            ),
            0,
        )

    def test_generic_workflow_exposes_before_transition_after_control_gaps(self):
        catalog, graph, detail, handle_a, _ = _fixture()
        decisions = [
            _experiment("D-001", detail, "GET", "A", handle_a, "same"),
            _experiment("D-002", detail, "DELETE", "A", handle_a, "transition"),
            _experiment("D-003", detail, "GET", "A", handle_a, "same"),
        ]

        frontier = state_transition_frontier(
            state={"decisions": decisions, "chains": []}, catalog=catalog,
            observation_graph=graph, workflows=discovered_workflows(catalog),
            steps_remaining=0,
        )

        plan = next(row for row in frontier if row["resource_ref"] == handle_a)
        self.assertEqual(plan["stages"]["baseline"]["decision_ids"], ["D-001"])
        self.assertEqual(plan["stages"]["transition"]["decision_ids"], ["D-002"])
        self.assertEqual(plan["stages"]["after"]["decision_ids"], ["D-003"])
        self.assertEqual(plan["observed_delta"], "unchanged_after_transition")
        self.assertEqual(plan["status"], "preserved_open")
        self.assertIn("independent_control", plan["proof_gaps"])
        self.assertEqual(plan["epistemic_status"], "inferred")

    def test_attack_graph_links_cross_operation_transition_on_same_resource(self):
        catalog, graph, detail, handle_a, _ = _fixture()
        decisions = [
            _experiment("D-001", detail, "GET", "A", handle_a, "before"),
            _experiment("D-002", detail, "DELETE", "A", handle_a, "mutation"),
            _experiment("D-003", detail, "GET", "A", handle_a, "after"),
        ]

        attack = AttackStateGraph.from_research(
            platform="lab", target="stateful", state={"decisions": decisions},
            catalog=catalog, observation_graph=graph,
            actors=[{"actor": "A", "kind": "bearer"}, {"actor": "B", "kind": "bearer"}],
        )

        edges = [row for row in attack.edges.values()
                 if row["kind"] == "state_transition" and row["target"] == "state:D-003"]
        self.assertTrue(any(row["source"] == "state:D-002" for row in edges))
        state = attack.nodes["state:D-003"]["attributes"]
        self.assertEqual(state["resource_refs"], [handle_a])
        self.assertEqual(state["semantic_states"][0]["value"], "active")

    def test_unrelated_counterpart_read_does_not_close_independent_control(self):
        catalog, graph, detail, handle_a, handle_b = _fixture()
        decisions = [
            _experiment("D-001", detail, "GET", "A", handle_a, "same"),
            _experiment("D-002", detail, "DELETE", "A", handle_a, "transition"),
            _experiment("D-003", detail, "GET", "A", handle_a, "same"),
            _experiment("D-004", detail, "GET", "B", handle_b, "control-baseline"),
        ]

        plan = next(row for row in state_transition_frontier(
            state={"decisions": decisions, "chains": []}, catalog=catalog,
            observation_graph=graph, workflows=discovered_workflows(catalog),
            steps_remaining=1,
        ) if row["resource_ref"] == handle_a)

        self.assertEqual(plan["stages"]["control"]["status"], "open")
        self.assertIn("independent_control", plan["proof_gaps"])

    def test_pre_transition_reader_keeps_identity_bound_after_gap(self):
        catalog, graph, detail, handle_a, _ = _fixture()
        decisions = [
            _experiment("D-001", detail, "GET", "A", handle_a, "owner-before"),
            _experiment("D-002", detail, "GET", "B", handle_a, "reader-before"),
            _experiment("D-003", detail, "DELETE", "A", handle_a, "transition"),
        ]

        plan = next(row for row in state_transition_frontier(
            state={"decisions": decisions, "chains": []}, catalog=catalog,
            observation_graph=graph, workflows=discovered_workflows(catalog),
            steps_remaining=2,
        ) if row["resource_ref"] == handle_a)

        reader = next(row for row in plan["affected_identities"] if row["actor"] == "B")
        self.assertEqual(reader["before_decision_ids"], ["D-002"])
        self.assertEqual(reader["after_decision_ids"], [])
        self.assertEqual(reader["observed_effect"], "unknown")
        self.assertIn("post_transition_access:B", plan["proof_gaps"])

    def test_open_stateful_work_is_durable_when_budget_expires(self):
        with tempfile.TemporaryDirectory() as temp:
            memory = ResearchMemory(Path(temp) / "memory.json", platform="lab", target="stateful")
            plan = {"id": "transition-1", "status": "preserved_open",
                    "epistemic_status": "inferred", "proof_gaps": ["after_observation"]}
            memory.checkpoint(decisions=[], leads=[], chain_opportunities=[],
                              state_transition_frontier=[plan])

            view = memory.prompt_view()

        self.assertEqual(view["counts"]["open_state_transition_plans"], 1)
        self.assertEqual(view["state_transition_frontier"][0]["id"], "transition-1")


class StatefulPlannerRoutingTests(unittest.TestCase):
    def test_state_transition_frontier_is_not_consumed_by_routine_preprocessing(self):
        planner = CodexChainResearchPlanner.__new__(CodexChainResearchPlanner)
        planner.routing_events = []
        planner.last_decision_source = "model"
        context = {
            "phase": "research", "research_leads": [], "chain_opportunities": [],
            "state_transition_frontier": [{"id": "transition-1", "status": "open"}],
            "steps_remaining": 3,
        }
        routine = {"action": "experiment", "experiment": {
            "endpoint": "ep-routine", "method": "GET", "actor": "A", "bindings": []}}
        with patch("bbintel.deterministic_research.DeterministicChainResearchPlanner.decide",
                   return_value=routine):
            self.assertIsNone(planner._routine_decision(context))


if __name__ == "__main__":
    unittest.main()
