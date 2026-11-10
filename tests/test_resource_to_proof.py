"""End-to-end resource-to-proof gates using previously unseen API shapes."""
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
from bbintel.evidence_gap import build_evidence_gap_frontier
from bbintel.experiment import ExperimentExecutor
from bbintel.generic_validation import IndependentComparisonValidator
from bbintel.observations import ObservationGraph
from bbintel.scope import record_scope
from bbintel.surface import SurfaceCatalog
from bbintel.web_research import run_web_research


def reference(name: str, value_ref: str) -> dict[str, str]:
    return {"location": "path", "name": name, "value_ref": value_ref,
            "literal": "", "value_type": "reference"}


class ResourceHandoffPlanner:
    """Deterministic planner double for the real research-loop handoff contract."""
    decision_source = "scripted"

    def __init__(self) -> None:
        self.calls = 0
        self.contexts = []

    @staticmethod
    def empty_experiment():
        return {"endpoint": "", "method": "", "actor": "", "bindings": []}

    @staticmethod
    def empty_candidate():
        return {"decision_id": "", "resource_ref": "", "owner_actor": "",
                "reader_actor": "", "claim": ""}

    def decide(self, context):
        self.calls += 1
        self.contexts.append(context)
        endpoints = {row["path_template"]: row for row in context["endpoints"]}
        base = {
            "hypothesis": "An opaque actor-associated archive reference may cross an owner boundary",
            "reason": "Resolve the next material actor/resource uncertainty",
            "expected_invariant": "An archive is readable only by its associated test identity",
            "negative_control": "The reader's own analogous archive remains readable and distinct",
        }
        if self.calls <= 2:
            return {**base, "action": "experiment", "candidate": self.empty_candidate(),
                    "experiment": {"endpoint": endpoints["/gateway/archives"]["id"],
                                   "method": "GET", "actor": "A" if self.calls == 1 else "B",
                                   "bindings": []}}
        resources = context["observation_graph"]["resources"]
        owner_ref = next(row["handle"] for row in resources
                         if row["field"] == "fingerprint" and row["associated_actors"] == ["A"])
        if self.calls == 3:
            return {**base, "action": "experiment", "candidate": self.empty_candidate(),
                    "experiment": {"endpoint": endpoints[
                        "/gateway/archives/{archiveFingerprint}"]["id"],
                        "method": "GET", "actor": "B",
                        "bindings": [reference("archiveFingerprint", owner_ref)]}}
        if self.calls == 4:
            return {**base, "action": "submit_candidate", "experiment": self.empty_experiment(),
                    "candidate": {"decision_id": "D-003", "resource_ref": owner_ref,
                                  "owner_actor": "A", "reader_actor": "B",
                                  "claim": "The alternate identity reproduced the owner archive effect"}}
        return {**base, "action": "stop", "experiment": self.empty_experiment(),
                "candidate": self.empty_candidate()}


class ArchiveFixture:
    def __init__(self, *, vulnerable: bool = True) -> None:
        fixture = self
        self.vulnerable = vulnerable
        self.mutations = 0
        self.records = {
            "A": {"fingerprint": "AF-A-91Q7", "classification": "owner-a", "label": "alpha"},
            "B": {"fingerprint": "AF-B-28Z4", "classification": "owner-b", "label": "beta"},
        }

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer phase53-a": "A", "Bearer phase53-b": "B"}.get(
                    self.headers.get("Authorization"))

            def send(self, status: int, body: dict) -> None:
                data = json.dumps(body, sort_keys=True).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                actor = self.actor()
                if not actor:
                    self.send(401, {"error": "login required"})
                    return
                path = self.path.split("?", 1)[0]
                if path == "/gateway/archives":
                    self.send(200, {"data": {"edges": [{"node": {
                        **fixture.records[actor],
                        "accessToken": "response-secret-" + actor,
                    }}], "pageInfo": {"continuationCursor": "CURSOR-" + actor}}})
                    return
                prefix = "/gateway/archives/"
                if path.startswith(prefix):
                    fingerprint = path[len(prefix):]
                    owner = next((name for name, row in fixture.records.items()
                                  if row["fingerprint"] == fingerprint), None)
                    if owner is None:
                        self.send(404, {"error": "missing"})
                    elif owner != actor and not fixture.vulnerable:
                        self.send(403, {"error": "forbidden"})
                    else:
                        self.send(200, {"archive": fixture.records[owner],
                                        "authoritative": True})
                    return
                self.send(404, {"error": "route"})

            def do_PATCH(self):
                actor = self.actor()
                path = self.path.split("?", 1)[0]
                fingerprint = path.rsplit("/", 1)[-1]
                owner = next((name for name, row in fixture.records.items()
                              if row["fingerprint"] == fingerprint), None)
                if not actor or owner != actor:
                    self.send(403, {"error": "forbidden"})
                    return
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}")
                fixture.mutations += 1
                fixture.records[owner]["label"] = str(body.get("label"))
                self.send(200, {"archive": fixture.records[owner], "authoritative": True})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self) -> str:
        self.thread.start()
        return f"http://127.0.0.1:{self.server.server_port}"

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


class ResourceToProofTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root_patch = patch.object(core, "ROOT", Path(self.temp.name))
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)
        (Path(self.temp.name) / "platforms/lab/phase53-fresh").mkdir(parents=True)
        record_scope("lab", "phase53-fresh", {
            "source_kind": "local-lab", "retrieval_status": "recorded",
            "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
        })
        self.fixture = ArchiveFixture(vulnerable=True)
        base_url = self.fixture.start()
        self.addCleanup(self.fixture.stop)
        self.catalog = SurfaceCatalog()
        self.collection = self.catalog.add(
            "/gateway/archives?continuationCursor=", methods=["GET"],
            source="fresh client", source_type="javascript", confidence="observed")
        self.detail = self.catalog.add(
            "/gateway/archives/{archiveFingerprint}", methods=["GET", "PATCH"],
            body_fields=["label"], source="fresh client", source_type="javascript")
        self.catalog.classify_access_intent(
            self.detail["path_template"], intent="owner_only", source="localhost fixture policy",
            evidence_kind="fixture_oracle", lab=True)
        self.graph = ObservationGraph()
        self.auth = AuthContextStore.from_config({"actors": {
            "A": {"token_env": "PHASE53_A"}, "B": {"token_env": "PHASE53_B"},
        }}, {"PHASE53_A": "phase53-a", "PHASE53_B": "phase53-b"})
        self.executor = ExperimentExecutor(
            base_url=base_url, platform="lab", target="phase53-fresh", lab=True,
            catalog=self.catalog, graph=self.graph, auth=self.auth, allow_writes=True)

    def experiment(self, endpoint: dict, actor: str, bindings=None, method="GET"):
        return {"endpoint": endpoint["id"], "method": method, "actor": actor,
                "bindings": bindings or []}

    def test_complete_resource_to_independent_proof_chain(self):
        # Surface discovery -> response shape -> extraction and binding.
        first = self.executor.execute(self.experiment(self.collection, "A"),
                                      legitimate_workflow=True)
        second = self.executor.execute(self.experiment(self.collection, "B"),
                                       legitimate_workflow=True)
        a_ref = next(ref for ref in first["observation"]["resource_handles"]
                     if self.graph.resource(ref)["field"] == "fingerprint")
        b_ref = next(ref for ref in second["observation"]["resource_handles"]
                     if self.graph.resource(ref)["field"] == "fingerprint")
        self.assertEqual(self.graph.resource(a_ref)["binding_hints"],
                         [{"name": "archiveFingerprint", "location": "path"}])
        self.assertEqual(self.graph.resolve(a_ref), "AF-A-91Q7")
        cursor_ref = next(ref for ref in first["observation"]["resource_handles"]
                          if self.graph.resource(ref)["field"] == "continuationCursor")
        self.assertEqual(self.graph.resource(cursor_ref)["binding_hints"],
                         [{"name": "continuationCursor", "location": "query"}])

        # Planner context contains the opaque ref and binding evidence, never values/secrets.
        context = {
            "identities": self.auth.public_context(),
            "endpoints": self.catalog.prompt_view(),
            "observation_graph": self.graph.prompt_view(),
            "attempted_experiments": [], "recent_decisions": [],
        }
        serialized = json.dumps(context, sort_keys=True)
        for private in ("phase53-a", "phase53-b", "response-secret-A",
                        "response-secret-B", "AF-A-91Q7", "AF-B-28Z4"):
            self.assertNotIn(private, serialized)
        opportunities = build_evidence_gap_frontier(context)["ranked_catalog_opportunities"]
        self.assertTrue(any(row["endpoint"] == self.detail["id"] and
                            row["actor"] == "B" and row["resource_refs"] == [a_ref]
                            for row in opportunities))

        # A model-shaped proposal uses only the opaque handle; the executor resolves it.
        proposal = self.experiment(self.detail, "B",
                                   [reference("archiveFingerprint", a_ref)])
        prepared = self.executor.prepare(proposal)
        self.assertEqual(prepared["path"], "/gateway/archives/AF-A-91Q7")
        observed = self.executor.execute_prepared(prepared, legitimate_workflow=False)
        self.assertEqual(observed["observation"]["status"], 200)

        # Independent proof supplies owner repeat, counterpart, public, and reproduction.
        proof = IndependentComparisonValidator(self.executor, self.graph).validate(
            {"resource_ref": a_ref, "owner_actor": "A", "reader_actor": "B"}, proposal)
        self.assertTrue(proof["independently_validated"], proof)
        self.assertTrue(proof["checks"]["non_status_effect"])
        self.assertTrue(proof["checks"]["separate_reproduction"])
        self.assertEqual(proof["counterpart_ref"], b_ref)
        self.assertFalse(proof["verified"])

    def test_real_research_loop_preserves_resource_handoff_to_validation(self):
        target = Path(self.temp.name) / "platforms/lab/phase53-fresh"
        surface = target / "fresh-openapi.json"
        surface.write_text(json.dumps({"openapi": "3.1.0", "paths": {
            "/gateway/archives": {"get": {}},
            "/gateway/archives/{archiveFingerprint}": {"get": {"parameters": [
                {"in": "path", "name": "archiveFingerprint", "required": True}
            ]}},
        }}))
        (target / "target.json").write_text(json.dumps({
            "base_url": f"http://127.0.0.1:{self.fixture.server.server_port}",
            "lab": True, "research_profile": "isolated_lab", "entrypoints": ["/"],
            "actors": {
                "A": {"auth": {"kind": "bearer", "env": "PHASE53_A"}},
                "B": {"auth": {"kind": "bearer", "env": "PHASE53_B"}},
            },
            "access_intents": [{
                "path_template": "/gateway/archives/{archiveFingerprint}",
                "intent": "owner_only", "source": "localhost fixture policy",
                "evidence_kind": "fixture_oracle",
            }],
        }))
        planner = ResourceHandoffPlanner()
        with patch.dict(os.environ, {"PHASE53_A": "phase53-a", "PHASE53_B": "phase53-b"}):
            state = run_web_research(
                "lab", "phase53-fresh", max_experiments=3, planner=planner,
                surface_files=[surface], collaboration=False)
        self.assertEqual(state["metrics"]["actual_http_experiments"], 3)
        self.assertEqual(state["metrics"]["independently_validated_root_causes"], 1)
        self.assertTrue(state["validations"][0]["independently_validated"])
        third = state["decisions"][2]
        self.assertEqual(third["experiment"]["method"], "GET")
        self.assertEqual(third["experiment"]["bindings"][0]["name"], "archiveFingerprint")
        serialized_contexts = json.dumps(planner.contexts)
        self.assertNotIn("phase53-a", serialized_contexts)
        self.assertNotIn("response-secret-A", serialized_contexts)

    def test_secure_twin_is_not_falsely_validated(self):
        self.fixture.vulnerable = False
        first = self.executor.execute(self.experiment(self.collection, "A"),
                                      legitimate_workflow=True)
        self.executor.execute(self.experiment(self.collection, "B"),
                              legitimate_workflow=True)
        a_ref = next(ref for ref in first["observation"]["resource_handles"]
                     if self.graph.resource(ref)["field"] == "fingerprint")
        proposal = self.experiment(self.detail, "B",
                                   [reference("archiveFingerprint", a_ref)])
        observed = self.executor.execute(proposal, legitimate_workflow=False)
        self.assertEqual(observed["observation"]["status"], 403)
        proof = IndependentComparisonValidator(self.executor, self.graph).validate(
            {"resource_ref": a_ref, "owner_actor": "A", "reader_actor": "B"}, proposal)
        self.assertFalse(proof["independently_validated"])
        self.assertEqual(proof["verdict"], "inconclusive")

    def test_secret_slots_are_rejected_and_exact_mutation_is_not_replayed(self):
        self.assertIsNone(self.catalog.add(
            "/gateway/private/{accessToken}", methods=["GET"], source="bad",
            source_type="javascript"))
        first = self.executor.execute(self.experiment(self.collection, "A"),
                                      legitimate_workflow=True)
        a_ref = next(ref for ref in first["observation"]["resource_handles"]
                     if self.graph.resource(ref)["field"] == "fingerprint")
        mutation = self.experiment(self.detail, "A", [
            reference("archiveFingerprint", a_ref),
            {"location": "json", "name": "label", "value_ref": "",
             "literal": "updated-once", "value_type": "string"},
        ], method="PATCH")
        self.executor.execute(mutation, legitimate_workflow=True)
        with self.assertRaisesRegex(ValueError, "Repeated state-changing"):
            self.executor.execute(mutation, legitimate_workflow=True)
        self.assertEqual(self.fixture.mutations, 1)

    def test_unbound_opaque_scalar_remains_non_executable(self):
        graph = ObservationGraph()
        profile = graph.observe(
            actor="A", endpoint_id="ep-unrelated", method="GET", path="/gateway/misc",
            status=200, response_text='{"randomFingerprint":"DO-NOT-BIND"}',
            request_key="negative", legitimate_workflow=True,
            identifier_hints=self.catalog.binding_hints())
        self.assertEqual(profile["resource_handles"], [])


if __name__ == "__main__":
    unittest.main()
