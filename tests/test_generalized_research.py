"""Generalized Surface Catalog, Observation Graph, auth, executor, and validator tests."""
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
from bbintel.agent_runner import chain_research_decision_schema, research_decision_schema
from bbintel.auth_context import AuthContextStore
from bbintel.experiment import ExperimentExecutor
from bbintel.observations import ObservationGraph
from bbintel.scope import record_scope
from bbintel.surface import SurfaceCatalog, ingest_file, ingest_html_text, ingest_javascript_text
from bbintel.web_research import run_web_research


def _strict_objects(schema):
    if isinstance(schema, dict):
        if schema.get("type") == "object":
            assert set(schema.get("required") or []) == set((schema.get("properties") or {}).keys())
            assert schema.get("additionalProperties") is False
        for value in schema.values():
            _strict_objects(value)
    elif isinstance(schema, list):
        for value in schema:
            _strict_objects(value)


class SurfaceCatalogTests(unittest.TestCase):
    def test_html_javascript_har_and_openapi_merge_without_manifest(self):
        catalog = SurfaceCatalog()
        _, scripts = ingest_html_text('<script src="/assets/app.js"></script>', "index.html", catalog)
        self.assertEqual(scripts, ["/assets/app.js"])
        ingest_javascript_text(
            'fetch(`/api/widgets/${widgetCode}`); axios.post("/api/search?q=");'
            'const px="identity/", routes={UPDATE:"api/v2/user/change"};'
            'function* update(){const target=px+routes.UPDATE;'
            'fetch(target+"?preview=true",{method:"POST",'
            'body:JSON.stringify({displayName:value,enabled:true})});}',
            "app.js", catalog,
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            har = root / "traffic.har"
            har.write_text(json.dumps({"log": {"entries": [{"request": {
                "url": "http://127.0.0.1/api/widgets/W-1?view=full", "method": "GET",
                "queryString": [{"name": "view", "value": "full"}],
            }}]}}))
            openapi = root / "openapi.json"
            openapi.write_text(json.dumps({"openapi": "3.1.0", "paths": {
                "/api/widgets/{widgetCode}": {"patch": {
                    "parameters": [{"in": "query", "name": "preview"}],
                    "requestBody": {"content": {"application/json": {"schema": {
                        "type": "object", "properties": {"displayName": {"type": "string"}}
                    }}}}
                }}
            }}))
            ingest_file(har, catalog)
            ingest_file(openapi, catalog)
        rows = {row["path_template"]: row for row in catalog.endpoints()}
        self.assertIn("/api/widgets/{widgetCode}", rows)
        widget = rows["/api/widgets/{widgetCode}"]
        self.assertEqual(widget["path_slots"], ["widgetCode"])
        self.assertEqual(widget["methods"], ["GET", "PATCH"])
        self.assertEqual(widget["query_slots"], ["preview"])
        self.assertEqual(widget["body_slots"], ["displayName"])
        concrete = rows["/api/widgets/W-1"]
        self.assertEqual(concrete["confidence"], "observed")
        self.assertEqual(concrete["query_slots"], ["view"])
        self.assertEqual(rows["/identity/api/v2/user/change"]["methods"], ["POST"])
        self.assertEqual(rows["/identity/api/v2/user/change"]["query_slots"], ["preview"])
        self.assertEqual(rows["/identity/api/v2/user/change"]["body_slots"], ["displayName", "enabled"])

    def test_strict_research_schema_at_every_object_level(self):
        _strict_objects(research_decision_schema())

    def test_strict_chain_research_schema_supports_dependencies(self):
        schema = chain_research_decision_schema()
        _strict_objects(schema)
        self.assertIn("submit_chain", schema["properties"]["action"]["enum"])
        chain = schema["properties"]["chain"]
        self.assertIn("dependencies", chain["properties"])
        self.assertIn("uncertainty", chain["properties"])


class AuthAndObservationTests(unittest.TestCase):
    def test_bearer_cookie_and_legacy_contexts_hide_secrets(self):
        store = AuthContextStore.from_config({"actors": {
            "A": {"token_env": "AUTH_A"},
            "B": {"auth": {"kind": "cookie", "env": "AUTH_B", "cookie_name": "sid"}},
        }}, {"AUTH_A": "bearer-private", "AUTH_B": "cookie-private"})
        self.assertEqual(store.headers_for("A"), {"Authorization": "Bearer bearer-private"})
        self.assertEqual(store.headers_for("B"), {"Cookie": "sid=cookie-private"})
        public = json.dumps(store.public_context())
        self.assertNotIn("bearer-private", public)
        self.assertNotIn("cookie-private", public)
        self.assertNotEqual(store.group_for("A"), store.group_for("B"))

    def test_nested_arbitrary_identifiers_are_inferred_not_declared_owned(self):
        graph = ObservationGraph()
        profile = graph.observe(
            actor="A", endpoint_id="ep-collection", method="GET", path="/api/fleet",
            status=200, request_key="request-a", legitimate_workflow=True,
            response_text=json.dumps({"payload": [{"vehicle": {
                "vin": "VIN-A-729", "profile": {"displayName": "alpha"},
                "accessToken": "must-not-appear",
            }}]}),
        )
        self.assertEqual(profile["json_kind"], "object")
        vin = next(row for row in graph.resources.values() if row["field"] == "vin")
        self.assertEqual(vin["ownership"], "unknown")
        self.assertEqual(vin["associated_actors"], ["A"])
        persisted = json.dumps(graph.to_dict())
        self.assertNotIn("VIN-A-729", persisted)
        self.assertNotIn("must-not-appear", persisted)
        self.assertTrue(any(fact["secret_like"] for fact in graph.facts))

    def test_executor_rejects_unknown_surface_identity_slot_reference_and_repeat(self):
        catalog = SurfaceCatalog()
        endpoint = catalog.add("/api/items/{itemCode}?view=", methods=["GET"], source="test",
                               source_type="har", confidence="observed")
        graph = ObservationGraph()
        profile = graph.observe(actor="A", endpoint_id="ep-source", method="GET", path="/api/items",
                                status=200, request_key="source", legitimate_workflow=True,
                                response_text='[{"itemCode":"ITEM-A"}]')
        ref = profile["resource_handles"][0]
        auth = AuthContextStore.from_config({"actors": {
            "A": {"token_env": "A_ENV"}, "B": {"token_env": "B_ENV"},
        }}, {"A_ENV": "token-a", "B_ENV": "token-b"})
        executor = ExperimentExecutor(base_url="http://127.0.0.1:9999", platform="lab", target="unused",
                                      lab=True, catalog=catalog, graph=graph, auth=auth)
        valid = {"endpoint": endpoint["id"], "method": "GET", "actor": "B", "bindings": [
            {"location": "path", "name": "itemCode", "value_ref": ref, "literal": "",
             "value_type": "reference"},
            {"location": "query", "name": "view", "value_ref": "", "literal": "compact",
             "value_type": "string"},
        ]}
        prepared = executor.prepare(valid)
        self.assertEqual(prepared["path"], "/api/items/ITEM-A?view=compact")
        bad = [
            {**valid, "endpoint": "ep-unknown"}, {**valid, "method": "DELETE"},
            {**valid, "actor": "C"},
            {**valid, "bindings": [{"location": "path", "name": "other", "value_ref": ref,
                                      "literal": "", "value_type": "reference"}]},
            {**valid, "bindings": [{"location": "path", "name": "itemCode", "value_ref": "ref-missing",
                                      "literal": "", "value_type": "reference"}]},
        ]
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                executor.prepare(value)
        executor.attempted.add(prepared["key"])
        with self.assertRaisesRegex(ValueError, "Repeated"):
            executor.prepare(valid)


class AdaptiveFixture:
    def __init__(self, vulnerable: bool):
        self.vulnerable = vulnerable
        objects = {
            "A": {"serialCode": "SERIAL-A-742", "profile": {"nickname": "owner-alpha", "tier": "silver"}},
            "B": {"serialCode": "SERIAL-B-913", "profile": {"nickname": "owner-beta", "tier": "bronze"}},
        }
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer token-a": "A", "Bearer token-b": "B"}.get(self.headers.get("Authorization"))

            def do_GET(self):
                if self.path == "/":
                    return self.reply(200, '<html><script src="/assets/app.js"></script></html>', "text/html")
                if self.path == "/assets/app.js":
                    script = 'fetch("/api/catalog"); fetch(`/api/catalog/${serialCode}`);'
                    return self.reply(200, script, "application/javascript")
                actor = self.actor()
                if self.path == "/api/catalog":
                    if not actor:
                        return self.reply(200, {"error": "authentication required"})
                    return self.reply(206, [{"envelope": {"asset": objects[actor]}}])
                if self.path.startswith("/api/catalog/"):
                    code = self.path.rsplit("/", 1)[-1]
                    owner = next((name for name, row in objects.items() if row["serialCode"] == code), None)
                    if not actor:
                        return self.reply(200, {"error": "authentication required"})
                    if owner is None:
                        return self.reply(404, {"error": "missing"})
                    if not fixture.vulnerable and actor != owner:
                        return self.reply(404, {"error": "missing"})
                    return self.reply(206, {"envelope": {"asset": objects[owner]}})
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


class FeedbackPlanner:
    """Test double exercising the real executor; never autonomy evidence."""

    decision_source = "scripted"

    def __init__(self):
        self.invocations = []
        self.calls = 0

    @staticmethod
    def empty_candidate():
        return {"decision_id": "", "resource_ref": "", "owner_actor": "",
                "reader_actor": "", "claim": ""}

    @staticmethod
    def empty_experiment():
        return {"endpoint": "", "method": "", "actor": "", "bindings": []}

    def decide(self, context):
        self.calls += 1
        endpoints = {row["path_template"]: row for row in context["endpoints"]}
        base = {"hypothesis": "Actor-scoped resources may be missing object authorization",
                "reason": "Use the next actual observation to discriminate the hypothesis",
                "expected_invariant": "One identity must not read another identity's private resource",
                "negative_control": "The reader must retain access to its own analogous resource"}
        if self.calls == 1:
            return {**base, "action": "experiment", "candidate": self.empty_candidate(),
                    "experiment": {"endpoint": endpoints["/api/catalog"]["id"], "method": "GET",
                                   "actor": "A", "bindings": []}}
        if self.calls == 2:
            return {**base, "action": "experiment", "candidate": self.empty_candidate(),
                    "experiment": {"endpoint": endpoints["/api/catalog"]["id"], "method": "GET",
                                   "actor": "B", "bindings": []}}
        if self.calls == 3:
            resources = context["observation_graph"]["resources"]
            owner_ref = next(row["handle"] for row in resources
                             if row["field"] == "serialCode" and row["associated_actors"] == ["A"])
            return {**base, "action": "experiment", "candidate": self.empty_candidate(),
                    "experiment": {"endpoint": endpoints["/api/catalog/{serialCode}"]["id"],
                                   "method": "GET", "actor": "B", "bindings": [{
                                       "location": "path", "name": "serialCode",
                                       "value_ref": owner_ref, "literal": "", "value_type": "reference",
                                   }]}}
        if self.calls == 4:
            resources = context["observation_graph"]["resources"]
            owner_ref = next(row["handle"] for row in resources
                             if row["field"] == "serialCode" and "A" in row["associated_actors"])
            return {**base, "action": "submit_candidate", "experiment": self.empty_experiment(),
                    "candidate": {"decision_id": "D-003", "resource_ref": owner_ref,
                                  "owner_actor": "A", "reader_actor": "B",
                                  "claim": "B received the resource associated with A's workflow"}}
        return {**base, "action": "stop", "experiment": self.empty_experiment(),
                "candidate": self.empty_candidate()}


class ClaimOnlyPlanner:
    decision_source = "scripted"

    def __init__(self):
        self.calls = 0
        self.invocations = []

    def decide(self, _context):
        self.calls += 1
        base = {"hypothesis": "A model claim without an executed experiment is not evidence",
                "reason": "Attempt to submit an unsupported candidate",
                "expected_invariant": "Independent execution must precede validation",
                "negative_control": "No control exists"}
        if self.calls == 1:
            return {**base, "action": "submit_candidate", "experiment": FeedbackPlanner.empty_experiment(),
                    "candidate": {"decision_id": "D-999", "resource_ref": "ref-invented",
                                  "owner_actor": "A", "reader_actor": "B",
                                  "claim": "The model asserts a vulnerability without HTTP evidence"}}
        return {**base, "action": "stop", "experiment": FeedbackPlanner.empty_experiment(),
                "candidate": FeedbackPlanner.empty_candidate()}


class DuplicateCandidatePlanner(FeedbackPlanner):
    def decide(self, context):
        if self.calls < 4:
            return super().decide(context)
        self.calls += 1
        resources = context["observation_graph"]["resources"]
        owner_ref = next(row["handle"] for row in resources
                         if row["field"] == "serialCode" and "A" in row["associated_actors"])
        base = {"hypothesis": "Duplicate claims must not trigger repeated independent validation",
                "reason": "Resubmit the same endpoint, resource, and actor delta",
                "expected_invariant": "One identity must not read another identity's private resource",
                "negative_control": "The reader must retain access to its own analogous resource"}
        if self.calls == 5:
            return {**base, "action": "submit_candidate", "experiment": self.empty_experiment(),
                    "candidate": {"decision_id": "D-003", "resource_ref": owner_ref,
                                  "owner_actor": "A", "reader_actor": "B",
                                  "claim": "Repeat the already submitted cross-identity claim"}}
        return {**base, "action": "stop", "experiment": self.empty_experiment(),
                "candidate": self.empty_candidate()}


class PrematureStopPlanner(FeedbackPlanner):
    def __init__(self):
        super().__init__()
        self.contexts = []

    def decide(self, context):
        self.contexts.append(context)
        if self.calls < 3:
            return super().decide(context)
        self.calls += 1
        base = {"hypothesis": "The observed actor delta may violate an inferred access boundary",
                "reason": "Exercise stopping and candidate handoff after decisive evidence",
                "expected_invariant": "Actor-scoped collections should remain isolated",
                "negative_control": "The reader's analogous resource must remain distinct"}
        if self.calls == 4:
            return {**base, "action": "stop", "experiment": self.empty_experiment(),
                    "candidate": self.empty_candidate()}
        if self.calls == 5:
            lead = context["research_leads"][0]
            return {**base, "action": "submit_candidate", "experiment": self.empty_experiment(),
                    "candidate": {"decision_id": lead["decision_id"],
                                  "resource_ref": lead["resource_ref"],
                                  "owner_actor": lead["owner_actor"],
                                  "reader_actor": lead["reader_actor"],
                                  "claim": "The alternate identity repeated an actor-associated resource"}}
        return {**base, "action": "stop", "experiment": self.empty_experiment(),
                "candidate": self.empty_candidate()}


class ReverseDirectionPlanner(FeedbackPlanner):
    def decide(self, context):
        if self.calls < 4:
            return super().decide(context)
        self.calls += 1
        endpoints = {row["path_template"]: row for row in context["endpoints"]}
        resources = context["observation_graph"]["resources"]
        ref = next(row["handle"] for row in resources
                   if row["field"] == "serialCode" and row["associated_actors"] == ["B"])
        base = {"hypothesis": "Reverse direction may repeat an already validated endpoint root cause",
                "reason": "Exercise root-cause-level deduplication",
                "expected_invariant": "Actor-scoped collections should remain isolated",
                "negative_control": "The reader's own resource remains distinct"}
        if self.calls == 5:
            return {**base, "action": "experiment", "candidate": self.empty_candidate(),
                    "experiment": {"endpoint": endpoints["/api/catalog/{serialCode}"]["id"],
                                   "method": "GET", "actor": "A", "bindings": [{
                                       "location": "path", "name": "serialCode", "value_ref": ref,
                                       "literal": "", "value_type": "reference"}]}}
        if self.calls == 6:
            return {**base, "action": "submit_candidate", "experiment": self.empty_experiment(),
                    "candidate": {"decision_id": "D-005", "resource_ref": ref,
                                  "owner_actor": "B", "reader_actor": "A",
                                  "claim": "Reverse actor direction repeated the same endpoint behavior"}}
        return {**base, "action": "stop", "experiment": self.empty_experiment(),
                "candidate": self.empty_candidate()}


class FeedbackChainPlanner(FeedbackPlanner):
    def decide(self, context):
        if self.calls < 3:
            return super().decide(context)
        self.calls += 1
        resources = context["observation_graph"]["resources"]
        ref = next(row["handle"] for row in resources
                   if row["field"] == "serialCode" and row["associated_actors"] == ["A"])
        base = {"hypothesis": "A discovered actor-associated reference may enable a dependent cross-identity read",
                "reason": "Submit the observed reference-flow sequence for independent chain validation",
                "expected_invariant": "A reference learned from A must not enable B to read A's private state",
                "negative_control": "B's analogous resource and anonymous access must remain distinct"}
        if self.calls == 4:
            return {**base, "action": "submit_chain", "experiment": self.empty_experiment(),
                    "candidate": self.empty_candidate(), "chain": {
                        "decision_ids": ["D-001", "D-003"],
                        "invariant_kind": "authorization",
                        "dependencies": [{"from_decision_id": "D-001",
                                          "to_decision_id": "D-003",
                                          "resource_ref": ref,
                                          "claim": "D-003 consumes the reference observed by D-001"}],
                        "claim": "Reference discovery followed by alternate-identity use exposes private state",
                        "root_cause": "reference from an actor-scoped collection is accepted cross-identity",
                        "uncertainty": "Application policy intent remains unknown",
                        "final_resource_ref": ref, "owner_actor": "A", "reader_actor": "B"}}
        return {**base, "action": "stop", "experiment": self.empty_experiment(),
                "candidate": self.empty_candidate(), "chain": self.empty_chain()}

    @staticmethod
    def empty_chain():
        return {"decision_ids": [], "dependencies": [], "invariant_kind": "authorization",
                "claim": "", "root_cause": "",
                "uncertainty": "", "final_resource_ref": "", "owner_actor": "",
                "reader_actor": ""}


class GeneralizedLoopTests(unittest.TestCase):
    def run_fixture(self, vulnerable, planner=None, budget=4, *, research_profile="conservative",
                    declare_access_intent=True, multi_step_research=False):
        fixture = AdaptiveFixture(vulnerable)
        base = fixture.start()
        self.addCleanup(fixture.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        with patch.object(core, "ROOT", root), patch.dict(os.environ, {
                "GENERAL_A": "token-a", "GENERAL_B": "token-b"}, clear=False):
            target = root / "platforms/lab/generalized-fixture"
            target.mkdir(parents=True)
            config = {
                "base_url": base, "lab": True, "research_mode": "generalized",
                "entrypoints": ["/"],
                "research_profile": research_profile,
                "multi_step_research": multi_step_research,
                "actors": {
                    "A": {"auth": {"kind": "bearer", "env": "GENERAL_A"}},
                    "B": {"auth": {"kind": "bearer", "env": "GENERAL_B"}},
                }
            }
            if declare_access_intent:
                config["access_intents"] = [{"path_template": "/api/catalog/{serialCode}",
                                             "intent": "owner_only", "source": "fixture policy",
                                             "evidence_kind": "fixture_oracle"}]
            (target / "target.json").write_text(json.dumps(config))
            record_scope("lab", "generalized-fixture", {"source_kind": "local-lab",
                "retrieval_status": "recorded", "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            state = run_web_research("lab", "generalized-fixture", max_experiments=budget,
                                     planner=planner or FeedbackPlanner(), validate=True)
            persisted = (target / "research/web_research.json").read_text()
            attack_graph_path = target / "research/attack_state_graph.json"
            state["_persisted_attack_state_graph"] = (
                json.loads(attack_graph_path.read_text()) if attack_graph_path.is_file() else None)
        self.assertNotIn("token-a", persisted)
        self.assertNotIn("token-b", persisted)
        return state

    def test_nested_top_level_array_fixture_is_validated_but_requires_canonical_gate(self):
        state = self.run_fixture(True)
        self.assertEqual(state["metrics"]["actual_http_experiments"], 3)
        self.assertEqual(state["metrics"]["model_driven_experiments"], 0)
        self.assertEqual(state["metrics"]["scripted_experiments"], 3)
        self.assertEqual(state["metrics"]["independently_validated_root_causes"], 1)
        self.assertEqual(state["metrics"]["independently_verified_root_causes"], 0)
        self.assertEqual(state["validations"][0]["verdict"], "pending_canonical_confirmation")
        self.assertFalse(state["validations"][0]["verified"])
        self.assertTrue(state["validations"][0]["checks"]["non_status_effect"])
        self.assertEqual(state["validations"][0]["roles"]["baseline"]["status"], 206)
        self.assertEqual(state["validations"][0]["roles"]["public_control"]["status"], 200)
        coverage = state["closure_coverage"]
        self.assertGreaterEqual(coverage["summary"]["validated_candidate"], 1)
        self.assertGreaterEqual(coverage["summary"]["open_proof_gap"], 1)
        self.assertFalse(coverage["complete"])
        self.assertTrue(all(row["assertion_source"] == "MACHINE_OBSERVED"
                            for row in coverage["entries"]))

    def test_research_persists_observed_and_inferred_attack_state_graph(self):
        state = self.run_fixture(True)
        graph = state["_persisted_attack_state_graph"]
        self.assertIsNotNone(graph)
        self.assertEqual(graph["schema"], "bbintel.attack_state_graph.v1")
        kinds = {node["kind"] for node in graph["nodes"]}
        self.assertTrue({"identity", "operation", "resource", "experiment",
                         "application_state", "hypothesis", "evidence"} <= kinds)
        self.assertTrue(any(edge["kind"] == "depends_on" for edge in graph["edges"]))
        self.assertTrue(any(row["epistemic_status"] == "observed" for row in graph["nodes"] + graph["edges"]))
        self.assertTrue(any(row["epistemic_status"] == "inferred" for row in graph["nodes"] + graph["edges"]))
        serialized = json.dumps(graph)
        self.assertNotIn("token-a", serialized)
        self.assertNotIn("token-b", serialized)
        self.assertNotIn("SERIAL-A-742", serialized)

    def test_reference_flow_chain_is_independently_replayed_and_validated(self):
        state = self.run_fixture(
            True, planner=FeedbackChainPlanner(), research_profile="isolated_lab",
            declare_access_intent=False, multi_step_research=True,
        )
        validation = state["chain_validations"][0]
        self.assertTrue(validation["independently_validated"])
        self.assertEqual(validation["verdict"], "pending_canonical_confirmation")
        self.assertEqual(validation["status"], "reproduced")
        self.assertTrue(validation["checks"]["reproducible_sequence"])
        self.assertTrue(validation["checks"]["dependency_evidence_complete"])
        self.assertTrue(validation["checks"]["counterfactual_distinct"])
        self.assertFalse(validation["verified"])
        self.assertEqual(validation["uncertainty"]["policy_intent"], "unknown")
        graph = state["_persisted_attack_state_graph"]
        self.assertIn("security_hypothesis", {row["kind"] for row in graph["nodes"]})
        self.assertIn("validation_evidence", {row["kind"] for row in graph["nodes"]})
        self.assertTrue(any(row["kind"] == "enables" for row in graph["edges"]))

    def test_secure_negative_control_never_confirms(self):
        state = self.run_fixture(False)
        self.assertEqual(state["metrics"]["independently_verified_root_causes"], 0)
        self.assertIsNone(state["metrics"]["false_confirmations"])
        self.assertEqual(state["validations"][0]["verdict"], "inconclusive")
        self.assertIn("delta_matches_owner_resource", state["validations"][0]["missing"])

    def test_isolated_lab_unknown_intent_collects_controls_without_confirming(self):
        state = self.run_fixture(True, research_profile="isolated_lab",
                                 declare_access_intent=False)
        validation = state["validations"][0]
        endpoint = next(row for row in state["surface_catalog"]["endpoints"]
                        if row["path_template"] == "/api/catalog/{serialCode}")
        self.assertEqual(endpoint["access_intent"], "unknown")
        self.assertTrue(validation["independently_validated"])
        self.assertEqual(validation["policy_intent_status"], "unknown")
        self.assertEqual(validation["policy_hypothesis_basis"],
                         "actor_scoped_workflows_and_independent_controls")
        self.assertEqual(validation["verdict"], "pending_canonical_confirmation")
        self.assertFalse(validation["verified"])
        self.assertEqual(state["pipeline_diagnostics"]["stage_counts"]["interpreted_leads"], 1)
        self.assertEqual(state["pipeline_diagnostics"]["stage_counts"]["validated_behaviors"], 1)
        self.assertEqual(state["pipeline_diagnostics"]["bottleneck"], "none")

    def test_isolated_lab_controls_reject_secure_unknown_intent(self):
        state = self.run_fixture(False, research_profile="isolated_lab",
                                 declare_access_intent=False)
        validation = state["validations"][0]
        self.assertFalse(validation["independently_validated"])
        self.assertIn("delta_matches_owner_resource", validation["missing"])
        self.assertEqual(state["metrics"]["independently_validated_root_causes"], 0)

    def test_isolated_lab_defers_stop_until_observed_lead_is_submitted(self):
        planner = PrematureStopPlanner()
        state = self.run_fixture(True, planner=planner, research_profile="isolated_lab",
                                 declare_access_intent=False)
        deferred = next(row for row in state["decisions"] if row["action"] == "stop_deferred")
        self.assertEqual(deferred["unsubmitted_leads"], 1)
        lead = planner.contexts[4]["research_leads"][0]
        self.assertEqual(lead["decision_id"], "D-003")
        self.assertEqual(lead["reader_actor"], "B")
        self.assertEqual(state["candidates"][0]["decision_id"], "D-003")
        self.assertTrue(state["validations"][0]["independently_validated"])
        self.assertEqual(state["decisions"][-1]["action"], "stop")

    def test_model_claim_without_real_experiment_cannot_enter_validation(self):
        state = self.run_fixture(True, planner=ClaimOnlyPlanner(), budget=2)
        self.assertEqual(state["candidates"][0]["verdict"], "rejected")
        self.assertEqual(state["validations"], [])
        self.assertEqual(state["metrics"]["independently_verified_root_causes"], 0)
        trace = next(row for row in state["decisions"] if row["action"] == "submit_candidate")
        self.assertEqual(trace["candidate"]["decision_id"], "D-999")
        self.assertIn("completed real experiment", trace["rejection"])

    def test_duplicate_candidate_does_not_repeat_independent_validation(self):
        state = self.run_fixture(True, planner=DuplicateCandidatePlanner(), budget=4)
        self.assertEqual(len(state["candidates"]), 2)
        self.assertEqual(len(state["validations"]), 1)
        self.assertEqual(state["candidates"][1]["verdict"], "rejected")
        self.assertIn("Duplicate candidate", state["candidates"][1]["rejection"])

    def test_reverse_direction_does_not_revalidate_same_endpoint_root_cause(self):
        state = self.run_fixture(True, planner=ReverseDirectionPlanner(), budget=5,
                                 research_profile="isolated_lab", declare_access_intent=False)
        self.assertEqual(len(state["candidates"]), 2)
        self.assertEqual(len(state["validations"]), 1)
        self.assertEqual(state["candidates"][1]["verdict"], "rejected")
        self.assertIn("root cause", state["candidates"][1]["rejection"])


if __name__ == "__main__":
    unittest.main()
