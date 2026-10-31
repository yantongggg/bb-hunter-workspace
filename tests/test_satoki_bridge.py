"""SATOKI2 bridge contracts, isolation, and real loopback execution tests."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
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
    PlannerUnavailable,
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


def plan_state(revision: int = 1, active_path: str = "path-a") -> dict:
    return {
        "revision": revision,
        "active_path": active_path,
        "queued_paths": [
            {"id": "path-a", "lane": "exploit", "status": "active",
             "summary": "primary bounded path", "prerequisites": []},
            {"id": "path-b", "lane": "explore", "status": "queued",
             "summary": "preserved competing path",
             "prerequisites": ["negative evidence on path-a"]},
        ],
        "decision_basis": "bounded allocation across two competing paths",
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
                "usage": {"input_tokens": 10, "output_tokens": 5},
                "plan_state": plan_state(self.calls)}


class InjectedCrash(BaseException):
    pass


class CrashAt:
    def __init__(self, point):
        self.point = point
        self.triggered = False

    def __call__(self, point):
        if point == self.point and not self.triggered:
            self.triggered = True
            raise InjectedCrash(point)


class StatefulFixture:
    def __init__(self):
        self.write_count = 0
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                if self.headers.get("Authorization") != "Bearer token-a":
                    return self.reply(401, {"error": "auth"})
                fixture.write_count += 1
                return self.reply(201, {"actionId": f"A-{fixture.write_count}",
                                        "status": "created"})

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


class OneDecisionPlanner:
    def __init__(self, item):
        self.item = item
        self.used = False

    def decide(self, _state):
        if self.used:
            return {"schema": PLANNER_RESPONSE_SCHEMA, "satoki2_commit": SATOKI_COMMIT,
                    "action": "stop", "proposal": None, "reason": "done",
                    "usage": {"input_tokens": 3, "output_tokens": 2},
                    "plan_state": plan_state(2)}
        self.used = True
        return {"schema": PLANNER_RESPONSE_SCHEMA, "satoki2_commit": SATOKI_COMMIT,
                "action": "experiment", "proposal": self.item, "reason": "one bounded action",
                "usage": {"input_tokens": 10, "output_tokens": 5},
                "plan_state": plan_state()}


class FailingProviderPlanner:
    def __init__(self):
        self.calls = 0
        self.last_failure = {
            "error_class": "transport_failure", "exit_code": 1,
            "retry_eligible": True, "recovery": "diagnostic_retry",
            "duration_ms": 25, "stdout_bytes": 10, "stderr_bytes": 20,
            "output_produced": False, "answer_parsed": False,
            "usage_known": False, "canceled": False, "model": "synthetic",
            "adapter_version": "fixture/v1", "correlation_id": "safe-failure-id",
        }

    def decide(self, _state):
        self.calls += 1
        raise PlannerUnavailable("private-provider-secret")


class ContractTests(unittest.TestCase):
    def test_phase21_preflight_gate_rejects_partial_or_tool_using_samples(self):
        from eval_satoki_phase21 import SATOKI_COMMIT, valid_preflight
        sample = {
            "schema": "satoki2.bb.codex-preflight.v1", "ready": True,
            "model": "model-a", "satoki2_commit": SATOKI_COMMIT,
            "attempts_required": 1,
            "codex_version": {"exit_code": 0}, "login_status": {"exit_code": 0},
            "direct": [{"status": "ok", "exit_code": 0, "tool_calls": 0,
                        "model": "model-a"}],
            "satoki2": [{"status": "ok"}],
        }
        self.assertTrue(valid_preflight(sample, "model-a"))
        self.assertFalse(valid_preflight({**sample, "satoki2": []}, "model-a"))
        unsafe = json.loads(json.dumps(sample))
        unsafe["direct"][0]["tool_calls"] = 1
        self.assertFalse(valid_preflight(unsafe, "model-a"))

    def test_read_recheck_is_scoped_to_persisted_state_epoch(self):
        catalog = SurfaceCatalog()
        endpoint = catalog.add(
            "/api/state", methods=["GET", "POST"], source="test",
            source_type="fixture", confidence="observed")
        auth = AuthContextStore.from_config(
            {"actors": {"A": {"token_env": "ACTOR_A"},
                        "B": {"token_env": "ACTOR_B"}}},
            {"ACTOR_A": "token-a", "ACTOR_B": "token-b"})
        executor = ExperimentExecutor(
            base_url="http://127.0.0.1:1", platform="lab", target="fixture",
            lab=True, catalog=catalog, graph=ObservationGraph(), auth=auth,
            allow_writes=True)
        read = {"endpoint": endpoint["id"], "method": "GET", "actor": "A",
                "bindings": []}
        first = executor.prepare(read)
        executor.attempted.add(first["key"])
        with self.assertRaisesRegex(ValueError, "Repeated experiment"):
            executor.prepare(read)
        executor.state_epoch += 1
        second = executor.prepare(read)
        self.assertNotEqual(first["key"], second["key"])
        write = {**read, "method": "POST"}
        write_key = executor.prepare(write)["key"]
        executor.state_epoch += 1
        self.assertNotEqual(write_key, executor.prepare(write)["key"])

    def test_proposal_is_strict_and_keeps_provenance(self):
        valid = proposal("EXP-1", "ep-detail", "A")
        self.assertEqual(validate_proposal(valid)["provenance"], "INFERRED")
        with self.assertRaises(BridgeContractError):
            validate_proposal({**valid, "unexpected": True})
        with self.assertRaises(BridgeContractError):
            validate_proposal({**valid, "provenance": "PROVEN"})
        with self.assertRaises(BridgeContractError):
            validate_proposal({**valid, "method": "G\rET"})

    def test_nested_credential_like_context_is_rejected(self):
        fixture = ResourceFixture()
        fixture.start()
        try:
            _, collection, _, _, graph, executor = ClosedLoopTests.resource_components(
                fixture.base_url)
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(BridgeContractError):
                    ResearchBridge(
                        planner=OneDecisionPlanner(proposal("EXP-SAFE", collection["id"], "A")),
                        executor=executor,
                        validator=IndependentComparisonValidator(executor, graph),
                        mission_id="MISSION-1", platform="lab", target="bridge-fixture",
                        scope_ref="sha256:fixture-scope", satoki2_commit=SATOKI_COMMIT,
                        bb_hunter_commit=BB_COMMIT, state_path=Path(tmp) / "session.json",
                        budget=BridgeBudget(requests=2, time_seconds=10, tokens=100),
                        planner_context={"nested": {"client-secret-value": "redacted"}},
                    )
        finally:
            fixture.stop()

    def test_public_token_accounting_metadata_is_not_treated_as_a_credential(self):
        fixture = ResourceFixture()
        fixture.start()
        try:
            _, collection, _, _, graph, executor = ClosedLoopTests.resource_components(
                fixture.base_url)
            with tempfile.TemporaryDirectory() as tmp:
                bridge = ResearchBridge(
                    planner=OneDecisionPlanner(proposal("EXP-METADATA", collection["id"], "A")),
                    executor=executor,
                    validator=IndependentComparisonValidator(executor, graph),
                    mission_id="MISSION-1", platform="lab", target="bridge-fixture",
                    scope_ref="sha256:fixture-scope", satoki2_commit=SATOKI_COMMIT,
                    bb_hunter_commit=BB_COMMIT, state_path=Path(tmp) / "session.json",
                    budget=BridgeBudget(requests=2, time_seconds=10, tokens=100),
                    knowledge_context={"estimated_token_overhead": 719,
                                       "usage": {"input_tokens": 10, "output_tokens": 2}},
                )
                self.assertEqual(bridge._planner_state()["context_kb"][
                    "estimated_token_overhead"], 719)
        finally:
            fixture.stop()

    def test_stdio_adapter_pins_commit_and_strips_bb_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "planner.py"
            script.write_text(
                "import json, os, sys\n"
                "request=json.load(sys.stdin)\n"
                "assert 'BB_SECRET' not in os.environ\n"
                "print(json.dumps({'schema':'satoki2.bb.planner-response.v2',"
                "'satoki2_commit':request['satoki2_commit'],"
                "'action':'stop','proposal':None,'reason':'done',"
                "'usage':{'input_tokens':1,'output_tokens':1},"
                "'plan_state':{'revision':1,'active_path':'',"
                "'queued_paths':[],'decision_basis':'done'}}))\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "planner.py"], check=True)
            subprocess.run(
                ["git", "-C", str(root), "-c", "user.name=Bridge Test",
                 "-c", "user.email=bridge-test@example.invalid", "commit", "-qm", "fixture"],
                check=True)
            commit = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
                text=True, capture_output=True).stdout.strip()
            with patch.dict(os.environ, {"BB_SECRET": "do-not-send"}):
                adapter = StdioSatokiPlanner(
                    [sys.executable, str(script)], satoki2_commit=commit,
                    cwd=root, blocked_environment={"BB_SECRET"},
                    blocked_values={"do-not-send"},
                )
                result = adapter.decide({"safe": True})
            self.assertEqual(result["action"], "stop")
            self.assertEqual(adapter.attestation["checkout_commit"], commit)
            self.assertRegex(adapter.attestation["command_sha256"], r"^[a-f0-9]{64}$")

    def test_stdio_adapter_preserves_sanitized_provider_failure_class(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "planner.py"
            script.write_text(
                "import sys\n"
                "print('HTTP status 429: rate limit; private-detail', file=sys.stderr)\n"
                "raise SystemExit(1)\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "planner.py"], check=True)
            subprocess.run(
                ["git", "-C", str(root), "-c", "user.name=Bridge Test",
                 "-c", "user.email=bridge-test@example.invalid", "commit", "-qm", "fixture"],
                check=True)
            commit = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
                text=True, capture_output=True).stdout.strip()
            adapter = StdioSatokiPlanner(
                [sys.executable, str(script)], satoki2_commit=commit, cwd=root)
            with self.assertRaisesRegex(
                    Exception, r"SATOKI2 planner failed \(rate_limited; correlation_id=") as raised:
                adapter.decide({"remaining_budget": {"time_seconds": 5}})
            self.assertNotIn("private-detail", str(raised.exception))
            self.assertEqual(adapter.last_failure["error_class"], "rate_limited")
            self.assertTrue(adapter.last_failure["retry_eligible"])
            self.assertEqual(adapter.last_failure["recovery"], "diagnostic_retry")

    def test_stdio_adapter_accepts_only_structured_safe_child_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "planner.py"
            record = {
                "schema": "satoki2.bb.provider-failure.v1",
                "error_class": "internal_tool_failure", "exit_code": 1,
                "retry_eligible": False, "recovery": "operator_action",
                "duration_ms": 12, "stdout_bytes": 100, "stderr_bytes": 0,
                "output_produced": False, "answer_parsed": False,
                "usage_known": False, "canceled": False, "model": "synthetic",
                "adapter_version": "satoki2-codex-cli/v2",
                "correlation_id": "safe-correlation",
            }
            script.write_text(
                "import json, sys\n"
                f"print(json.dumps({record!r}), file=sys.stderr)\n"
                "raise SystemExit(1)\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "planner.py"], check=True)
            subprocess.run(
                ["git", "-C", str(root), "-c", "user.name=Bridge Test",
                 "-c", "user.email=bridge-test@example.invalid", "commit", "-qm", "fixture"],
                check=True)
            commit = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
                text=True, capture_output=True).stdout.strip()
            adapter = StdioSatokiPlanner(
                [sys.executable, str(script)], satoki2_commit=commit, cwd=root)
            with self.assertRaisesRegex(Exception, "safe-correlation"):
                adapter.decide({"remaining_budget": {"time_seconds": 5}})
            self.assertEqual(adapter.last_failure["error_class"], "internal_tool_failure")
            self.assertEqual(adapter.last_failure["correlation_id"], "safe-correlation")

    def test_stdio_adapter_timeout_terminates_process_tree_and_is_typed(self):
        if os.name != "posix":
            self.skipTest("process-group fixture is POSIX-specific")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "planner.py"
            script.write_text(
                "import subprocess, time\n"
                "subprocess.Popen(['sleep', '60'])\n"
                "time.sleep(60)\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "planner.py"], check=True)
            subprocess.run(
                ["git", "-C", str(root), "-c", "user.name=Bridge Test",
                 "-c", "user.email=bridge-test@example.invalid", "commit", "-qm", "fixture"],
                check=True)
            commit = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
                text=True, capture_output=True).stdout.strip()
            adapter = StdioSatokiPlanner(
                [sys.executable, str(script)], satoki2_commit=commit, cwd=root, timeout=1)
            started = time.monotonic()
            with self.assertRaisesRegex(Exception, "TimeoutExpired"):
                adapter.decide({"remaining_budget": {"time_seconds": 1}})
            self.assertLess(time.monotonic() - started, 4)
            self.assertEqual(adapter.last_failure["error_class"], "timeout")
            self.assertTrue(adapter.last_failure["canceled"])

    def test_stdio_adapter_rejects_mismatched_or_dirty_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "planner.py"
            script.write_text("print('{}')\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "planner.py"], check=True)
            subprocess.run(
                ["git", "-C", str(root), "-c", "user.name=Bridge Test",
                 "-c", "user.email=bridge-test@example.invalid", "commit", "-qm", "fixture"],
                check=True)
            commit = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
                text=True, capture_output=True).stdout.strip()
            with self.assertRaises(ValueError):
                StdioSatokiPlanner([sys.executable, str(script)],
                                   satoki2_commit="0" * 40, cwd=root)
            script.write_text("print('{\"changed\":true}')\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                StdioSatokiPlanner([sys.executable, str(script)],
                                   satoki2_commit=commit, cwd=root)


class ClosedLoopTests(unittest.TestCase):
    @staticmethod
    def resource_components(base_url):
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
            base_url=base_url, platform="lab", target="bridge-fixture",
            lab=True, catalog=catalog, graph=graph, auth=auth)
        return catalog, collection, detail, auth, graph, executor

    @staticmethod
    def bridge(planner, executor, graph, state_path, *, crash_injector=None,
               cleanup_handler=None, budget=None, knowledge_context=None):
        return ResearchBridge(
            planner=planner, executor=executor,
            validator=IndependentComparisonValidator(executor, graph),
            mission_id="MISSION-1", platform="lab", target="bridge-fixture",
            scope_ref="sha256:fixture-scope", satoki2_commit=SATOKI_COMMIT,
            bb_hunter_commit=BB_COMMIT, state_path=state_path,
            budget=budget or BridgeBudget(
                requests=20, time_seconds=60, tokens=10000),
            crash_injector=crash_injector, cleanup_handler=cleanup_handler,
            knowledge_context=knowledge_context,
        )

    def test_context_kb_is_delivered_and_pinned_across_resume(self):
        fixture = ResourceFixture()
        fixture.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                _, collection, _, _, graph, executor = self.resource_components(
                    fixture.base_url)
                kb = {"schema": "context.v1", "retrieval_ids": ["TECH-GENERIC"]}
                bridge = self.bridge(
                    OneDecisionPlanner(proposal("EXP-KB", collection["id"], "A")),
                    executor, graph, Path(tmp) / "session.json", knowledge_context=kb)
                self.assertEqual(bridge._planner_state()["context_kb"], kb)
                bridge._save()
                _, _, _, _, graph2, executor2 = self.resource_components(fixture.base_url)
                with self.assertRaises(BridgeContractError):
                    self.bridge(OneDecisionPlanner(None), executor2, graph2,
                                Path(tmp) / "session.json",
                                knowledge_context={"schema": "different"})
        finally:
            fixture.stop()

    def test_provider_failure_checkpoint_is_sanitized_and_resume_does_not_replay(self):
        fixture = ResourceFixture()
        fixture.start()
        try:
            _, _, _, _, graph, executor = self.resource_components(fixture.base_url)
            planner = FailingProviderPlanner()
            with tempfile.TemporaryDirectory() as tmp:
                state_path = Path(tmp) / "session.json"
                bridge = ResearchBridge(
                    planner=planner, executor=executor,
                    validator=IndependentComparisonValidator(executor, graph),
                    mission_id="MISSION-1", platform="lab", target="bridge-fixture",
                    scope_ref="sha256:fixture-scope", satoki2_commit=SATOKI_COMMIT,
                    bb_hunter_commit=BB_COMMIT, state_path=state_path,
                    budget=BridgeBudget(requests=2, time_seconds=10, tokens=100))
                state = bridge.run(max_steps=1)
                encoded = state_path.read_text()
                self.assertNotIn("private-provider-secret", encoded)
                self.assertEqual(state["provider_failures"][0]["error_class"],
                                 "transport_failure")
                self.assertFalse(state["provider_failures"][0]["usage_known"])
                self.assertEqual(state["token_count"], 0)
                self.assertIsNotNone(state["planner_call_inflight"])
                resumed = bridge.run(max_steps=1, resume=True)
                self.assertEqual(planner.calls, 1)
                self.assertIn("manual recovery", resumed["stop_reason"])
        finally:
            fixture.stop()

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

    def test_graph_executor_and_cumulative_budgets_restore_after_crash(self):
        fixture = ResourceFixture()
        fixture.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                state_path = root / "session.json"
                with patch.object(core, "ROOT", root):
                    record_scope("lab", "bridge-fixture", {
                        "source_kind": "local-lab", "retrieval_status": "recorded",
                        "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
                        "raw_excerpt": "127.0.0.1 local authorized fixture",
                    })
                    _, collection, _, _, graph, executor = self.resource_components(
                        fixture.base_url)
                    item = proposal("EXP-RESTORE", collection["id"], "A", requests=1)
                    crash = CrashAt("before_session_checkpoint")
                    first = self.bridge(
                        OneDecisionPlanner(item), executor, graph, state_path,
                        crash_injector=crash)
                    time.sleep(1.05)
                    with self.assertRaises(InjectedCrash):
                        first.run(max_steps=1)

                    _, _, _, _, restored_graph, restored_executor = (
                        self.resource_components(fixture.base_url))
                    second = self.bridge(
                        OneDecisionPlanner(item), restored_executor, restored_graph,
                        state_path)
                    values = [restored_graph.resolve(handle)
                              for handle in restored_graph.resources]
                    self.assertIn("R-A-742", values)
                    self.assertEqual(second.state["request_count"], 1)
                    self.assertEqual(restored_executor.request_count, 1)
                    self.assertEqual(len(restored_executor.attempted), 1)
                    self.assertEqual(second.state["token_count"], 15)
                    self.assertEqual(second.state["planner_plan"]["revision"], 1)
                    self.assertEqual(len(second.state["planner_plan"]["queued_paths"]), 2)
                    self.assertGreaterEqual(second.state["elapsed_seconds"], 1)
                    before = second._remaining()
                    second.run(max_steps=1, resume=True)
                    self.assertEqual(second.state["request_count"], 1)
                    self.assertLess(second._remaining()["tokens"], before["tokens"])
        finally:
            fixture.stop()

    def test_token_reserve_prevents_resume_overrun(self):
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
                    _, collection, _, _, graph, executor = self.resource_components(
                        fixture.base_url)
                    item = proposal("EXP-TOKEN-RESERVE", collection["id"], "A",
                                    requests=1)
                    bridge = self.bridge(
                        OneDecisionPlanner(item), executor, graph,
                        root / "session.json",
                        budget=BridgeBudget(requests=10, time_seconds=60, tokens=20))
                    state = bridge.run(max_steps=3)
                    self.assertEqual(state["status"], "budget_exhausted")
                    self.assertEqual(state["token_count"], 15)
                    self.assertEqual(state["planner_calls"], 1)
                    self.assertEqual(state["max_planner_call_tokens"], 15)
        finally:
            fixture.stop()

    def test_write_crash_never_replays_and_preserves_cleanup(self):
        fixture = StatefulFixture()
        fixture.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                state_path = root / "session.json"
                with patch.object(core, "ROOT", root):
                    record_scope("lab", "bridge-fixture", {
                        "source_kind": "local-lab", "retrieval_status": "recorded",
                        "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
                        "raw_excerpt": "127.0.0.1 local authorized fixture",
                    })

                    def components():
                        catalog = SurfaceCatalog()
                        endpoint = catalog.add(
                            "/api/actions", methods=["POST"], source="test",
                            source_type="fixture", confidence="observed",
                            body_fields=["note"])
                        auth = AuthContextStore.from_config(
                            {"actors": {"A": {"token_env": "ACTOR_A"},
                                        "B": {"token_env": "ACTOR_B"}}},
                            {"ACTOR_A": "token-a", "ACTOR_B": "token-b"})
                        graph = ObservationGraph()
                        executor = ExperimentExecutor(
                            base_url=fixture.base_url, platform="lab",
                            target="bridge-fixture", lab=True, catalog=catalog,
                            graph=graph, auth=auth, allow_writes=True)
                        return endpoint, graph, executor

                    endpoint, graph, executor = components()
                    item = proposal("EXP-WRITE-CRASH", endpoint["id"], "A", requests=1)
                    item["method"] = "POST"
                    item["parameter_bindings"] = [{
                        "location": "json", "name": "note", "value_ref": "",
                        "literal": "bounded", "value_type": "string"}]
                    item["cleanup"] = {
                        "required": True, "steps": ["remove created action"],
                        "verification": "authenticated read reports absence"}
                    crash = CrashAt("after_http_before_journal")
                    first = self.bridge(
                        OneDecisionPlanner(item), executor, graph, state_path,
                        crash_injector=crash,
                        cleanup_handler=lambda *_: {
                            "status": "verified", "verified": True})
                    with self.assertRaises(InjectedCrash):
                        first.run(max_steps=1)
                    self.assertEqual(fixture.write_count, 1)

                    _, restored_graph, restored_executor = components()
                    second = self.bridge(
                        OneDecisionPlanner(item), restored_executor, restored_graph,
                        state_path,
                        cleanup_handler=lambda *_: {
                            "status": "verified", "verified": True})
                    recovered = second.state["experiments"]["EXP-WRITE-CRASH"]["result"]
                    self.assertEqual(
                        recovered["recoverable_failure"]["classification"],
                        "ambiguous_state_change_after_crash")
                    self.assertTrue(second.state["cleanup_outstanding"])
                    self.assertEqual(second.state["request_count"], 1)
                    second.run(max_steps=2, resume=True)
                    self.assertEqual(second.state["status"], "paused")
                    self.assertEqual(fixture.write_count, 1)
                    second.resolve_cleanup(
                        "EXP-WRITE-CRASH", status="verified_after_reconciliation",
                        verified=True)
                    self.assertFalse(second.state["cleanup_outstanding"])
                    self.assertFalse(second.journal.unresolved())
                    self.assertTrue(second.state["experiments"][
                        "EXP-WRITE-CRASH"]["result"]["cleanup"]["verified"])
        finally:
            fixture.stop()

    def test_write_crash_before_send_is_not_replayed_or_counted_as_sent(self):
        fixture = StatefulFixture()
        fixture.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                state_path = root / "session.json"
                with patch.object(core, "ROOT", root):
                    record_scope("lab", "bridge-fixture", {
                        "source_kind": "local-lab", "retrieval_status": "recorded",
                        "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
                        "raw_excerpt": "127.0.0.1 local authorized fixture",
                    })

                    def components():
                        catalog = SurfaceCatalog()
                        endpoint = catalog.add(
                            "/api/actions", methods=["POST"], source="test",
                            source_type="fixture", confidence="observed",
                            body_fields=["note"])
                        auth = AuthContextStore.from_config(
                            {"actors": {"A": {"token_env": "ACTOR_A"},
                                        "B": {"token_env": "ACTOR_B"}}},
                            {"ACTOR_A": "token-a", "ACTOR_B": "token-b"})
                        graph = ObservationGraph()
                        executor = ExperimentExecutor(
                            base_url=fixture.base_url, platform="lab",
                            target="bridge-fixture", lab=True, catalog=catalog,
                            graph=graph, auth=auth, allow_writes=True)
                        return endpoint, graph, executor

                    endpoint, graph, executor = components()
                    item = proposal("EXP-BEFORE-SEND", endpoint["id"], "A", requests=1)
                    item["method"] = "POST"
                    item["parameter_bindings"] = [{
                        "location": "json", "name": "note", "value_ref": "",
                        "literal": "bounded", "value_type": "string"}]
                    item["cleanup"] = {
                        "required": True, "steps": ["reconcile action absence"],
                        "verification": "host confirms no action exists"}
                    first = self.bridge(
                        OneDecisionPlanner(item), executor, graph, state_path,
                        crash_injector=CrashAt("after_request_reserved"),
                        cleanup_handler=lambda *_: {"status": "verified", "verified": True})
                    with self.assertRaises(InjectedCrash):
                        first.run(max_steps=1)
                    self.assertEqual(fixture.write_count, 0)

                    _, graph2, executor2 = components()
                    second = self.bridge(
                        OneDecisionPlanner(item), executor2, graph2, state_path,
                        cleanup_handler=lambda *_: {"status": "verified", "verified": True})
                    self.assertEqual(second.state["request_count"], 1)
                    self.assertEqual(second.state["status"], "paused")
                    second.run(max_steps=2, resume=True)
                    self.assertEqual(fixture.write_count, 0)
                    self.assertTrue(second.state["cleanup_outstanding"])
        finally:
            fixture.stop()

    def test_interrupted_validation_is_preserved_without_false_confirmation(self):
        fixture = ResourceFixture()
        fixture.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                state_path = root / "session.json"
                with patch.object(core, "ROOT", root):
                    record_scope("lab", "bridge-fixture", {
                        "source_kind": "local-lab", "retrieval_status": "recorded",
                        "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
                        "raw_excerpt": "127.0.0.1 local authorized fixture",
                    })
                    _, collection, detail, _, graph, executor = (
                        self.resource_components(fixture.base_url))
                    crash = CrashAt("before_independent_validation")
                    first = self.bridge(
                        SequentialPlanner(collection["id"], detail["id"]),
                        executor, graph, state_path, crash_injector=crash)
                    with self.assertRaises(InjectedCrash):
                        first.run(max_steps=5)
                    self.assertEqual(first.state["request_count"], 3)

                    _, collection2, detail2, _, restored_graph, restored_executor = (
                        self.resource_components(fixture.base_url))
                    second = self.bridge(
                        SequentialPlanner(collection2["id"], detail2["id"]),
                        restored_executor, restored_graph, state_path)
                    self.assertIn(
                        "EXP-CROSS-READ", second.state["incomplete_validation"])
                    self.assertEqual(second.state["status"], "paused")
                    recovered = second.state["experiments"]["EXP-CROSS-READ"]["result"]
                    self.assertFalse(
                        recovered["independent_validation"]["independently_validated"])
                    self.assertNotEqual(
                        recovered["independent_validation"].get("status"), "confirmed")
                    self.assertEqual(second.state["request_count"], 3)
        finally:
            fixture.stop()


if __name__ == "__main__":
    unittest.main()
