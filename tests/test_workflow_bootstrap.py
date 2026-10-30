"""Phase 3.1 workflow bootstrap and cleanup integrity tests."""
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
from bbintel.auth_context import AuthContextStore
from bbintel.deterministic_research import DeterministicResearchPlanner
from bbintel.experiment import ExperimentExecutor
from bbintel.observations import ObservationGraph
from bbintel.scope import record_scope
from bbintel.surface import SurfaceCatalog, ingest_javascript_text
from bbintel.workflow import WorkflowLedger, discovered_workflows
from bbintel.web_research import run_web_research


def binding(location, name, *, ref="", literal="", value_type="reference"):
    return {"location": location, "name": name, "value_ref": ref,
            "literal": literal, "value_type": value_type}


class WorkflowServer:
    def __init__(self):
        outer = self
        self.resources = {"A": [], "B": []}
        self.last_quantity_type = None

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer alpha": "A", "Bearer beta": "B"}.get(self.headers.get("Authorization"))

            def do_GET(self):
                actor = self.actor()
                if self.path == "/api/templates":
                    return self.reply(200, [{"templateCode": "TPL-1"}])
                if self.path == "/api/resources" and actor:
                    return self.reply(200, {"resources": outer.resources[actor]})
                return self.reply(404, {"error": "missing"})

            def do_POST(self):
                actor = self.actor()
                if self.path != "/api/resources" or not actor:
                    return self.reply(404, {"error": "missing"})
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                outer.last_quantity_type = type(body.get("quantity"))
                resource = {"resourceId": f"RES-{actor}-{len(outer.resources[actor]) + 1}",
                            "templateCode": body.get("templateCode"), "quantity": body.get("quantity")}
                outer.resources[actor].append(resource)
                return self.reply(201, {"resource": resource})

            def do_DELETE(self):
                actor = self.actor()
                resource_id = self.path.rsplit("/", 1)[-1]
                before = len(outer.resources.get(actor, []))
                outer.resources[actor] = [row for row in outer.resources.get(actor, [])
                                          if row["resourceId"] != resource_id]
                return self.reply(202 if len(outer.resources[actor]) < before else 404,
                                  {"removed": len(outer.resources[actor]) < before})

            def reply(self, status, body):
                raw = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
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


class WorkflowDiscoveryTests(unittest.TestCase):
    def test_minified_first_party_write_inputs_and_relationships_are_discovered(self):
        catalog = SurfaceCatalog()
        ingest_javascript_text(
            'const p="api/",r={LIST:"resources",CREATE:"resources",CLEAN:"resources/<resourceId>"};'
            'function* a(){const u=p+r.LIST;fetch(u,{method:"GET"})}'
            'function* b(){const u=p+r.CREATE;fetch(u,{method:"POST",body:JSON.stringify('
            '{templateCode:t,quantity:1})})}'
            'function* c(){const u=p+r.CLEAN;fetch(u+"?force=true",{method:"DELETE"})}',
            "first-party.js", catalog,
        )
        rows = {row["path_template"]: row for row in catalog.endpoints()}
        self.assertEqual(rows["/api/resources"]["methods"], ["GET", "POST"])
        self.assertEqual(rows["/api/resources"]["body_slots"], ["quantity", "templateCode"])
        self.assertEqual(rows["/api/resources/{resourceId}"]["methods"], ["DELETE"])
        self.assertEqual(rows["/api/resources/{resourceId}"]["query_slots"], ["force"])
        workflows = discovered_workflows(catalog)
        create = next(row for row in workflows if row["method"] == "POST")
        self.assertTrue(create["related_read_endpoints"])
        self.assertIn("javascript", create["first_party_sources"])


