"""Exercise the model decision protocol against withheld loopback behavior."""
import json
import os
import subprocess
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
from bbintel.model_investigator import _classify, _request_for, run_model_lab
from bbintel.report import list_findings
from bbintel.scope import record_scope


class ObservationDrivenPlanner:
    """Test double; represents decisions, never claimed as a real model run."""
    def __init__(self):
        self.invocations = []
        self.contexts = []

    def decide(self, context):
        self.contexts.append(context)
        self.invocations.append({"status": "scripted_test_double", "prompt_bytes": len(json.dumps(context))})
        recent = context["recent_experiments"]
        ident = context["resources"]["A"][0]["id"]
        if not recent:
            endpoint, hypothesis = context["endpoints"][0]["id"], "The first declared route may expose another actor's object."
        elif recent[-1]["observation"]["status"] == 404 and len(context["endpoints"]) > 1:
            untried = [x["id"] for x in context["endpoints"]
                       if x["id"] not in {y["experiment"]["endpoint"] for y in recent}]
            if not untried:
                return self._stop()
            endpoint, hypothesis = untried[0], "The first route denied access; check another declared representation."
        else:
            return self._stop()
        return {"action": "experiment", "hypothesis": hypothesis,
                "reason": "Use the last HTTP outcome and compare another self-owned identity.",
                "expected_invariant": "B cannot read A's private object through this route.",
                "negative_control": "B can read B's own object, while anonymous cannot read A's.",
                "experiment": {"endpoint": endpoint, "method": "GET", "actor": "B",
                               "resource_id": ident, "params": {}}}

    @staticmethod
    def _stop():
        return {"action": "stop", "hypothesis": "The observed route outcomes have been recorded for validation.",
                "reason": "No additional distinct experiment is needed for this fixture.",
                "expected_invariant": "", "negative_control": "",
                "experiment": {"endpoint": "", "method": "", "actor": "", "resource_id": "", "params": {}}}


