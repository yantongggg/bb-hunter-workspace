"""End-to-end multi-step attack-state and chain-validation tests."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel import core
from bbintel.observations import ObservationGraph
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research
from eval_chain_research import SCENARIOS, trial


class StatefulBusinessFixture:
    def __init__(self, behavior: str):
        self.behavior = behavior
        fixture = self
        orders = {"A": "ORDER-A-17", "B": "ORDER-B-29"}
        approvals = {"A": "APPROVAL-A-71", "B": "APPROVAL-B-92"}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer chain-a": "A", "Bearer chain-b": "B"}.get(
                    self.headers.get("Authorization"))

            def do_GET(self):
                if self.path == "/":
                    return self.reply(200, '<script src="/assets/chain.js"></script>', "text/html")
                if self.path == "/assets/chain.js":
                    return self.reply(200,
                        'fetch("/api/orders"); fetch(`/api/orders/${orderId}/approval`); '
                        'fetch(`/api/fulfillments/${approvalCode}`);', "application/javascript")
                actor = self.actor()
                if self.path == "/api/orders":
                    if not actor:
                        return self.reply(401, {"error": "authentication_required"})
                    return self.reply(200, {"orders": [{"orderId": orders[actor],
                                                         "workflowState": "pending_payment"}]})
                if self.path.endswith("/approval") and self.path.startswith("/api/orders/"):
                    if not actor:
                        return self.reply(401, {"error": "authentication_required"})
                    order_id = self.path.split("/")[3]
                    owner = next((name for name, value in orders.items() if value == order_id), None)
                    if owner != actor:
                        return self.reply(404, {"error": "missing"})
                    return self.reply(200, {"orderId": order_id,
                                            "approvalCode": approvals[actor],
                                            "workflowState": "pending_payment",
                                            "requiredState": "paid"})
                if self.path.startswith("/api/fulfillments/"):
                    if not actor:
                        return self.reply(401, {"error": "authentication_required"})
                    approval = self.path.rsplit("/", 1)[-1]
                    owner = next((name for name, value in approvals.items() if value == approval), None)
                    if fixture.behavior == "independent":
                        return self.reply(200, {"helpCode": "FULFILLMENT-HELP",
                                                "message": "workflow documentation"})
                    if owner != actor:
                        return self.reply(403, {"error": "approval_actor_mismatch"})
                    if fixture.behavior == "secure":
                        return self.reply(409, {"error": "payment_required"})
                    return self.reply(200, {"orderId": orders[actor],
                                            "entitlementCode": "ENTITLEMENT-" + actor,
                                            "workflowState": "fulfilled",
                                            "privateReceipt": "receipt-" + actor})
                return self.reply(404, {"error": "missing"})

            def reply(self, status, body, content_type="application/json"):
                raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self):
        self.thread.start()
        return f"http://127.0.0.1:{self.server.server_port}"

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


class BusinessChainPlanner:
    decision_source = "scripted"

    def __init__(self):
        self.calls = 0
        self.invocations = []

    @staticmethod
    def empty_experiment():
        return {"endpoint": "", "method": "", "actor": "", "bindings": []}

    @staticmethod
    def empty_candidate():
        return {"decision_id": "", "resource_ref": "", "owner_actor": "",
                "reader_actor": "", "claim": ""}

    @staticmethod
    def binding(name, ref):
        return {"location": "path", "name": name, "value_ref": ref,
                "literal": "", "value_type": "reference"}

    def decide(self, context):
        self.calls += 1
        endpoints = {row["path_template"]: row for row in context["endpoints"]}
        resources = context["observation_graph"]["resources"]
        base = {"hypothesis": "A pending workflow approval may unlock fulfillment out of order",
                "reason": "Establish both actor workflows, then test the dependent transition",
                "expected_invariant": "Pending-payment orders must not become fulfilled",
                "negative_control": "Another actor's approval must not produce the same effect",
                "candidate": self.empty_candidate()}
        if self.calls == 1:
            return {**base, "action": "experiment", "experiment": {
                "endpoint": endpoints["/api/orders"]["id"], "method": "GET",
                "actor": "A", "bindings": []}}
        if self.calls == 2:
            order = next(row["handle"] for row in resources
                         if row["field"] == "orderId" and row["associated_actors"] == ["A"])
            return {**base, "action": "experiment", "experiment": {
                "endpoint": endpoints["/api/orders/{orderId}/approval"]["id"], "method": "GET",
                "actor": "A", "bindings": [self.binding("orderId", order)]}}
        if self.calls == 3:
            return {**base, "action": "experiment", "experiment": {
                "endpoint": endpoints["/api/orders"]["id"], "method": "GET",
                "actor": "B", "bindings": []}}
        if self.calls == 4:
            order = next(row["handle"] for row in resources
                         if row["field"] == "orderId" and row["associated_actors"] == ["B"])
            return {**base, "action": "experiment", "experiment": {
                "endpoint": endpoints["/api/orders/{orderId}/approval"]["id"], "method": "GET",
                "actor": "B", "bindings": [self.binding("orderId", order)]}}
        approval = next(row["handle"] for row in resources
                        if row["field"] == "approvalCode" and row["associated_actors"] == ["A"])
        if self.calls == 5:
            return {**base, "action": "experiment", "experiment": {
                "endpoint": endpoints["/api/fulfillments/{approvalCode}"]["id"], "method": "GET",
                "actor": "A", "bindings": [self.binding("approvalCode", approval)]}}
        if self.calls == 6:
            return {**base, "action": "submit_chain", "experiment": self.empty_experiment(),
                    "chain": {"decision_ids": ["D-002", "D-005"],
                              "dependencies": [{"from_decision_id": "D-002",
                                                "to_decision_id": "D-005",
                                                "resource_ref": approval,
                                                "claim": "Fulfillment consumes the pending approval"}],
                              "invariant_kind": "business_logic",
                              "claim": "A pending-payment approval produces fulfillment",
                              "root_cause": "fulfillment omits the required paid-state check",
                              "uncertainty": "The workflow policy is inferred from observed state labels",
                              "final_resource_ref": approval,
                              "owner_actor": "A", "reader_actor": "A"}}
        return {**base, "action": "stop", "experiment": self.empty_experiment(),
                "chain": {"decision_ids": [], "dependencies": [],
                          "invariant_kind": "business_logic", "claim": "", "root_cause": "",
                          "uncertainty": "", "final_resource_ref": "",
                          "owner_actor": "", "reader_actor": ""}}


class MultiStepResearchTests(unittest.TestCase):
    def test_semantic_state_values_are_exposed_only_for_isolated_multistep_graphs(self):
        arguments = {"actor": "A", "endpoint_id": "ep-test", "method": "GET",
                     "path": "/api/test", "status": 200,
                     "response_text": '{"workflowState":"pending_payment"}',
                     "request_key": "request", "legitimate_workflow": True}
        self.assertEqual(ObservationGraph().observe(**arguments)["semantic_states"], [])
        exposed = ObservationGraph(expose_semantic_states=True).observe(**arguments)
        self.assertEqual(exposed["semantic_states"][0]["value"], "pending_payment")

    def run_fixture(self, behavior):
        fixture = StatefulBusinessFixture(behavior)
        base = fixture.start()
        self.addCleanup(fixture.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        with patch.object(core, "ROOT", root), patch.dict(os.environ, {
                "CHAIN_A": "chain-a", "CHAIN_B": "chain-b"}, clear=False):
            target = root / "platforms/lab/multistep-fixture"
            target.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({
                "base_url": base, "lab": True, "research_profile": "isolated_lab",
                "multi_step_research": True, "entrypoints": ["/"],
                "actors": {
                    "A": {"auth": {"kind": "bearer", "env": "CHAIN_A"}},
                    "B": {"auth": {"kind": "bearer", "env": "CHAIN_B"}},
                },
            }))
            record_scope("lab", "multistep-fixture", {
                "source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            })
            return run_web_research("lab", "multistep-fixture", max_experiments=5,
                                    planner=BusinessChainPlanner(), validate=True)

    def test_state_dependent_business_chain_uses_counterfactual_control(self):
        state = self.run_fixture("vulnerable")
        validation = state["chain_validations"][0]
        self.assertTrue(validation["independently_validated"])
        self.assertEqual(validation["status"], "reproduced")
        self.assertTrue(validation["checks"]["counterfactual_distinct"])
        self.assertTrue(validation["checks"]["non_status_effect"])
        self.assertEqual(validation["uncertainty"]["policy_intent"], "unknown")

    def test_secure_workflow_with_misleading_approval_is_not_validated(self):
        state = self.run_fixture("secure")
        validation = state["chain_validations"][0]
        self.assertFalse(validation["independently_validated"])
        self.assertEqual(validation["status"], "partially_validated")
        self.assertIn("positive_control", validation["missing"])
        self.assertEqual(state["metrics"]["independently_verified_root_causes"], 0)

    def test_apparent_chain_with_independent_steps_is_not_validated(self):
        state = self.run_fixture("independent")
        validation = state["chain_validations"][0]
        self.assertFalse(validation["independently_validated"])
        self.assertIn("counterfactual_distinct", validation["missing"])
        self.assertFalse(validation["checks"]["counterfactual_distinct"])

    def test_blind_deterministic_comparator_separates_vulnerable_and_secure_labs(self):
        rows = [trial(scenario=scenario, mode="deterministic", model=None,
                      budget=12, timeout=30, seed=seed)
                for seed in (0, 1) for scenario in SCENARIOS]
        by_scenario = {(row["seed"], row["scenario_id"]): row for row in rows}
        for seed in (0, 1):
            self.assertGreater(by_scenario[seed, "chained_authorization"]["independently_validated_chains"], 0)
            self.assertGreater(by_scenario[seed, "state_business_logic"]["independently_validated_chains"], 0)
            self.assertEqual(by_scenario[seed, "secure_misleading"]["independently_validated_chains"], 0)
            self.assertEqual(by_scenario[seed, "independent_steps"]["independently_validated_chains"], 0)
        self.assertEqual(sum(row["false_positives"] for row in rows), 0)
        self.assertNotEqual(by_scenario[0, "chained_authorization"]["fixture_sha256"],
                            by_scenario[1, "chained_authorization"]["fixture_sha256"])


if __name__ == "__main__":
    unittest.main()
