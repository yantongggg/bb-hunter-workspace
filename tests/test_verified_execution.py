"""A real local HTTP run must back confirmation; claimed flags cannot replace it."""
import hashlib
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import run_cases
from bbintel import core
from bbintel.evidence import add_evidence
from bbintel.hypothesis import save_hypothesis
from bbintel.lab import LabServer
from bbintel import lab
from bbintel.report import confirm_finding
from bbintel.scope import record_scope
from bbintel.visual_evidence import add_visual, visual_dir
from bbintel import review_queue


class VerifiedExecutionTests(unittest.TestCase):
    def test_real_lab_artifacts_confirm_then_tamper_revokes_gate(self):
        self.exercise("token-b", expected_confirmed=True)

    def test_same_credential_under_two_actor_refs_does_not_confirm(self):
        self.exercise("token-a", expected_confirmed=False)

    def test_anonymously_public_resource_cannot_confirm_as_private(self):
        self.exercise("token-b", expected_confirmed=False, public_resource=True)

    def test_confirmation_requires_screenshot_or_recording(self):
        self.exercise("token-b", expected_confirmed=False, visual=False)

    def test_review_queue_accept_and_drop(self):
        self.exercise("token-b", expected_confirmed=True, review="accept")
        self.exercise("token-b", expected_confirmed=True, review="drop")

    def test_tampered_capture_blocks_acceptance(self):
        self.exercise("token-b", expected_confirmed=True, review="tamper")

    def exercise(self, b_token: str, *, expected_confirmed: bool, public_resource: bool = False,
                 visual: bool = True, review: str = ""):
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)), patch.object(run_cases, "ROOT", Path(tmp)):
            target = Path(tmp) / "platforms/lab/verified-fixture"
            cases = target / "cases"
            cases.mkdir(parents=True)
            server = LabServer("127.0.0.1", 0)
            if public_resource:
                original_handle = lab.handle

                def public_handle(method, path, headers, body):
                    if method == "GET" and path == "/api/orders/101" and not headers.get("Authorization"):
                        return 200, {"Content-Type": "application/json"}, json.dumps(
                            {"id": 101, "owner_id": 1, "amount": 40}).encode()
                    return original_handle(method, path, headers, body)

                handler_patch = patch.object(lab, "handle", public_handle)
                handler_patch.start()
                self.addCleanup(handler_patch.stop)
            server.start()
            self.addCleanup(server.stop)
            (target / "target.json").write_text(json.dumps({"base_url": server.base_url, "lab": True,
                "actors": {"A": {"token_env": "BB_TOKEN_A"}, "B": {"token_env": "BB_TOKEN_B"}}}))
            record_scope("lab", "verified-fixture", {"source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            specs = {
                "baseline": ("A", "token-a", "/api/orders/101", 1),
                "delta": ("B", b_token, "/api/orders/101", 1),
                "negative_control": ("B", b_token, "/api/orders/202", 2),
                "effect": ("B", b_token, "/api/orders/101", 1),
            }
            for ident, (actor, token, path, owner) in specs.items():
                (cases / f"{ident}.json").write_text(json.dumps({"id": ident, "actor_ref": actor,
                    "request": {"method": "GET", "path": path, "headers": {"Authorization": "Bearer " + token}},
                    "assert": {"status": 200, "json_exists": ["amount"], "json_equals": {"owner_id": owner}}}))
            (cases / "public_control.json").write_text(json.dumps({"id": "public_control",
                "request": {"method": "GET", "path": "/api/orders/101"},
                "assert": {"status": 200 if public_resource else 401}}))
            argv = ["run_cases.py", "--platform", "lab", "--target", "verified-fixture", "--execute"]
            with patch.object(sys, "argv", argv), patch.dict("os.environ", {"BB_TOKEN_A": "token-a", "BB_TOKEN_B": b_token}):
                run_cases.main()
                time.sleep(1.05)
                run_cases.main()
            runs = sorted(path for path in (target / "runs").iterdir() if path.is_dir())
            self.assertEqual(len(runs), 2)
            hyp = {"id": "H-001", "platform": "lab", "target": "verified-fixture", "title": "cross-owner read",
                   "expected_behavior": "B cannot read A's order", "actual_behavior": "B read A order fields",
                   "in_scope": True, "status": "hypothesis"}
            save_hypothesis(hyp)
            for role in (*specs, "public_control", "reproduction"):
                case_id = "delta" if role == "reproduction" else role
                run = runs[1] if role == "reproduction" else runs[0]
                add_evidence("lab", "verified-fixture", {"hypothesis_id": "H-001", "run": run.name,
                    "case_id": case_id, "step": case_id, "role": role,
                    "artifact_sha256": hashlib.sha256((run / "results.jsonl").read_bytes()).hexdigest(),
                    "case_sha256": hashlib.sha256((cases / f"{case_id}.json").read_bytes()).hexdigest(),
                    "in_scope": True, "actual": "B read A order fields", "negative_control": "B reads own order",
                    "sensitive_field": "amount" if role == "effect" else "", "ownership_path": "owner_id",
                    "reproduction_status": "reproduced", "status_only": False})
            if visual:
                shot = Path(tmp) / "shot.png"
                shot.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + (800).to_bytes(4, "big") + (600).to_bytes(4, "big") + b"\0" * 4096)
                add_visual("lab", "verified-fixture", "H-001", shot, "step 3: B reads A's order", redacted_reviewed=True)
            result = confirm_finding("lab", "verified-fixture", "H-001", "ignored claim", require_visual=True)
            self.assertEqual(result["gate"]["confirmed"], expected_confirmed)
            if not visual:
                self.assertIn("visual_evidence", result["gate"]["missing"])
                self.assertEqual(hyp["status"], "hypothesis")
            if not expected_confirmed:
                self.assertIsNone(result["finding"])
                return
            finding = result["finding"]
            self.assertEqual(finding["review"]["status"], "pending")
            self.assertEqual(len(finding["visual_evidence"]), 1)
            self.assertTrue(review_queue.preflight("lab", "verified-fixture", finding["id"])["ok"])
            self.assertEqual(len(review_queue.pending()), 1)
            if review == "accept":
                self.assertEqual(review_queue.decide("lab", "verified-fixture", finding["id"], "accept")["review"]["status"], "accepted")
                with self.assertRaises(ValueError):
                    review_queue.decide("lab", "verified-fixture", finding["id"], "drop")
            elif review == "drop":
                self.assertEqual(review_queue.decide("lab", "verified-fixture", finding["id"], "drop")["status"], "dropped")
            elif review == "tamper":
                next(visual_dir("lab", "verified-fixture").glob("V-001.png")).write_bytes(b"swapped")
                self.assertFalse(review_queue.preflight("lab", "verified-fixture", finding["id"])["ok"])
                with self.assertRaises(ValueError):
                    review_queue.decide("lab", "verified-fixture", finding["id"], "accept")
                self.assertEqual(review_queue.decide("lab", "verified-fixture", finding["id"], "drop")["review"]["status"], "dropped")
                return
            self.assertEqual(result["finding"]["demonstrated_impact"], "amount")
            (runs[0] / "results.jsonl").write_text("tampered\n")
            from bbintel.adversary import evidence_completeness
            self.assertFalse(evidence_completeness(hyp)["complete"])
