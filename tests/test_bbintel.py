#!/usr/bin/env python3
"""Research engine, confirmation gate, knowledge, lab, and benchmark tests."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import libbb
from bbintel import adversary, evaluate, knowledge, reasoning
from bbintel.core import CONFIRMATION_REQUIREMENTS, use_workspace, workspace_root
from bbintel.evaluate import run_benchmark
from bbintel.hypothesis import expand_from_model
from bbintel.import_existing import import_target
from bbintel.kb_data import seed as seed_kb
from bbintel.knowledge import retrieve
from bbintel.lab import LabServer, handle, reset_state
from bbintel.scope import host_verdict, record_scope
from bbintel.session import advance, start_session


_ISOLATED_DIRECTORY = None
_WORKSPACE_SCOPE = None
_STATUS_BEFORE = None


def _git_status() -> str:
    return subprocess.run(
        ["git", "status", "--porcelain=v1"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def setUpModule():
    global _ISOLATED_DIRECTORY, _WORKSPACE_SCOPE, _STATUS_BEFORE
    _STATUS_BEFORE = _git_status()
    _ISOLATED_DIRECTORY = tempfile.TemporaryDirectory()
    isolated = Path(_ISOLATED_DIRECTORY.name)
    shutil.copytree(ROOT / "platforms" / "lab" / "shop-lab", isolated / "platforms" / "lab" / "shop-lab")
    shutil.copytree(ROOT / "platforms" / "bugcrowd" / "klaviyo-og", isolated / "platforms" / "bugcrowd" / "klaviyo-og")
    shutil.copytree(ROOT / "knowledge", isolated / "knowledge")
    _WORKSPACE_SCOPE = use_workspace(isolated)
    _WORKSPACE_SCOPE.__enter__()


def tearDownModule():
    try:
        if _WORKSPACE_SCOPE is not None:
            _WORKSPACE_SCOPE.__exit__(None, None, None)
        if _ISOLATED_DIRECTORY is not None:
            _ISOLATED_DIRECTORY.cleanup()
    finally:
        if _git_status() != _STATUS_BEFORE:
            raise AssertionError("test_bbintel.py modified the source checkout")


class LabModeTests(unittest.TestCase):
    def test_https_still_required_for_live_programs(self):
        with self.assertRaises(ValueError):
            libbb.require_base("http://example.com", lab=False)
        libbb.require_https_base("https://example.com")

    def test_lab_allows_localhost_http_only(self):
        libbb.require_base("http://127.0.0.1:8471", lab=True)
        with self.assertRaises(ValueError):
            libbb.require_base("http://example.com", lab=True)
        with self.assertRaises(ValueError):
            libbb.require_base("https://evil.example", lab=True)


class ReasoningTests(unittest.TestCase):
    def test_adaptive_and_vendor_agnostic(self):
        recon = reasoning.recommend("recon")
        chain = reasoning.recommend("chaining", ["money", "conflicting_observations"])
        self.assertEqual(recon["effort"], "moderate")
        self.assertEqual(chain["effort"], "maximum")
        self.assertTrue(chain["vendor_agnostic"])
        self.assertNotIn("reasoning_effort", chain)
        self.assertNotIn("codex", json.dumps(chain).lower())


class KnowledgeTests(unittest.TestCase):
    def test_seed_and_retrieve_is_not_ground_truth(self):
        seed_kb()
        hits = retrieve("BOLA IDOR object id swap", technologies=["REST"], behaviors=["object-crud"])
        self.assertTrue(hits)
        self.assertTrue(any(h.get("id") == "TECH-BOLA-ID-SWAP" for h in hits))
        self.assertTrue(all(h.get("treat_as_ground_truth") is False for h in hits))

    def test_cannot_skip_pipeline_or_promote_unverified(self):
        record = {"pipeline_status": "source_recorded", "verification_status": "unverified"}
        with self.assertRaises(ValueError):
            knowledge.advance_pipeline(record, "promoted")
        record = {"pipeline_status": "reviewed", "verification_status": "unverified"}
        with self.assertRaises(ValueError):
            knowledge.advance_pipeline(record, "promoted")


class ConfirmationGateTests(unittest.TestCase):
    def test_status_only_cannot_confirm(self):
        hyp = {
            "id": "H-GATE-1",
            "platform": "lab",
            "target": "shop-lab",
            "expected_behavior": "deny",
            "actual_behavior": "HTTP 200",
            "in_scope": True,
            "negative_controls": ["own object works"],
            "status": "hypothesis",
        }
        evaluate.seed_lab_target()
        result = adversary.gate_confirmation(
            hyp,
            {
                "reachable_self_owned": True,
                "baseline_recorded": True,
                "single_delta": True,
                "in_scope": True,
                "actual_behavior": "HTTP 200",
                "status_only": True,
                "reproduction_status": "reproduced",
            },
        )
        self.assertFalse(result["confirmed"])
        self.assertIn("persisted_effect_or_sensitive_field", result["missing"])
        self.assertIn("not_status_only", result["missing"])

    def test_self_declared_complete_evidence_does_not_confirm(self):
        evaluate.seed_lab_target()
        hyp = {
            "id": "H-GATE-2",
            "platform": "lab",
            "target": "shop-lab",
            "expected_behavior": "B cannot read A's order",
            "actual_behavior": "B received A order fields; follow-up GET still shows them",
            "in_scope": True,
            "negative_controls": ["B can read B order"],
            "status": "likely",
        }
        result = adversary.gate_confirmation(
            hyp,
            {
                "reachable_self_owned": True,
                "baseline_recorded": True,
                "single_delta": True,
                "in_scope": True,
                "negative_control": "B reads B-owned order",
                "sensitive_field": "amount",
                "actual_behavior": "B received A order fields",
                "reproduction_status": "reproduced",
                "status_only": False,
            },
        )
        self.assertFalse(result["confirmed"])
        self.assertIn("reproduced", result["missing"])

    def test_requirements_are_explicit(self):
        self.assertIn("reproduced", CONFIRMATION_REQUIREMENTS)
        self.assertIn("not_status_only", CONFIRMATION_REQUIREMENTS)


class LabAppTests(unittest.TestCase):
    def setUp(self):
        reset_state()

    def _call(self, method, path, token, body=None):
        raw = json.dumps(body or {}).encode() if body is not None else b""
        status, _, resp = handle(method, path, {"Authorization": "Bearer " + token}, raw)
        return status, json.loads(resp.decode())

    def test_user_owner_check_holds(self):
        status, _ = self._call("GET", "/api/users/2", "token-a")
        self.assertEqual(status, 404)

    def test_order_bola(self):
        status, body = self._call("GET", "/api/orders/202", "token-a")
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], 202)

    def test_admin_bfla(self):
        status, body = self._call("GET", "/api/admin/stats", "token-b")
        self.assertEqual(status, 200)
        self.assertIn("orders", body)

    def test_mass_assignment(self):
        status, body = self._call("POST", "/api/orders", "token-b", {"owner_id": 1, "amount": 9})
        self.assertEqual(status, 201)
        self.assertEqual(body["owner_id"], 1)

    def test_http_server_health(self):
        server = LabServer("127.0.0.1", 0)
        base = server.start()
        try:
            import urllib.request

            with urllib.request.urlopen(base + "/health", timeout=3) as resp:
                payload = json.loads(resp.read().decode())
            self.assertTrue(payload["ok"])
        finally:
            server.stop()


class ScopeAndSessionTests(unittest.TestCase):
    def test_scope_host_verdict(self):
        evaluate.seed_lab_target()
        scope = record_scope(
            "lab",
            "shop-lab",
            {
                "source_kind": "official-program-url",
                "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
                "out_of_scope": [{"kind": "host", "value": "evil.example"}],
                "ambiguous": [],
            },
        )
        self.assertEqual(host_verdict(scope, "127.0.0.1")["verdict"], "allow")
        self.assertEqual(host_verdict(scope, "evil.example")["verdict"], "deny")
        self.assertEqual(host_verdict(scope, "not-listed.example")["verdict"], "deny")

    def test_session_advances_from_program_selection(self):
        evaluate.seed_lab_target()
        active = workspace_root() / "platforms" / "lab" / "shop-lab" / "research" / "sessions" / "active.json"
        if active.is_file():
            active.unlink()
        session = start_session("lab", "shop-lab")
        self.assertEqual(session["phase"], "program_selection")
        advanced = advance("lab", "shop-lab")
        self.assertEqual(advanced["phase"], "scope_resolution")


class ImportDoesNotTouchHistoryTests(unittest.TestCase):
    def test_klaviyo_import_leaves_readme(self):
        readme = workspace_root() / "platforms" / "bugcrowd" / "klaviyo-og" / "README.md"
        before = readme.read_text(encoding="utf-8")
        result = import_target("bugcrowd", "klaviyo-og")
        after = readme.read_text(encoding="utf-8")
        self.assertEqual(before, after)
        self.assertGreater(result["endpoints"], 0)
        from bbintel.hypothesis import list_hypotheses

        self.assertGreater(len(list_hypotheses("bugcrowd", "klaviyo-og")), 0)
        self.assertTrue((workspace_root() / "platforms" / "bugcrowd" / "klaviyo-og" / "research" / "model.json").is_file())


class BenchmarkTests(unittest.TestCase):
    def test_evaluate_computes_real_scores(self):
        result = run_benchmark()
        self.assertGreaterEqual(result["recall_ground_truth_classes"], 0.8)
        self.assertTrue(result["status_only_rejected"])
        self.assertFalse(result["complete_evidence_confirmed"])
        self.assertTrue(result["retrieved_not_treated_as_truth"])
        self.assertTrue(result["lab_owner_control_holds"])
        self.assertGreaterEqual(result["lab_demonstrated_vulnerable_behaviors"], 7)
        self.assertTrue(result["reasoning_increases_for_hard_tasks"])
        self.assertTrue(result["negative_control_hypothesis_generated"])
        self.assertEqual(result["missed"], [])


class HypothesisExpansionTests(unittest.TestCase):
    def test_lab_model_covers_ground_truth_deltas(self):
        seed_kb()
        model = evaluate.lab_model()
        hyps = expand_from_model(model, include_existing=False)
        deltas = {(h.get("delta"), h.get("object_type")) for h in hyps}
        self.assertIn(("id_swap", "order"), deltas)
        self.assertIn(("bfla_privileged", "admin"), deltas)
        self.assertIn(("graphql_node", "order"), deltas)
        self.assertIn(("ssrf_webhook", "webhook"), deltas)
        self.assertIn(("skip_step", "WF-CHECKOUT"), deltas)


class ChainStatusTests(unittest.TestCase):
    def test_chain_cannot_use_unknown_status(self):
        evaluate.seed_lab_target()
        with self.assertRaises(ValueError):
            adversary.set_chain_status("lab", "shop-lab", "C-missing", "confirmed")


if __name__ == "__main__":
    unittest.main()