class WorkflowLedgerTests(unittest.TestCase):
    def setUp(self):
        self.fixture = WorkflowServer()
        self.base = self.fixture.start()
        self.addCleanup(self.fixture.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root_patch = patch.object(core, "ROOT", Path(self.temp.name))
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        record_scope("lab", "workflow-fixture", {"source_kind": "local-lab",
            "retrieval_status": "recorded", "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
        self.catalog = SurfaceCatalog()
        self.templates = self.catalog.add("/api/templates", methods=["GET"], source="ui.js",
                                          source_type="javascript")
        self.collection = self.catalog.add("/api/resources", methods=["GET", "POST"], source="ui.js",
                                           source_type="javascript",
                                           body_fields=["templateCode", "quantity"])
        self.cleanup_endpoint = self.catalog.add("/api/resources/{resourceId}", methods=["DELETE"],
                                                 source="ui.js", source_type="javascript")
        self.graph = ObservationGraph()
        self.auth = AuthContextStore.from_config({"actors": {
            "A": {"token_env": "AUTH_A"}, "B": {"token_env": "AUTH_B"},
        }}, {"AUTH_A": "alpha", "AUTH_B": "beta"})
        self.executor = ExperimentExecutor(
            base_url=self.base, platform="lab", target="workflow-fixture", lab=True,
            catalog=self.catalog, graph=self.graph, auth=self.auth, allow_writes=True,
        )
        self.ledger = WorkflowLedger(self.auth.actors())

    def execute_record(self, action, intention):
        known = set(self.graph.resources)
        if action == "cleanup":
            self.ledger.authorize_cleanup(intention, self.catalog, self.graph)
        result = self.executor.execute(intention, legitimate_workflow=action != "cleanup")
        return self.ledger.record(action=action, result=result, catalog=self.catalog,
                                  graph=self.graph, known_handles_before=known)

    def test_typed_create_relationship_and_same_actor_cleanup(self):
        template_result = self.executor.execute({"endpoint": self.templates["id"], "method": "GET",
            "actor": "A", "bindings": []}, legitimate_workflow=True)
        self.ledger.record(action="experiment", result=template_result, catalog=self.catalog,
                           graph=self.graph, known_handles_before=set())
        template_ref = next(handle for handle, row in self.graph.resources.items()
                            if row["field"] == "templateCode")
        create = {"endpoint": self.collection["id"], "method": "POST", "actor": "A", "bindings": [
            binding("json", "templateCode", ref=template_ref),
            binding("json", "quantity", literal="1", value_type="integer"),
        ]}
        write = self.execute_record("experiment", create)
        self.assertEqual(self.fixture.last_quantity_type, int)
        self.assertEqual(write["status"], "resource_observed")
        resource_ref = next(handle for handle in write["created_resources"]
                            if self.graph.resource(handle)["field"] == "resourceId")
        resource = self.graph.resource(resource_ref)
        self.assertEqual(resource["ownership"], "unknown")
        self.assertEqual(resource["created_by"][0]["actor"], "A")
        cleanup = {"endpoint": self.cleanup_endpoint["id"], "method": "DELETE", "actor": "A",
                   "bindings": [binding("path", "resourceId", ref=resource_ref)]}
        wrong_actor = {**cleanup, "actor": "B"}
        with self.assertRaisesRegex(ValueError, "same identity"):
            self.ledger.authorize_cleanup(wrong_actor, self.catalog, self.graph)
        cleanup_row = self.execute_record("cleanup", cleanup)
        self.assertEqual(cleanup_row["outcome"], "pending_verification")
        self.assertEqual(len(self.ledger.outstanding()), 1)

    def test_write_is_rejected_without_explicit_authorization(self):
        read_only = ExperimentExecutor(
            base_url=self.base, platform="lab", target="workflow-fixture", lab=True,
            catalog=self.catalog, graph=self.graph, auth=self.auth, allow_writes=False,
        )
        intention = {"endpoint": self.collection["id"], "method": "POST", "actor": "A",
                     "bindings": [binding("json", "templateCode", literal="TPL", value_type="string"),
                                  binding("json", "quantity", literal="1", value_type="integer")]}
        with self.assertRaisesRegex(ValueError, "explicit self-owned write authorization"):
            read_only.prepare(intention)


class BootstrapResearchFixture:
    def __init__(self, vulnerable: bool, async_cleanup_reads: int = 0):
        fixture = self
        self.vulnerable = vulnerable
        self.resources = {"A": [], "B": []}
        self.async_cleanup_reads = async_cleanup_reads
        self.pending_cleanup = {}
        self.request_count = 0

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer alpha": "A", "Bearer beta": "B"}.get(self.headers.get("Authorization"))

            def do_GET(self):
                fixture.request_count += 1
                if self.path == "/":
                    return self.reply(200, '<script src="/assets/client.js"></script>', "text/html")
                if self.path == "/assets/client.js":
                    return self.reply(200,
                        'const p="api/",r={PRODUCTS:"products",LIST:"resources",CREATE:"resources",'
                        'DETAIL:"resources/<resourceId>",CLEAN:"resources/return"};'
                        'function* a(){const u=p+r.PRODUCTS;fetch(u,{method:"GET"})}'
                        'function* b(){const u=p+r.LIST;fetch(u,{method:"GET"})}'
                        'function* c(){const u=p+r.CREATE;fetch(u,{method:"POST",body:JSON.stringify('
                        '{product_id:x,quantity:1})})}'
                        'function* d(){const u=p+r.DETAIL;fetch(u,{method:"GET"})}'
                        'function* e(){const u=p+r.CLEAN;fetch(u+"?resource_id="+x,{method:"POST"})}',
                        "application/javascript")
                actor = self.actor()
                if self.path == "/api/products" and actor:
                    return self.reply(200, {"products": [{"id": "PROD-1", "name": "ordinary item"}]})
                if self.path == "/api/resources" and actor:
                    return self.reply(200, {"resources": fixture.resources[actor]})
                if self.path.startswith("/api/resources/") and actor:
                    resource_id = self.path.rsplit("/", 1)[-1]
                    pending = fixture.pending_cleanup.get((actor, resource_id))
                    if pending is not None:
                        if pending > 0:
                            fixture.pending_cleanup[(actor, resource_id)] = pending - 1
                        else:
                            fixture.resources[actor] = [row for row in fixture.resources[actor]
                                                        if row["resourceId"] != resource_id]
                            del fixture.pending_cleanup[(actor, resource_id)]
                    row = next((item for rows in fixture.resources.values() for item in rows
                                if item["resourceId"] == resource_id), None)
                    if row is None:
                        return self.reply(404, {"error": "missing"})
                    if not fixture.vulnerable and row["actor"] != actor:
                        return self.reply(404, {"error": "missing"})
                    return self.reply(200, {"resource": row})
                return self.reply(404, {"error": "missing"})

            def do_POST(self):
                fixture.request_count += 1
                actor = self.actor()
                if self.path == "/api/resources" and actor:
                    body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                    row = {"resourceId": f"OBJ-{actor}-{len(fixture.resources[actor]) + 1}",
                           "actor": actor, "product_id": body.get("product_id"),
                           "memo": f"private-{actor}"}
                    fixture.resources[actor].append(row)
                    return self.reply(201, {"message": "created"})
                if self.path.startswith("/api/resources/return?") and actor:
                    from urllib.parse import parse_qs, urlsplit
                    resource_id = parse_qs(urlsplit(self.path).query).get("resource_id", [""])[0]
                    before = len(fixture.resources[actor])
                    if fixture.async_cleanup_reads:
                        fixture.pending_cleanup[(actor, resource_id)] = fixture.async_cleanup_reads
                    else:
                        fixture.resources[actor] = [row for row in fixture.resources[actor]
                                                    if row["resourceId"] != resource_id]
                    return self.reply(202 if fixture.async_cleanup_reads or
                                      len(fixture.resources[actor]) < before else 404,
                                      {"removed": len(fixture.resources[actor]) < before,
                                       "accepted": bool(fixture.async_cleanup_reads)})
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


class EndToEndBootstrapTests(unittest.TestCase):
    def run_fixture(self, vulnerable: bool, planner=None, async_cleanup_reads: int = 0,
                    cleanup_budget: int = 3):
        fixture = BootstrapResearchFixture(vulnerable, async_cleanup_reads=async_cleanup_reads)
        base = fixture.start()
        self.addCleanup(fixture.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        with patch.object(core, "ROOT", root), patch.dict(os.environ, {
                "BOOT_AUTH_A": "alpha", "BOOT_AUTH_B": "beta"}, clear=False):
            target = root / "platforms/lab/workflow-e2e"
            target.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({
                "base_url": base, "lab": True, "research_mode": "generalized",
                "entrypoints": ["/"], "autonomous_workflow_bootstrap": True,
                "allow_self_owned_writes": True, "workflow_cleanup_budget": cleanup_budget,
                "access_intents": [{"path_template": "/api/resources/{resourceId}",
                                    "intent": "owner_only", "source": "fixture policy",
                                    "evidence_kind": "fixture_oracle"}],
                "actors": {"A": {"token_env": "BOOT_AUTH_A"},
                           "B": {"token_env": "BOOT_AUTH_B"}},
            }))
            record_scope("lab", "workflow-e2e", {"source_kind": "local-lab",
                "retrieval_status": "recorded", "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            state = run_web_research("lab", "workflow-e2e", max_experiments=14,
                                     planner=planner or DeterministicResearchPlanner(), validate=True)
            persisted = (target / "research/web_research.json").read_text()
        self.assertNotIn("alpha", persisted)
        self.assertNotIn("beta", persisted)
        return state, fixture

    def test_resources_are_bootstrapped_researched_validated_and_cleaned(self):
        state, fixture = self.run_fixture(True)
        self.assertTrue(state["workflow_ledger"]["bootstrap_complete"])
        self.assertEqual(state["metrics"]["resources_created"], 2)
        self.assertEqual(state["metrics"]["independently_validated_root_causes"], 1)
        self.assertEqual(state["metrics"]["independently_verified_root_causes"], 0)
        self.assertEqual(state["metrics"]["successful_cleanup_actions"], 2)
        self.assertEqual(state["metrics"]["outstanding_cleanup_obligations"], 0)
        self.assertEqual(fixture.resources, {"A": [], "B": []})

    def test_secure_twin_has_no_false_confirmation_and_is_cleaned(self):
        state, fixture = self.run_fixture(False)
        self.assertEqual(state["metrics"]["independently_verified_root_causes"], 0)
        self.assertIsNone(state["metrics"]["false_confirmations"])
        self.assertEqual(state["metrics"]["successful_cleanup_actions"], 2)
        self.assertEqual(fixture.resources, {"A": [], "B": []})

    def test_planner_crash_after_write_persists_and_runs_deterministic_compensation(self):
        class CrashAfterWrite:
            decision_source = "scripted"

            def __init__(self):
                self.delegate = DeterministicResearchPlanner()
                self.invocations = []

            def decide(self, context):
                created = context.get("workflow_state", {}).get("created_resources_by_actor", {})
                if any(created.values()):
                    raise RuntimeError("simulated planner crash after committed write")
                return self.delegate.decide(context)

        state, fixture = self.run_fixture(True, planner=CrashAfterWrite())

        self.assertEqual(state["interruption"]["type"], "RuntimeError")
        self.assertTrue((state.get("workflow_recovery") or {}).get("unresolved") == [])
        self.assertEqual(state["metrics"]["successful_cleanup_actions"], 1)
        self.assertEqual(fixture.resources, {"A": [], "B": []})

    def test_invalid_planner_output_after_write_runs_deterministic_compensation(self):
        class InvalidAfterWrite:
            decision_source = "scripted"

            def __init__(self):
                self.delegate = DeterministicResearchPlanner()
                self.invocations = []

            def decide(self, context):
                created = context.get("workflow_state", {}).get("created_resources_by_actor", {})
                if any(created.values()):
                    return {"action": "stop", "hypothesis": "short", "reason": "",
                            "expected_invariant": "", "negative_control": "",
                            "experiment": {"endpoint": "", "method": "", "actor": "",
                                           "bindings": []},
                            "candidate": {"decision_id": "", "resource_ref": "",
                                          "owner_actor": "", "reader_actor": "", "claim": ""}}
                return self.delegate.decide(context)

        state, fixture = self.run_fixture(True, planner=InvalidAfterWrite())

        self.assertEqual(state["interruption"]["type"], "ValueError")
        self.assertEqual(state["workflow_recovery"]["unresolved"], [])
        self.assertEqual(state["metrics"]["successful_cleanup_actions"], 1)
        self.assertEqual(fixture.resources, {"A": [], "B": []})

    def test_async_cleanup_retries_readback_without_replaying_mutation(self):
        state, fixture = self.run_fixture(
            True, async_cleanup_reads=1, cleanup_budget=6)

        self.assertEqual(state["metrics"]["successful_cleanup_actions"], 2)
        self.assertEqual(state["metrics"]["cleanup_actions"], 2)
        self.assertEqual(state["metrics"]["outstanding_cleanup_obligations"], 0)
        self.assertEqual(fixture.resources, {"A": [], "B": []})


if __name__ == "__main__":
    unittest.main()
