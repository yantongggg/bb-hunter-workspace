#!/usr/bin/env python3
"""Focused offline contracts for the independent DeepSeek reviewer."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.deepseek_reviewer import (
    DEFAULT_MODEL,
    DeepSeekClient,
    DeepSeekReviewError,
    SYSTEM_PROMPT,
    keychain_api_key,
    load_review_bundle,
    matching_review_in_directory,
    save_review,
    setup_key_interactive,
    validate_review_bundle,
    validate_synthetic_receipt,
    hypothesis_review_bundle,
)
from bbintel.core import use_workspace


def assessment(verdict: str = "needs-more-evidence") -> dict:
    dimensions = {}
    for name in (
        "technical_validity",
        "attacker_prerequisites",
        "authorization_boundaries",
        "poc_strength",
        "business_impact",
        "false_positive_risks",
        "negative_controls",
        "submission_readiness",
    ):
        dimensions[name] = {
            "verdict": "uncertain",
            "rationale": "The synthetic record is bounded but one policy oracle is missing.",
            "missing_evidence": ["Reviewed sharing policy"],
        }
    return {
        "overall_verdict": verdict,
        "summary": "Keep this synthetic candidate below submission readiness.",
        "strongest_benign_explanation": "The resource may be intentionally shared.",
        "unsupported_assumptions": ["The field is private for this actor."],
        "missing_evidence": ["A same-resource nonpublic control"],
        "falsification_experiment": "Hold actor and resource constant and remove sharing permission.",
        "conditions_supporting_claim": ["The unauthorized effect survives the control."],
        "conditions_disproving_claim": ["The documented policy permits the observed sharing."],
        "potential_impact_exaggeration": "Account-wide impact is not demonstrated.",
        "dimensions": dimensions,
        "blocking_issues": ["Missing policy oracle"],
        "recommended_next_tests": ["Add a synthetic intended-sharing control"],
    }


class FakeResponse:
    status = 200

    def __init__(self, payload: dict):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit: int) -> bytes:
        return self.payload


class DeepSeekReviewerTests(unittest.TestCase):
    def fixture(self) -> dict:
        return load_review_bundle(ROOT / "tests" / "fixtures" / "deepseek_synthetic_evidence.json")

    def client(self, content: str) -> DeepSeekClient:
        payload = {
            "id": "chatcmpl-test",
            "model": "deepseek-flash",
            "system_fingerprint": "fixture-fingerprint",
            "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            "usage": {"prompt_tokens": 101, "completion_tokens": 55, "total_tokens": 156},
        }
        return DeepSeekClient(api_key_provider=lambda: "fixture-key-value", opener=lambda *_a, **_kw: FakeResponse(payload))

    def test_professional_review_defaults_to_current_pro_model(self):
        self.assertEqual(DEFAULT_MODEL, "deepseek-v4-pro")
        self.assertEqual(self.client("OK").model, "deepseek-v4-pro")

    def test_pro_model_requests_maximum_thinking_effort(self):
        seen = []
        payload = {
            "id": "chatcmpl-thinking",
            "model": "deepseek-v4-pro",
            "choices": [{"finish_reason": "stop", "message": {"content": "OK"}}],
            "usage": {},
        }
        client = DeepSeekClient(
            api_key_provider=lambda: "fixture-key-value",
            opener=lambda request, **_kw: seen.append(request) or FakeResponse(payload),
        )
        client.ping()
        body = json.loads(seen[0].data.decode("utf-8"))
        self.assertEqual(body["thinking"], {"type": "enabled"})
        self.assertEqual(body["reasoning_effort"], "max")

    def test_balance_check_reports_availability_without_spending_review_tokens(self):
        payload = {
            "is_available": False,
            "balance_infos": [{"currency": "USD", "total_balance": "0.00"}],
        }
        seen = []
        client = DeepSeekClient(
            api_key_provider=lambda: "fixture-key-value",
            opener=lambda request, **_kw: seen.append(request) or FakeResponse(payload),
        )
        result = client.balance()
        self.assertFalse(result["is_available"])
        self.assertEqual(seen[0].get_method(), "GET")

    def test_transient_provider_failure_is_retried_but_not_hidden(self):
        attempts = []
        payload = {
            "id": "chatcmpl-retry",
            "model": "deepseek-v4-pro",
            "choices": [{"finish_reason": "stop", "message": {"content": "OK"}}],
            "usage": {},
        }

        def opener(request, **_kwargs):
            attempts.append(request)
            if len(attempts) == 1:
                raise urllib.error.HTTPError(request.full_url, 503, "busy", {}, None)
            return FakeResponse(payload)

        client = DeepSeekClient(
            api_key_provider=lambda: "fixture-key-value",
            opener=opener,
            sleeper=lambda _seconds: None,
        )
        result = client.ping()
        self.assertTrue(result["connected"])
        self.assertEqual(len(attempts), 2)

    def test_harmless_connectivity_records_usage_and_latency(self):
        result = self.client("OK").ping()
        self.assertTrue(result["connected"])
        self.assertTrue(result["response_ok"])
        self.assertEqual(result["usage"]["total_tokens"], 156)
        self.assertGreaterEqual(result["latency_ms"], 0)

    def test_connectivity_accepts_valid_api_response_with_empty_text(self):
        result = self.client("").ping()
        self.assertTrue(result["connected"])
        self.assertFalse(result["response_ok"])

    def test_formal_review_still_rejects_empty_text(self):
        with self.assertRaises(DeepSeekReviewError):
            self.client("").review(self.fixture())

    def test_formal_review_accepts_one_json_code_fence(self):
        content = "```json\n" + json.dumps(assessment()) + "\n```"
        review = self.client(content).review(self.fixture())
        self.assertEqual(review["assessment"]["overall_verdict"], "needs-more-evidence")

    def test_formal_review_rejects_prose_around_json(self):
        content = "Here is the review: " + json.dumps(assessment())
        with self.assertRaises(DeepSeekReviewError):
            self.client(content).review(self.fixture())

    def test_review_is_advisory_and_records_disagreement(self):
        review = self.client(json.dumps(assessment("ready-for-human-review"))).review(self.fixture())
        self.assertFalse(review["can_confirm_finding"])
        self.assertFalse(review["reviewer"]["confirmation_authority"])
        self.assertTrue(review["disagreement"]["present"])
        self.assertEqual(review["reviewer"]["usage"]["prompt_tokens"], 101)
        self.assertEqual(set(review["assessment"]["dimensions"]), {
            "technical_validity", "attacker_prerequisites", "authorization_boundaries",
            "poc_strength", "business_impact", "false_positive_risks",
            "negative_controls", "submission_readiness",
        })
        self.assertTrue(
            review["evidence_handling"]["model_recommendations_cannot_override_this_boundary"]
        )
        self.assertEqual(
            review["assessment"]["strongest_benign_explanation"],
            "The resource may be intentionally shared.",
        )
        self.assertIn("same-resource", review["assessment"]["missing_evidence"][0])
        self.assertFalse(review["can_confirm_finding"])

    def test_prompt_forbids_requesting_private_raw_evidence(self):
        prompt = " ".join(SYSTEM_PROMPT.split())
        self.assertIn("Never ask the operator", prompt)
        self.assertIn("bearer tokens", prompt)
        self.assertIn("raw private", prompt)
        self.assertIn("response hashes", prompt)
        self.assertIn("claim, evidence, or assumption", prompt)
        self.assertIn("attacker-controlled", prompt)
        self.assertIn("demonstrated impact", prompt)

    def test_confirmed_is_not_an_accepted_reviewer_verdict(self):
        with self.assertRaises(DeepSeekReviewError):
            self.client(json.dumps(assessment("confirmed"))).review(self.fixture())

    def test_secret_like_fields_are_rejected_before_network(self):
        bundle = self.fixture()
        bundle["evidence"]["authorization"] = "Bearer fixture-secret-value"
        with self.assertRaises(ValueError):
            validate_review_bundle(bundle)

    def test_review_outputs_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "review.json"
            review = self.client(json.dumps(assessment())).review(self.fixture())
            save_review(path, review)
            with self.assertRaises(FileExistsError):
                save_review(path, review)
            validate_synthetic_receipt(path)
            validate_synthetic_receipt(path, expected_model="deepseek-v4-pro")
            with self.assertRaises(ValueError):
                validate_synthetic_receipt(path, expected_model="deepseek-flash")

    def test_matching_review_skips_only_same_input_and_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle = self.fixture()
            review = self.client(json.dumps(assessment())).review(bundle)
            path = root / "SYNTH-001.deepseek.20261030T000000Z.json"
            save_review(path, review)
            match = matching_review_in_directory(root, bundle)
            self.assertIsNotNone(match)
            self.assertEqual(match[0], path)
            self.assertIsNotNone(matching_review_in_directory(root, bundle, expected_model="deepseek-v4-pro"))
            self.assertIsNone(matching_review_in_directory(root, bundle, expected_model="deepseek-flash"))
            old = time.time() - (8 * 24 * 60 * 60)
            os.utime(path, (old, old))
            self.assertIsNone(matching_review_in_directory(root, bundle, max_age_hours=168))
            changed = json.loads(json.dumps(bundle))
            changed["candidate"]["title"] += " changed"
            self.assertIsNone(matching_review_in_directory(root, changed))

    def test_hypothesis_bundle_preserves_recorded_boundary_and_experiment_context(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            hypothesis_dir = (
                root / "platforms" / "bugcrowd" / "demo" / "research" / "hypotheses"
            )
            hypothesis_dir.mkdir(parents=True)
            (hypothesis_dir / "H-BOUNDARY.json").write_text(json.dumps({
                "schema": "bbintel.hypothesis.v1",
                "id": "H-BOUNDARY",
                "platform": "bugcrowd",
                "target": "demo",
                "status": "validated_candidate",
                "title": "Recorded boundary survives review projection",
                "target_context": {
                    "actor": "read-only tenant member",
                    "asset": "shared protected rows",
                    "versions": ["1.2.3"],
                    "permissions": ["read:own"],
                },
                "operation": "read victim row",
                "interfaces": ["HTTP", "native"],
                "expected_behavior": "A tenant reads only its own rows.",
                "actual_behavior": "Changing one dependency returns another tenant's row.",
                "observations": [
                    "Baseline returned only the attacker's synthetic row.",
                    "The single-delta request returned the synthetic victim row.",
                ],
                "negative_controls": ["A different dependency name kept the baseline result."],
                "validation_status": "independently_reproduced_with_controls",
                "in_scope": True,
            }), encoding="utf-8")

            with use_workspace(root):
                bundle = hypothesis_review_bundle("bugcrowd", "demo", "H-BOUNDARY")

            boundary = bundle["candidate"]["authorization_boundary"]
            self.assertEqual(boundary["actor"], "read-only tenant member")
            self.assertEqual(boundary["resource"], "shared protected rows")
            self.assertEqual(boundary["operation"], "read victim row")
            self.assertEqual(boundary["interfaces"], ["HTTP", "native"])
            self.assertEqual(boundary["versions"], ["1.2.3"])
            self.assertEqual(boundary["permissions"], ["read:own"])
            self.assertEqual(
                bundle["evidence"]["research_record"]["validation_status"],
                "independently_reproduced_with_controls",
            )
            self.assertEqual(len(bundle["evidence"]["research_record"]["observations"]), 2)
            self.assertFalse(bundle["evidence"]["canonical_gate_checks"]["reproduced"])

    @patch("bbintel.deepseek_reviewer.host_platform.system", return_value="Darwin")
    @patch("bbintel.deepseek_reviewer.subprocess.run")
    def test_key_setup_uses_keychain_prompt_not_secret_argv(self, run, _system):
        run.side_effect = [
            SimpleNamespace(returncode=0, stdout='"/Users/test/Library/Keychains/login.keychain-db"\n', stderr=""),
            SimpleNamespace(returncode=0, stdout="", stderr=""),
            SimpleNamespace(returncode=0, stdout="", stderr=""),
        ]
        result = setup_key_interactive()
        command = run.call_args_list[-1].args[0]
        self.assertEqual(command[-1], "-w")
        self.assertNotIn("DEEPSEEK_API_KEY", " ".join(command))
        self.assertNotIn("-T", command)
        self.assertEqual(result["storage"], "macOS Keychain")

    @patch("bbintel.deepseek_reviewer.host_platform.system", return_value="Darwin")
    @patch("bbintel.deepseek_reviewer.subprocess.run")
    def test_locked_keychain_is_interactively_unlocked_without_password_argv(self, run, _system):
        run.side_effect = [
            SimpleNamespace(returncode=0, stdout='"/Users/test/Library/Keychains/login.keychain-db"\n', stderr=""),
            SimpleNamespace(returncode=36, stdout="", stderr="User interaction is not allowed"),
            SimpleNamespace(returncode=0, stdout="", stderr=""),
            SimpleNamespace(returncode=0, stdout="", stderr=""),
            SimpleNamespace(returncode=0, stdout="", stderr=""),
        ]
        setup_key_interactive()
        unlock = run.call_args_list[2].args[0]
        self.assertEqual(unlock[:2], ["/usr/bin/security", "unlock-keychain"])
        self.assertNotIn("-p", unlock)

    @patch("bbintel.deepseek_reviewer.host_platform.system", return_value="Darwin")
    @patch("bbintel.deepseek_reviewer.subprocess.run")
    def test_key_read_retries_after_interactive_keychain_unlock(self, run, _system):
        run.side_effect = [
            SimpleNamespace(returncode=36, stdout="", stderr="User interaction is not allowed"),
            SimpleNamespace(returncode=0, stdout='"/Users/test/Library/Keychains/login.keychain-db"\n', stderr=""),
            SimpleNamespace(returncode=0, stdout="", stderr=""),
            SimpleNamespace(returncode=0, stdout="fixture-key-value\n", stderr=""),
        ]
        self.assertEqual(keychain_api_key(), "fixture-key-value")
        unlock = run.call_args_list[2].args[0]
        self.assertEqual(unlock[:2], ["/usr/bin/security", "unlock-keychain"])
        self.assertNotIn("-p", unlock)

    @patch("bbintel.deepseek_reviewer.host_platform.system", return_value="Darwin")
    @patch("bbintel.deepseek_reviewer.subprocess.run")
    def test_background_key_read_never_waits_for_an_interactive_unlock(self, run, _system):
        run.return_value = SimpleNamespace(
            returncode=36, stdout="", stderr="User interaction is not allowed"
        )
        with self.assertRaises(DeepSeekReviewError):
            keychain_api_key(interactive=False)
        self.assertEqual(len(run.call_args_list), 1)


if __name__ == "__main__":
    unittest.main()
