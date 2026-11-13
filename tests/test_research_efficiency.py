"""Behavioral tests for bounded autonomous-research context and routing."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.agent_runner import CodexChainResearchPlanner, chain_research_decision_schema
from bbintel.research_memory import ResearchMemory, experiment_fingerprint
from bbintel.web_research import _stop_requires_handoff


def isolated_planner() -> CodexChainResearchPlanner:
    """Construct a planner without depending on the developer host's PATH."""
    with patch("bbintel.agent_runner.shutil.which", return_value="/test/bin/codex"):
        return CodexChainResearchPlanner(timeout=5, model="test-model")


def context(*, attempted=(), resources=(), opportunities=(), steps=8):
    return {
        "phase": "research", "research_profile": "isolated_lab",
        "identities": [{"actor": "A", "kind": "bearer"},
                       {"actor": "B", "kind": "bearer"}],
        "endpoints": [
            {"id": "ep-list", "path_template": "/api/widgets", "methods": ["GET"],
             "path_slots": [], "query_slots": [], "body_slots": []},
            {"id": "ep-item", "path_template": "/api/widgets/{widgetId}", "methods": ["GET"],
             "path_slots": ["widgetId"], "query_slots": [], "body_slots": []},
        ],
        "observation_graph": {"resources": list(resources), "relationships": [],
                              "observed_fact_count": len(resources)},
        "recent_decisions": [], "attempted_experiments": list(attempted),
        "research_leads": [], "chain_opportunities": list(opportunities),
        "steps_remaining": steps, "attack_state_frontier": {"counts": {}},
        "submitted_candidates": [], "submitted_chains": [],
        "first_party_workflows": [], "workflow_state": {},
    }


