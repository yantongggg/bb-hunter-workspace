"""Exercise the model decision protocol against withheld loopback behavior."""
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
from bbintel.agent_runner import _normalize_decision, decision_schema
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
    def test_every_schema_object_is_strict_and_fully_required(self):
        def visit(node):
            if not isinstance(node, dict):
                return
            if node.get("type") == "object":
                self.assertIsInstance(node.get("properties"), dict)
                self.assertEqual(set(node["required"]), set(node["properties"]))
                self.assertIs(node.get("additionalProperties"), False)
                for child in node["properties"].values():
                    visit(child)
            if node.get("type") == "array":
                visit(node["items"])
        schema = decision_schema()
        visit(schema)
        self.assertEqual(schema["properties"]["experiment"]["properties"]["params"]["type"], "array")

    def test_decoded_parameter_pairs_reach_scoped_request_builder(self):
        answer = {"action": "experiment", "hypothesis": "Test the declared resource representation.",
                  "reason": "The previous response was a denial.",
                  "expected_invariant": "B cannot read A's private object.",
                  "negative_control": "B can read its own object.",
                  "experiment": {"endpoint": "detail", "method": "GET", "actor": "B",
                                 "resource_id": "known", "params": [{"name": "view", "value": "compact&private"}]}}
        decoded = _normalize_decision(answer)
        endpoints = [{"id": "detail", "path_template": "/api/objects/{id}",
                      "methods": ["GET"], "parameters": ["view"], "access_intent": "owner_only"}]
        resources = {"A": [{"id": "known", "owner_id": 1}], "B": [{"id": "other", "owner_id": 2}]}
        self.assertEqual(_request_for(decoded["experiment"], endpoints, resources, set())["path"],
                         "/api/objects/known?view=compact%26private")
        for pairs in ([{"name": "undeclared", "value": "x"}],
                      [{"name": "view", "value": "x"}, {"name": "view", "value": "y"}]):
            changed = {**answer, "experiment": {**answer["experiment"], "params": pairs}}
            if pairs[0]["name"] == "undeclared":
                with self.assertRaises(ValueError):
                    _request_for(_normalize_decision(changed)["experiment"], endpoints, resources, set())
            else:
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    _normalize_decision(changed)
        changed = {**answer, "experiment": {**answer["experiment"], "endpoint": "undeclared"}}
        with self.assertRaises(ValueError):
            _request_for(_normalize_decision(changed)["experiment"], endpoints, resources, set())

    def test_stop_and_empty_params_normalize(self):
        answer = {"action": "stop", "hypothesis": "Observed paths are exhausted.",
                  "reason": "No allowed requests remain.", "expected_invariant": "", "negative_control": "",
                  "experiment": {"endpoint": "", "method": "", "actor": "", "resource_id": "", "params": []}}
        self.assertEqual(_normalize_decision(answer)["experiment"]["params"], {})
        self.assertEqual(_normalize_decision({**answer, "action": "experiment"})["experiment"]["params"], {})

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
                                 "resource_id": "a1", "params": [{"name": "view", "value": "compact"}]}}
        def fake_run(cmd, **kwargs):
            seen.append(kwargs["input"])
            self.assertEqual(json.loads(Path(cmd[cmd.index("--output-schema") + 1]).read_text()),
                             decision_schema())
            Path(cmd[cmd.index("--output-last-message") + 1]).write_text(json.dumps(answer))
            return CompletedProcess(cmd, 0, '{"type":"turn.completed","usage":{"input_tokens":314,"output_tokens":25}}', "")
        context = {"endpoints": [{"id": "first", "path_template": "/api/first/{id}", "methods": ["GET"]},
                                  {"id": "second", "path_template": "/api/second/{id}", "methods": ["GET"],
                                   "parameters": ["view"], "access_intent": "owner_only"}],
                   "resources": {"A": [{"id": "a1", "owner_id": 1}], "B": [{"id": "b1", "owner_id": 2}]},
                   "recent_experiments": [{"experiment": {"endpoint": "first"},
                                           "observation": {"status": 404, "response_sha256": "abc"},
                                           "classification": "dead_end"}],
                   "attempted": [], "candidate_count": 0, "probes_remaining": 3}
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=fake_run):
            planner = CodexPlanner()
            decoded = planner.decide(context)
            self.assertEqual(decoded["experiment"]["params"], {"view": "compact"})
            self.assertEqual(_request_for(decoded["experiment"], context["endpoints"],
                                          context["resources"], set())["path"],
                             "/api/second/a1?view=compact")
            self.assertIn('"status":404', seen[0])
            self.assertIn('"response_sha256":"abc"', seen[0])
            self.assertEqual(planner.invocations[0]["usage"]["input_tokens"], 314)
            self.assertLess(planner.invocations[0]["prompt_bytes"], 3000)

    def test_schema_rejection_is_diagnostic_and_invalid_output_fails_closed(self):
        from subprocess import CompletedProcess
        from bbintel.agent_runner import CodexInvocationError, CodexPlanner
        secret = "private-schema-provider-detail"
        bad_schema = "Invalid schema for response_format: " + secret
        def rejected(cmd, **_kwargs):
            return CompletedProcess(cmd, 1, "", bad_schema)
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=rejected):
            planner = CodexPlanner()
            with self.assertRaises(CodexInvocationError) as raised:
                planner.decide({"recent_experiments": []})
            self.assertEqual(raised.exception.failure.error_class, "schema_failure")
            self.assertNotIn(secret, str(raised.exception))
            self.assertEqual(planner.invocations[0]["error_class"], "schema_failure")
            self.assertNotIn("diagnostic", planner.invocations[0])
        with self.assertRaises(ValueError):
            _normalize_decision({"action": "stop", "experiment": {"params": []}})

    def test_codex_failure_is_classified_without_persisting_provider_text(self):
        from subprocess import CompletedProcess
        from bbintel.agent_runner import CodexInvocationError, CodexPlanner, classify_codex_failure
        secret = "private-provider-detail"
        failure = classify_codex_failure("", "HTTP status 429: rate limit")
        self.assertEqual((failure.error_class, failure.retry_eligible, failure.recovery),
                         ("rate_limited", True, "diagnostic_retry"))
        self.assertEqual(classify_codex_failure(
            '{"type":"error","message":"opaque failure"}', "").error_class,
            "process_exit_unknown")
        self.assertEqual(classify_codex_failure(
            "", "bb-hunter-bridge: codex cli used its own tool instead of ARTEX tools").error_class,
            "internal_tool_failure")
        self.assertEqual(classify_codex_failure(
            "", "bb-hunter-bridge: codex cli denied the request").error_class,
            "policy_denied")

        def rejected(cmd, **_kwargs):
            return CompletedProcess(cmd, 1,
                '{"type":"turn.completed","usage":{"input_tokens":17,"output_tokens":3}}',
                f"connection reset: {secret}")

        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=rejected):
            planner = CodexPlanner()
            with self.assertRaises(CodexInvocationError) as raised:
                planner.decide({"recent_experiments": []})
        self.assertNotIn(secret, str(raised.exception))
        self.assertEqual(planner.invocations[0]["error_class"], "transport_failure")
        self.assertTrue(planner.invocations[0]["retry_eligible"])
        self.assertEqual(planner.invocations[0]["recovery"], "diagnostic_retry")
        self.assertTrue(planner.invocations[0]["usage_known"])
        self.assertEqual(planner.invocations[0]["usage"]["input_tokens"], 17)
        self.assertRegex(planner.invocations[0]["correlation_id"], r"^[0-9a-f-]{36}$")
        self.assertFalse(planner.invocations[0]["output_produced"])
        self.assertFalse(planner.invocations[0]["answer_parsed"])
        self.assertNotIn("diagnostic", planner.invocations[0])

    def test_preflight_command_metadata_never_persists_raw_output(self):
        from subprocess import CompletedProcess
        from codex_cli_preflight import command_status
        secret = "private-command-output"
        with patch("codex_cli_preflight.subprocess.run", return_value=CompletedProcess(
                ["codex"], 1, "", "connection reset " + secret)):
            status = command_status(["codex"], kind="login")
        self.assertEqual(status["error_class"], "transport_failure")
        self.assertNotIn(secret, json.dumps(status))

        with patch("codex_cli_preflight.subprocess.run", return_value=CompletedProcess(
                ["codex"], 0, "codex-cli 1.2.3 " + secret, "")):
            status = command_status(["codex"], kind="version")
        self.assertEqual(status["version"], "1.2.3")
        self.assertNotIn(secret, json.dumps(status))

    def test_codex_process_tree_cancellation_is_bounded(self):
        if os.name != "posix":
            self.skipTest("process-group fixture is POSIX-specific")
        from bbintel.agent_runner import _run_codex_command
        command = [sys.executable, "-c",
                   "import subprocess,time; subprocess.Popen(['sleep','60']); time.sleep(60)"]
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            _run_codex_command(command, input="", env=dict(os.environ), timeout=0.1)
        self.assertLess(time.monotonic() - started, 3)

    def test_codex_timeout_and_invalid_output_have_complete_safe_metadata(self):
        from subprocess import CompletedProcess
        from bbintel.agent_runner import CodexInvocationError, CodexPlanner
        timeout = subprocess.TimeoutExpired(["codex"], 1, output="", stderr="private-timeout")
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=timeout):
            planner = CodexPlanner()
            with self.assertRaises(CodexInvocationError) as raised:
                planner.decide({"recent_experiments": []})
        self.assertEqual(raised.exception.failure.error_class, "timeout")
        self.assertNotIn("private-timeout", str(raised.exception))
        self.assertTrue(planner.invocations[0]["canceled"])

        def invalid(cmd, **_kwargs):
            Path(cmd[cmd.index("--output-last-message") + 1]).write_text(
                "private-invalid-answer")
            return CompletedProcess(cmd, 0, '{"type":"turn.started"}', "")
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=invalid):
            planner = CodexPlanner()
            with self.assertRaises(CodexInvocationError) as raised:
                planner.decide({"recent_experiments": []})
        metric = planner.invocations[0]
        self.assertEqual(raised.exception.failure.error_class, "schema_failure")
        self.assertNotIn("private-invalid-answer", str(raised.exception))
        self.assertTrue(metric["output_produced"])
        self.assertFalse(metric["answer_parsed"])
        self.assertFalse(metric["usage_known"])

    def test_codex_success_without_usage_is_explicit(self):
        from subprocess import CompletedProcess
        from bbintel.agent_runner import CodexPlanner
        def no_usage(cmd, **_kwargs):
            Path(cmd[cmd.index("--output-last-message") + 1]).write_text(
                '{"owner":"A","reader":"B"}')
            return CompletedProcess(cmd, 0, '{"type":"turn.started"}', "")
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=no_usage):
            planner = CodexPlanner()
            planner.choose([{"owner": "A", "reader": "B"}], [])
        self.assertFalse(planner.invocations[0]["usage_known"])
        self.assertNotIn("usage", planner.invocations[0])

    def test_benchmark_marks_model_schema_failure_invalid(self):
        from eval_model_loop_blind import build_report
        row = {"scenario": "pivot_vulnerable", "mode": "codex", "verified_root_causes": 0,
               "candidates": 0, "requests_total_including_validation": 2, "seconds": 15.0,
               "false_confirmations": 0, "model_invocations": 1, "successful_model_pivots": 0,
               "failed_model_pivots": 0, "autonomous_completion": False,
               "failure": "RuntimeError: Codex planner schema rejected: Invalid schema for response_format"}
        report = build_report([row], 8)
        self.assertFalse(report["summary"]["benchmark_valid"])
        self.assertFalse(report["summary"]["by_mode"]["codex"]["valid"])
        self.assertIsNone(report["summary"]["autonomous_completion_rate"])
        self.assertIn("schema rejected", report["summary"]["failures"][0]["error"])

    def test_planner_failure_cannot_create_confirmed_finding(self):
        from bbintel import lab
        class BrokenPlanner:
            invocations = [{"status": "invalid_schema"}]
            def decide(self, _context):
                raise RuntimeError("Codex planner schema rejected")
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)), \
             patch.dict(os.environ, {"SCHEMA_A": "token-a", "SCHEMA_B": "token-b"}):
            server = lab.LabServer("127.0.0.1", 0)
            server.start()
            try:
                target = Path(tmp) / "platforms/lab/schema-failure"
                target.mkdir(parents=True)
                (target / "target.json").write_text(json.dumps({
                    "base_url": server.base_url, "lab": True,
                    "discovery_path": "/api/orders", "detail_path_template": "/api/orders/{id}",
                    "research_endpoints": [{"id": "detail", "path_template": "/api/orders/{id}",
                                            "methods": ["GET"], "access_intent": "owner_only"}],
                    "actors": {"A": {"token_env": "SCHEMA_A"}, "B": {"token_env": "SCHEMA_B"}}}))
                record_scope("lab", "schema-failure", {"source_kind": "local-lab",
                    "retrieval_status": "recorded", "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
                with self.assertRaisesRegex(RuntimeError, "schema rejected"):
                    run_model_lab("schema-failure", max_probes=8, planner=BrokenPlanner(), validate=True)
                state = json.loads((target / "research/model_investigator.json").read_text())
                self.assertEqual(len(state["observations"]), 2)
                self.assertEqual(state["candidates"], [])
                self.assertEqual(list_findings("lab", "schema-failure"), [])
            finally:
                server.stop()

    def test_codex_adapter_rejects_tool_use_before_accepting_decision(self):
        from subprocess import CompletedProcess
        from bbintel.agent_runner import CodexPlanner
        def fake_run(cmd, **_kwargs):
            Path(cmd[cmd.index("--output-last-message") + 1]).write_text('{"action":"stop"}')
            return CompletedProcess(cmd, 0,
                '{"type":"item.started","item":{"type":"command_execution"}}', "")
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=fake_run):
            planner = CodexPlanner()
            with self.assertRaisesRegex(RuntimeError, "internal tool failure"):
                planner.decide({"endpoints": [], "resources": {}, "recent_experiments": []})
            self.assertEqual(planner.invocations[0]["error_class"], "internal_tool_failure")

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