class ModelLoopTests(unittest.TestCase):
    def test_authenticated_shared_response_is_not_a_candidate(self):
        request = {"method": "GET", "actor": "B", "resource_id": "owned-a",
                   "access_intent": "authenticated_shared"}
        observation = {"status": 200, "fields": {"owner_id": 1}}
        resources = {"A": [{"id": "owned-a", "owner_id": 1}],
                     "B": [{"id": "owned-b", "owner_id": 2}]}
        self.assertEqual(_classify(request, observation, resources)[0], "inconclusive")
        request["access_intent"] = "unknown"
        self.assertEqual(_classify(request, observation, resources)[0], "inconclusive")

    def test_equivalent_budget_baseline_distinguishes_secure_and_pivot_target(self):
        result = subprocess.run([sys.executable, str(ROOT / "tools/eval_model_loop_blind.py"),
                                 "--mode", "baseline", "--budget", "8"], cwd=ROOT,
                                capture_output=True, text=True, timeout=15, check=True)
        secure, vulnerable = json.loads(result.stdout)["scenarios"]
        self.assertEqual((secure["verified_root_causes"], secure["false_confirmations"]), (0, 0))
        self.assertEqual(vulnerable["verified_root_causes"], 1)
        self.assertEqual(vulnerable["verified_directional_records"], 2)
        self.assertEqual(vulnerable["model_invocations"], 0)
        self.assertEqual([x["status"] for x in vulnerable["actual_experiments"]],
                         [404, 404, 200, 200])

    def test_codex_adapter_receives_compact_observation_feedback(self):
        from subprocess import CompletedProcess
        from bbintel.agent_runner import CodexPlanner
        seen = []
        answer = {"action": "experiment", "hypothesis": "The alternate route may expose another actor's object.",
                  "reason": "Prior detail request returned 404.",
                  "expected_invariant": "B cannot read A's object.",
                  "negative_control": "B can read its own object.",
                  "experiment": {"endpoint": "second", "method": "GET", "actor": "B",
                                 "resource_id": "a1", "params": {}}}
        def fake_run(cmd, **kwargs):
            seen.append(kwargs["input"])
            Path(cmd[cmd.index("--output-last-message") + 1]).write_text(json.dumps(answer))
            return CompletedProcess(cmd, 0, '{"type":"turn.completed","usage":{"input_tokens":314,"output_tokens":25}}', "")
        context = {"endpoints": [{"id": "first", "path_template": "/api/first/{id}", "methods": ["GET"]},
                                  {"id": "second", "path_template": "/api/second/{id}", "methods": ["GET"]}],
                   "resources": {"A": [{"id": "a1", "owner_id": 1}], "B": [{"id": "b1", "owner_id": 2}]},
                   "recent_experiments": [{"experiment": {"endpoint": "first"},
                                           "observation": {"status": 404, "response_sha256": "abc"},
                                           "classification": "dead_end"}],
                   "attempted": [], "candidate_count": 0, "probes_remaining": 3}
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner.subprocess.run", side_effect=fake_run):
            planner = CodexPlanner()
            self.assertEqual(planner.decide(context), answer)
            self.assertIn('"status":404', seen[0])
            self.assertIn('"response_sha256":"abc"', seen[0])
            self.assertEqual(planner.invocations[0]["usage"]["input_tokens"], 314)
            self.assertLess(planner.invocations[0]["prompt_bytes"], 3000)

    def test_codex_adapter_rejects_tool_use_before_accepting_decision(self):
        from subprocess import CompletedProcess
        from bbintel.agent_runner import CodexPlanner
        def fake_run(cmd, **_kwargs):
            Path(cmd[cmd.index("--output-last-message") + 1]).write_text('{"action":"stop"}')
            return CompletedProcess(cmd, 0,
                '{"type":"item.started","item":{"type":"command_execution"}}', "")
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner.subprocess.run", side_effect=fake_run):
            planner = CodexPlanner()
            with self.assertRaisesRegex(RuntimeError, "tool call"):
                planner.decide({"endpoints": [], "resources": {}, "recent_experiments": []})
            self.assertEqual(planner.invocations[0]["status"], "rejected_tool_use")

    def test_rejects_unobserved_and_undeclared_requests(self):
        endpoints = [{"id": "detail", "path_template": "/api/objects/{id}",
                      "methods": ["GET"], "parameters": [], "access_intent": "owner_only"}]
        resources = {"A": [{"id": "known", "owner_id": 1}], "B": [{"id": "other", "owner_id": 2}]}
        valid = {"endpoint": "detail", "method": "GET", "actor": "B", "resource_id": "known", "params": {}}
        self.assertEqual(_request_for(valid, endpoints, resources, set())["path"], "/api/objects/known")
        for bad in ({**valid, "endpoint": "other"}, {**valid, "resource_id": "unknown"},
                    {**valid, "method": "DELETE"}, {**valid, "params": {"escape": "1"}},
                    {**valid, "actor": "C"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                _request_for(bad, endpoints, resources, set())
        self.assertEqual(_request_for({**valid, "actor": "anonymous"}, endpoints, resources, set())["actor"],
                         "anonymous")
        with self.assertRaises(ValueError):
            _request_for({**valid, "method": "POST", "actor": "anonymous"},
                         [{**endpoints[0], "methods": ["GET", "POST"]}], resources, set())
        parameterized = [{**endpoints[0], "parameters": ["view"]}]
        self.assertEqual(_request_for({**valid, "params": {"view": "compact&private"}},
                                      parameterized, resources, set())["path"],
                         "/api/objects/known?view=compact%26private")

    def test_negative_result_drives_distinct_route_and_gate_controls(self):
        ids = ("own-a", "own-b")
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass
            def do_GET(self):
                actor = {"Bearer token-a": 1, "Bearer token-b": 2}.get(self.headers.get("Authorization"))
                if self.path == "/api/objects" and actor:
                    return self.reply(200, {"data": [{"id": ids[actor - 1], "owner_id": actor}]})
                route, ident = self.path.rsplit("/", 1)
                if ident not in ids or not actor:
                    return self.reply(401 if not actor else 404, {"error": "missing"})
                owner = ids.index(ident) + 1
                if route == "/api/objects" and owner != actor:
                    return self.reply(404, {"error": "missing"})
                if route in ("/api/objects", "/api/exports"):
                    return self.reply(200, {"id": ident, "owner_id": owner, "amount": 40 + owner})
                return self.reply(404, {"error": "missing"})
            def reply(self, status, obj):
                raw = json.dumps(obj).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)), \
                 patch.dict(os.environ, {"MODEL_A": "token-a", "MODEL_B": "token-b"}):
                target = Path(tmp) / "platforms/lab/pivot-lab"
                target.mkdir(parents=True)
                (target / "target.json").write_text(json.dumps({
                    "base_url": f"http://127.0.0.1:{server.server_port}", "lab": True,
                    "discovery_path": "/api/objects", "detail_path_template": "/api/objects/{id}",
                    "research_endpoints": [
                        {"id": "detail", "path_template": "/api/objects/{id}", "methods": ["GET"],
                         "access_intent": "owner_only"},
                        {"id": "export", "path_template": "/api/exports/{id}", "methods": ["GET"],
                         "access_intent": "owner_only"}],
                    "actors": {"A": {"token_env": "MODEL_A"}, "B": {"token_env": "MODEL_B"}}}))
                record_scope("lab", "pivot-lab", {"source_kind": "local-lab", "retrieval_status": "recorded",
                    "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
                planner = ObservationDrivenPlanner()
                state = run_model_lab("pivot-lab", max_probes=4, planner=planner, validate=True)
                self.assertEqual([x["experiment"]["endpoint"] for x in state["decisions"] if x["action"] == "experiment"],
                                 ["detail", "export"])
                self.assertEqual(planner.contexts[1]["recent_experiments"][-1]["observation"]["status"], 404)
                self.assertEqual(len(state["hypothesis_revisions"]), 1)
                self.assertEqual(len(state["candidates"]), 1)
                self.assertEqual(sum(x["confirmed"] for x in state["validation_results"].values()), 1)
                self.assertEqual(len(list_findings("lab", "pivot-lab")), 1)
                self.assertNotIn("token-a", json.dumps(state))
                self.assertNotIn("token-b", json.dumps(state))
                run_id = next(iter(state["validation_results"].values()))["runs"][0]
                (target / "runs" / run_id / "results.jsonl").write_text("tampered\n")
                refreshed = run_model_lab("pivot-lab", max_probes=2, planner=planner, validate=True)
                self.assertTrue(any(x.get("invalidated") for x in refreshed["validation_results"].values()))
                self.assertFalse(any(x.get("confirmed") for x in refreshed["validation_results"].values()))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
