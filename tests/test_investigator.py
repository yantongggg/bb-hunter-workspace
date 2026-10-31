"""Real loopback requests and durable resume for the first investigator slice."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel import core, lab
from bbintel.agent_runner import CodexPlanner
from bbintel.investigator import run_lab
from bbintel.report import list_findings
from bbintel.scope import record_scope


class InvestigatorTests(unittest.TestCase):
    def test_anonymously_public_resource_is_not_confirmed(self):
        original = lab.handle

        def public(method, path, headers, body):
            if method == "GET" and path in {"/api/orders/101", "/api/orders/202"} and not headers.get("Authorization"):
                owner = 1 if path.endswith("101") else 2
                return 200, {"Content-Type": "application/json"}, json.dumps(
                    {"owner_id": owner, "amount": 40}).encode()
            return original(method, path, headers, body)

        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)), \
             patch.object(lab, "handle", public), patch.dict("os.environ", {"INV_A": "token-a", "INV_B": "token-b"}):
            server = lab.LabServer("127.0.0.1", 0)
            server.start()
            try:
                target = Path(tmp) / "platforms/lab/public-shop"
                target.mkdir(parents=True)
                (target / "target.json").write_text(json.dumps({"base_url": server.base_url,
                    "lab": True, "discovery_path": "/api/orders", "detail_path_template": "/api/orders/{id}",
                    "actors": {"A": {"token_env": "INV_A"}, "B": {"token_env": "INV_B"}}}))
                record_scope("lab", "public-shop", {"source_kind": "local-lab", "retrieval_status": "recorded",
                    "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
                result = run_lab("lab", "public-shop", validate=True)
                self.assertEqual(len(result["candidates"]), 2)
                self.assertFalse(any(r["confirmed"] for r in result["validation_results"].values()))
                self.assertTrue(all({f["role"] for f in r["failed_controls"]} == {"public_control"}
                                    for r in result["validation_results"].values()))
                self.assertEqual(list_findings("lab", "public-shop"), [])
            finally:
                server.stop()

    def test_codex_adapter_applies_effort_and_rejects_unobserved_choice(self):
        from subprocess import CompletedProcess
        options = [{"owner": "A", "reader": "B"}, {"owner": "B", "reader": "A"}]
        seen = []

        def fake_run(cmd, **kwargs):
            seen.append((cmd, kwargs["input"]))
            Path(cmd[cmd.index("--output-last-message") + 1]).write_text(json.dumps(options[0]))
            return CompletedProcess(cmd, 0, "", "")

        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"), \
             patch("bbintel.agent_runner._run_codex_command", side_effect=fake_run):
            planner = CodexPlanner()
            self.assertEqual(planner.choose(options, []), options[0])
            self.assertIn('model_reasoning_effort="high"', seen[0][0])
            self.assertEqual(planner.invocations[0]["status"], "ok")

    def test_secure_resource_becomes_dead_end_not_finding(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)):
            original = lab.handle

            def protected(method, path, headers, body):
                token = headers.get("Authorization")
                if method == "GET" and path == "/api/orders/101" and token == "Bearer token-b":
                    return 404, {"Content-Type": "application/json"}, b'{"error":"not_found"}'
                if method == "GET" and path == "/api/orders/202" and token == "Bearer token-a":
                    return 404, {"Content-Type": "application/json"}, b'{"error":"not_found"}'
                return original(method, path, headers, body)

            with patch.object(lab, "handle", protected):
                server = lab.LabServer("127.0.0.1", 0)
                server.start()
                try:
                    target = Path(tmp) / "platforms/lab/secure-shop"
                    target.mkdir(parents=True)
                    (target / "target.json").write_text(json.dumps({"base_url": server.base_url,
                        "lab": True, "discovery_path": "/api/orders",
                        "detail_path_template": "/api/orders/{id}",
                        "actors": {"A": {"token_env": "INV_A"}, "B": {"token_env": "INV_B"}}}))
                    record_scope("lab", "secure-shop", {"source_kind": "local-lab", "retrieval_status": "recorded",
                        "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
                    with patch.dict("os.environ", {"INV_A": "token-a", "INV_B": "token-b"}):
                        result = run_lab("lab", "secure-shop")
                    self.assertEqual(result["candidates"], [])
                    self.assertEqual(len(result["dead_ends"]), 2)
                finally:
                    server.stop()

    def test_observe_cross_actor_then_resume_without_repeat(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)):
            server = lab.LabServer("127.0.0.1", 0)
            server.start()
            try:
                target = Path(tmp) / "platforms/lab/observed-shop"
                target.mkdir(parents=True)
                (target / "target.json").write_text(json.dumps({
                    "base_url": server.base_url, "lab": True,
                    "discovery_path": "/api/orders", "detail_path_template": "/api/orders/{id}",
                    "actors": {"A": {"token_env": "INV_A"}, "B": {"token_env": "INV_B"}}}))
                record_scope("lab", "observed-shop", {"source_kind": "local-lab", "retrieval_status": "recorded",
                    "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
                with patch.dict("os.environ", {"INV_A": "token-a", "INV_B": "token-b"}):
                    first = run_lab("lab", "observed-shop", max_probes=3)
                    self.assertEqual(first["phase"], "paused")
                    self.assertEqual(len(first["observations"]), 3)
                    second = run_lab("lab", "observed-shop", max_probes=8)
                    self.assertEqual(second["phase"], "candidate_review")
                    self.assertTrue(second["candidates"])
                    self.assertTrue((target / "research/model.json").is_file())
                    self.assertTrue(list((target / "research/hypotheses").glob("H-*.json")))
                    self.assertEqual(len(second["attempted"]), len(set(second["attempted"])))
                    third = run_lab("lab", "observed-shop", max_probes=8)
                    self.assertEqual(third["probes_this_invocation"], 0)
                    self.assertEqual(len(third["attempted"]), len(second["attempted"]))
                    self.assertNotIn("token-a", json.dumps(third))
                    self.assertNotIn("token-b", json.dumps(third))
                    validated = run_lab("lab", "observed-shop", max_probes=8, validate=True)
                    self.assertEqual(sum(r["confirmed"] for r in validated["validation_results"].values()), 2)
                    self.assertEqual(len(list_findings("lab", "observed-shop")), 2)
                    self.assertTrue(all(row["integrity_verified"] for row in list_findings("lab", "observed-shop")))
                    first_run = next(iter(validated["validation_results"].values()))["runs"][0]
                    (target / "runs" / first_run / "results.jsonl").write_text("tampered\n")
                    self.assertTrue(any(row["status"] == "unverified" for row in list_findings("lab", "observed-shop")))
                    refreshed = run_lab("lab", "observed-shop", validate=True)
                    self.assertTrue(any(row.get("invalidated") for row in refreshed["validation_results"].values()))
            finally:
                server.stop()

    def test_scope_denial_prevents_all_probes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)):
            target = Path(tmp) / "platforms/lab/denied-shop"
            target.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({"base_url": "http://127.0.0.1:8471",
                "lab": True, "discovery_path": "/api/orders", "detail_path_template": "/api/orders/{id}",
                "actors": {"A": {"token_env": "INV_A"}, "B": {"token_env": "INV_B"}}}))
            record_scope("lab", "denied-shop", {"source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
                "out_of_scope": [{"kind": "url", "value": "http://127.0.0.1:8471/api/*"}]})
            with patch.dict("os.environ", {"INV_A": "token-a", "INV_B": "token-b"}):
                with self.assertRaises(ValueError):
                    run_lab("lab", "denied-shop")
            self.assertFalse((target / "research/investigator.json").exists())
