"""SATOKI2 bridge contracts, isolation, and real loopback execution tests."""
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
from bbintel.experiment import ExperimentExecutor
from bbintel.generic_validation import IndependentComparisonValidator
from bbintel.observations import ObservationGraph
from bbintel.satoki_bridge import (
    BridgeBudget,
    BridgeContractError,
    PLANNER_RESPONSE_SCHEMA,
    PROPOSAL_SCHEMA,
    ResearchBridge,
    StdioSatokiPlanner,
    validate_proposal,
)
from bbintel.scope import record_scope
from bbintel.surface import SurfaceCatalog

BB_COMMIT = "ee2f7f42c4c336b23dabbf0b45abfb45a0c07079"
SATOKI_COMMIT = "51007eb953cb91ce6ee23c7e44ca75f5d52d94e8"


def proposal(experiment_id: str, endpoint: str, actor: str, *,
             ref: str = "", negative_ref: str = "", requests: int = 7) -> dict:
    bindings = []
    if ref:
        bindings = [{"location": "path", "name": "resourceId", "value_ref": ref,
                     "literal": "", "value_type": "reference"}]
    return {
        "schema": PROPOSAL_SCHEMA,
        "mission_id": "MISSION-1",
        "experiment_id": experiment_id,
        "target": {"platform": "lab", "name": "bridge-fixture"},
        "scope_ref": "sha256:fixture-scope",
        "security_invariant": "An actor must not read another actor's private resource.",
        "hypothesis": "The detail route may omit its ownership check.",
        "provenance": "INFERRED",
        "actor_ref": actor,
        "endpoint_ref": endpoint,
        "method": "GET",
        "resource_ref": ref,
        "parameter_bindings": bindings,
        "expected_observation": "A bounded JSON response or a denial.",
        "negative_control": {
            "description": "The reader's own analogous resource remains accessible.",
            "actor_ref": actor,
            "resource_ref": negative_ref,
        },
        "prerequisites": [],
        "budgets": {"requests": requests, "time_seconds": 30, "tokens": 1000},
        "cleanup": {"required": False, "steps": [], "verification": ""},
    }


class ResourceFixture:
    def __init__(self) -> None:
        rows = {
            "A": {"resourceId": "R-A-742", "privateValue": "alpha-private"},
            "B": {"resourceId": "R-B-913", "privateValue": "beta-private"},
        }

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer token-a": "A", "Bearer token-b": "B"}.get(
                    self.headers.get("Authorization"))

            def do_GET(self):
                actor = self.actor()
                if self.path == "/api/resources":
                    return self.reply(200, {"data": [rows[actor]]} if actor else {"error": "auth"})
                if self.path.startswith("/api/resources/"):
                    if not actor:
                        return self.reply(401, {"error": "auth"})
                    resource_id = self.path.rsplit("/", 1)[-1]
                    row = next((value for value in rows.values()
                                if value["resourceId"] == resource_id), None)
                    return self.reply(200, row) if row else self.reply(404, {"error": "missing"})
                return self.reply(404, {"error": "missing"})

            def reply(self, status, body):
                raw = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.server.server_port}"

    def start(self):
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


class SequentialPlanner:
    """A contract test driver; it is not evidence of SATOKI2 model performance."""

    def __init__(self, collection_id: str, detail_id: str):
        self.collection_id = collection_id
        self.detail_id = detail_id
        self.calls = 0

    def decide(self, state):
        self.calls += 1
        resources = state["observation_graph"]["resources"]
        a_refs = [row["handle"] for row in resources if "A" in row["associated_actors"]
                  and row["field"] == "resourceId"]
        b_refs = [row["handle"] for row in resources if "B" in row["associated_actors"]
                  and row["field"] == "resourceId"]
        if not a_refs:
            action, item, reason = "experiment", proposal(
                "EXP-COLLECT-A", self.collection_id, "A", requests=1), "Collect A's own resources"
        elif not b_refs:
            action, item, reason = "experiment", proposal(
                "EXP-COLLECT-B", self.collection_id, "B", requests=1), "Collect B's own resources"
        elif len(state["recent_results"]) < 3:
            action, item, reason = "experiment", proposal(
                "EXP-CROSS-READ", self.detail_id, "B",
                ref=a_refs[0], negative_ref=b_refs[0]), "Test one actor delta"
        else:
            action, item, reason = "stop", None, "Bounded plan complete"
        return {"schema": PLANNER_RESPONSE_SCHEMA, "satoki2_commit": SATOKI_COMMIT,
                "action": action, "proposal": item, "reason": reason,
                "usage": {"input_tokens": 10, "output_tokens": 5}}