class ResearchEfficiencyTests(unittest.TestCase):
    def test_planner_still_fails_closed_when_codex_cli_is_unavailable(self):
        with patch("bbintel.agent_runner.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Codex CLI is not installed"):
                CodexChainResearchPlanner(timeout=5, model="test-model")

    def test_every_nested_model_prose_field_is_schema_bounded(self):
        schema = chain_research_decision_schema()["properties"]
        self.assertEqual(schema["hypothesis"]["minLength"], 8)
        self.assertEqual(schema["candidate"]["properties"]["claim"]["maxLength"], 600)
        chain = schema["chain"]["properties"]
        for name in ("claim", "root_cause", "uncertainty"):
            self.assertEqual(chain[name]["maxLength"], 600)
        dependency = chain["dependencies"]["items"]["properties"]
        self.assertEqual(dependency["claim"]["maxLength"], 600)

    def test_syntactic_dependency_alone_does_not_block_budget_aware_stop(self):
        dependency = {"candidate_status": "not_submitted", "evidence": "reference flow"}
        self.assertFalse(_stop_requires_handoff([], [dependency]))
        self.assertTrue(_stop_requires_handoff(
            [{"candidate_status": "not_submitted", "evidence": "cross-identity effect"}],
            [dependency],
        ))

    def test_persistent_memory_preserves_evidence_and_bounds_model_view(self):
        with tempfile.TemporaryDirectory() as temp:
            memory = ResearchMemory(Path(temp) / "memory.json", platform="lab", target="blind")
            decisions = []
            for number in range(30):
                decisions.append({
                    "id": f"D-{number:03d}", "action": "experiment", "phase": "research",
                    "hypothesis": "A model inference that must remain labelled as unverified",
                    "alternative_hypotheses": ["A benign alternative"],
                    "negative_evidence": number % 2 == 0,
                    "experiment": {"key": f"request-{number}", "endpoint": "ep-item",
                                   "method": "GET", "actor": "A",
                                   "resource_refs": [f"ref-{number:03d}"]},
                    "observation": {"status": 200, "resource_handles": [f"ref-{number:03d}"],
                                    "semantic_states": [{"field": "state", "value": "ready"}]},
                })
            memory.checkpoint(decisions=decisions, leads=[], chain_opportunities=[])

            persisted = json.loads((Path(temp) / "memory.json").read_text())
            self.assertEqual(persisted["schema"], "bbintel.research_memory.v1")
            self.assertEqual(persisted["evidence"][0]["epistemic_status"], "observed")
            self.assertEqual(persisted["inferences"][0]["epistemic_status"], "inferred")
            view = memory.prompt_view(recent=4)
            self.assertEqual(len(view["recent_evidence"]), 4)
            self.assertEqual(view["counts"]["experiments"], 30)
            self.assertLess(len(json.dumps(view)), 9000)

    def test_experiment_fingerprint_is_order_independent_and_binding_sensitive(self):
        first = {"endpoint": "ep-item", "method": "GET", "actor": "B", "bindings": [
            {"location": "query", "name": "mode", "value_ref": "", "literal": "full", "value_type": "string"},
            {"location": "path", "name": "widgetId", "value_ref": "ref-1", "literal": "", "value_type": "reference"},
        ]}
        second = {**first, "bindings": list(reversed(first["bindings"]))}
        changed = {**first, "bindings": [{**first["bindings"][0], "literal": "brief"}, first["bindings"][1]]}
        self.assertEqual(experiment_fingerprint(first), experiment_fingerprint(second))
        self.assertNotEqual(experiment_fingerprint(first), experiment_fingerprint(changed))

    def test_routine_recon_is_selected_without_a_model_invocation(self):
        planner = isolated_planner()
        with patch.object(planner, "_invoke", side_effect=AssertionError("model should not run")):
            decision = planner.decide(context())
        self.assertEqual(decision["action"], "experiment")
        self.assertEqual(decision["experiment"]["endpoint"], "ep-list")
        self.assertEqual(planner.last_decision_source, "deterministic_preprocessing")
        self.assertEqual(planner.routing_events[-1]["reason"], "routine_catalog_observation")

    def test_source_runtime_lead_changes_routine_order_without_a_model_call(self):
        planner = CodexChainResearchPlanner(timeout=5, model="test-model")
        model_context = context()
        model_context["endpoints"].append({
            "id": "ep-source-admin", "path_template": "/api/z-admin/export",
            "methods": ["GET"], "path_slots": [], "query_slots": [],
            "body_slots": [],
        })
        model_context["source_runtime_leads"] = [{
            "endpoint": "ep-source-admin", "method": "GET", "priority": 0.9,
            "claim_type": "INFERRED", "finding_evidence": False,
        }]

        with patch.object(planner, "_invoke", side_effect=AssertionError("model should not run")):
            decision = planner.decide(model_context)

        self.assertEqual(decision["action"], "experiment")
        self.assertEqual(decision["experiment"]["endpoint"], "ep-source-admin")
        self.assertEqual(planner.last_decision_source, "deterministic_preprocessing")

    def test_patch_source_lead_does_not_prioritize_or_credit_get(self):
        planner = CodexChainResearchPlanner(timeout=5, model="test-model")
        model_context = context()
        model_context["endpoints"].append({
            "id": "ep-source-write", "path_template": "/api/z-write-target",
            "methods": ["GET", "PATCH"], "path_slots": [], "query_slots": [],
            "body_slots": [],
        })
        model_context["source_runtime_leads"] = [{
            "endpoint": "ep-source-write", "method": "PATCH", "priority": 1.0,
            "claim_type": "INFERRED", "finding_evidence": False,
        }]

        with patch.object(planner, "_invoke", side_effect=AssertionError("model should not run")):
            decision = planner.decide(model_context)

        self.assertEqual(decision["experiment"]["endpoint"], "ep-list")
        self.assertEqual(decision["experiment"]["method"], "GET")
        self.assertEqual(planner.routing_events[-1]["reason"], "routine_catalog_observation")

    def test_exhausted_experiment_budget_stops_before_paid_model_call(self):
        planner = CodexChainResearchPlanner(timeout=5, model="test-model")

        with patch.object(planner, "_invoke", side_effect=AssertionError("model should not run")):
            decision = planner.decide(context(steps=0))

        self.assertEqual(decision["action"], "stop")
        self.assertEqual(planner.last_decision_source, "deterministic_budget_guard")
        self.assertEqual(planner.routing_events[-1]["reason"], "experiment_budget_exhausted")

    def test_budget_guard_hands_off_existing_lead_before_stopping(self):
        planner = CodexChainResearchPlanner(timeout=5, model="test-model")
        model_context = context(steps=0)
        model_context["research_leads"] = [{
            "candidate_status": "not_submitted", "decision_id": "D-003",
            "resource_ref": "ref-1", "owner_actor": "A", "reader_actor": "B",
        }]

        with patch.object(planner, "_invoke", side_effect=AssertionError("model should not run")):
            decision = planner.decide(model_context)

        self.assertEqual(decision["action"], "submit_candidate")
        self.assertEqual(decision["candidate"]["decision_id"], "D-003")

    def test_budget_guard_prioritizes_concrete_effect_over_syntactic_chain(self):
        planner = CodexChainResearchPlanner(timeout=5, model="test-model")
        model_context = context(steps=0, opportunities=[{
            "candidate_status": "not_submitted", "from_decision_id": "D-001",
            "to_decision_id": "D-002", "resource_ref": "ref-1",
            "invariant_kind": "authorization", "owner_actor": "A", "reader_actor": "B",
        }])
        model_context["research_leads"] = [{
            "candidate_status": "not_submitted", "decision_id": "D-003",
            "resource_ref": "ref-1", "owner_actor": "A", "reader_actor": "B",
        }]

        with patch.object(planner, "_invoke", side_effect=AssertionError("model should not run")):
            decision = planner.decide(model_context)

        self.assertEqual(decision["action"], "submit_candidate")
        self.assertEqual(decision["candidate"]["decision_id"], "D-003")
        self.assertEqual(planner.routing_events[-1]["handoff_action"], "submit_candidate")

    def test_interpretive_cross_identity_choice_remains_model_owned(self):
        resource = {"handle": "ref-1", "field": "widgetId", "associated_actors": ["A"],
                    "source_endpoint": "ep-list", "created_by": []}
        attempted = [
            {"endpoint": "ep-list", "method": "GET", "actor": actor, "resource_refs": []}
            for actor in ("A", "B")
        ] + [{"endpoint": "ep-item", "method": "GET", "actor": "A", "resource_refs": ["ref-1"]}]
        answer = {
            "action": "experiment", "hypothesis": "Another actor may cross the resource boundary",
            "reason": "The cross-identity delta requires interpretation",
            "expected_invariant": "B must not access A's private widget",
            "negative_control": "A can read its own widget", "alternative_hypotheses": [],
            "experiment": {"endpoint": "ep-item", "method": "GET", "actor": "B",
                           "bindings": [{"location": "path", "name": "widgetId",
                                         "value_ref": "ref-1", "literal": "",
                                         "value_type": "reference"}]},
            "candidate": {"decision_id": "", "resource_ref": "", "owner_actor": "",
                          "reader_actor": "", "claim": ""},
            "chain": {"decision_ids": [], "dependencies": [], "invariant_kind": "authorization",
                      "claim": "", "root_cause": "", "uncertainty": "",
                      "final_resource_ref": "", "owner_actor": "", "reader_actor": ""},
        }
        planner = isolated_planner()
        model_context = context(attempted=attempted, resources=[resource])
        model_context["recent_decisions"] = [{"negative_evidence": False}]
        with patch.object(planner, "_invoke", return_value=answer) as invoke:
            decision = planner.decide(model_context)
        self.assertEqual(decision["experiment"]["actor"], "B")
        self.assertEqual(planner.last_decision_source, "model")
        self.assertEqual(invoke.call_args.args[2], "high")

    def test_model_duplicate_is_suppressed_before_http_execution(self):
        resource = {"handle": "ref-1", "field": "widgetId", "associated_actors": ["A"],
                    "source_endpoint": "ep-list", "created_by": []}
        binding = {"location": "path", "name": "widgetId", "value_ref": "ref-1",
                   "literal": "", "value_type": "reference"}
        attempted = [
            {"endpoint": "ep-list", "method": "GET", "actor": actor,
             "resource_refs": [], "bindings": []} for actor in ("A", "B")
        ] + [
            {"endpoint": "ep-item", "method": "GET", "actor": actor,
             "resource_refs": ["ref-1"], "bindings": [binding]} for actor in ("A", "B")
        ]
        answer = {
            "action": "experiment", "hypothesis": "Repeat cross-actor access for confidence",
            "reason": "The model selected an already completed request",
            "expected_invariant": "B must not access A's private widget",
            "negative_control": "A can read its own widget", "alternative_hypotheses": [],
            "experiment": {"endpoint": "ep-item", "method": "GET", "actor": "B",
                           "bindings": [binding]},
            "candidate": {"decision_id": "", "resource_ref": "", "owner_actor": "",
                          "reader_actor": "", "claim": ""},
            "chain": {"decision_ids": [], "dependencies": [], "invariant_kind": "authorization",
                      "claim": "", "root_cause": "", "uncertainty": "",
                      "final_resource_ref": "", "owner_actor": "", "reader_actor": ""},
        }
        planner = isolated_planner()
        with patch.object(planner, "_invoke", return_value=answer):
            decision = planner.decide(context(attempted=attempted, resources=[resource]))
        self.assertEqual(decision["action"], "stop")
        self.assertTrue(planner.routing_events[-1]["duplicate_experiment_suppressed"])


if __name__ == "__main__":
    unittest.main()