class ContractTests(unittest.TestCase):
    def test_proposal_is_strict_and_keeps_provenance(self):
        valid = proposal("EXP-1", "ep-detail", "A")
        self.assertEqual(validate_proposal(valid)["provenance"], "INFERRED")
        with self.assertRaises(BridgeContractError):
            validate_proposal({**valid, "unexpected": True})
        with self.assertRaises(BridgeContractError):
            validate_proposal({**valid, "provenance": "PROVEN"})
        with self.assertRaises(BridgeContractError):
            validate_proposal({**valid, "method": "G\rET"})

    def test_stdio_adapter_pins_commit_and_strips_bb_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "planner.py"
            script.write_text(
                "import json, os, sys\n"
                "request=json.load(sys.stdin)\n"
                "assert 'BB_SECRET' not in os.environ\n"
                "print(json.dumps({'schema':'satoki2.bb.planner-response.v1',"
                f"'satoki2_commit':'{SATOKI_COMMIT}',"
                "'action':'stop','proposal':None,'reason':'done',"
                "'usage':{'input_tokens':1,'output_tokens':1}}))\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"BB_SECRET": "do-not-send"}):
                adapter = StdioSatokiPlanner(
                    [sys.executable, str(script)], satoki2_commit=SATOKI_COMMIT,
                    cwd=root, blocked_environment={"BB_SECRET"},
                    blocked_values={"do-not-send"},
                )
                result = adapter.decide({"safe": True})
            self.assertEqual(result["action"], "stop")


class ClosedLoopTests(unittest.TestCase):
    def test_real_bounded_http_loop_and_independent_controls(self):
        fixture = ResourceFixture()
        fixture.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                with patch.object(core, "ROOT", root):
                    record_scope("lab", "bridge-fixture", {
                        "source_kind": "local-lab", "retrieval_status": "recorded",
                        "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
                        "raw_excerpt": "127.0.0.1 local authorized fixture",
                    })
                    catalog = SurfaceCatalog()
                    collection = catalog.add(
                        "/api/resources", methods=["GET"], source="test",
                        source_type="fixture", confidence="observed")
                    detail = catalog.add(
                        "/api/resources/{resourceId}", methods=["GET"], source="test",
                        source_type="fixture", confidence="observed")
                    catalog.classify_access_intent(
                        "/api/resources/{resourceId}", intent="owner_only",
                        source="withheld local fixture oracle",
                        evidence_kind="fixture_oracle", lab=True)
                    auth = AuthContextStore.from_config(
                        {"actors": {"A": {"token_env": "ACTOR_A"},
                                    "B": {"token_env": "ACTOR_B"}}},
                        {"ACTOR_A": "token-a", "ACTOR_B": "token-b"})
                    graph = ObservationGraph()
                    executor = ExperimentExecutor(
                        base_url=fixture.base_url, platform="lab",
                        target="bridge-fixture", lab=True, catalog=catalog,
                        graph=graph, auth=auth)
                    planner = SequentialPlanner(collection["id"], detail["id"])
                    bridge = ResearchBridge(
                        planner=planner, executor=executor,
                        validator=IndependentComparisonValidator(executor, graph),
                        mission_id="MISSION-1", platform="lab",
                        target="bridge-fixture", scope_ref="sha256:fixture-scope",
                        satoki2_commit=SATOKI_COMMIT, bb_hunter_commit=BB_COMMIT,
                        state_path=root / "session.json",
                        budget=BridgeBudget(requests=20, time_seconds=60, tokens=10000),
                    )
                    state = bridge.run(max_steps=10)
                    self.assertEqual(state["status"], "stopped", state)
                    self.assertEqual(state["request_count"], 9)
                    result = state["experiments"]["EXP-CROSS-READ"]["result"]
                    self.assertEqual(result["disposition"], "observed")
                    self.assertTrue(result["independent_validation"]["independently_validated"])
                    self.assertFalse(result["independent_validation"]["verified"])
                    self.assertEqual(
                        result["independent_validation"]["canonical_confirmation"]["status"],
                        "required")
                    serialized = (root / "session.json").read_text(encoding="utf-8")
                    self.assertNotIn("token-a", serialized)
                    self.assertNotIn("token-b", serialized)
                    self.assertNotIn("alpha-private", serialized)
                    artifact = root / result["evidence_artifacts"][0]["ref"]
                    self.assertTrue(artifact.is_file())
        finally:
            fixture.stop()

    def test_state_changing_proposal_fails_closed_without_cleanup_handler(self):
        item = proposal("EXP-WRITE", "ep-write", "A")
        item["method"] = "POST"
        item["cleanup"] = {"required": True, "steps": ["delete created fixture"],
                           "verification": "authenticated read returns 404"}
        self.assertEqual(validate_proposal(item)["method"], "POST")


if __name__ == "__main__":
    unittest.main()
