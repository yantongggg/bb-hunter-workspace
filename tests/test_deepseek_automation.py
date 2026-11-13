#!/usr/bin/env python3
"""Behavioral tests for the Mac-local independent review worker."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.deepseek_automation import (
    bootstrap_automation,
    install_automation,
    run_sweep,
    sweep_candidates,
)
from bbintel.core import use_workspace
from bbintel.deepseek_reviewer import (
    REVIEW_CONTRACT,
    hypothesis_review_bundle,
    review_input_sha256,
)


class DeepSeekAutomationTests(unittest.TestCase):
    def test_sweep_discovers_only_submission_grade_candidate_states(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            hypotheses = workspace / "platforms" / "bugcrowd" / "demo" / "research" / "hypotheses"
            hypotheses.mkdir(parents=True)
            (hypotheses / "H-READY.json").write_text(
                json.dumps({
                    "id": "H-READY", "status": "validated_candidate",
                    "claim_provenance": [{
                        "claim_type": "OBSERVED", "source_id": "RUN-1:CASE-1",
                    }],
                }), encoding="utf-8"
            )
            (hypotheses / "H-MATURE-BUT-UNEVIDENCED.json").write_text(
                json.dumps({"id": "H-MATURE-BUT-UNEVIDENCED", "status": "likely"}),
                encoding="utf-8",
            )
            (hypotheses / "H-EARLY.json").write_text(
                json.dumps({"id": "H-EARLY", "status": "untested"}), encoding="utf-8"
            )
            lab_hypotheses = workspace / "platforms" / "lab" / "fixture" / "research" / "hypotheses"
            lab_hypotheses.mkdir(parents=True)
            (lab_hypotheses / "H-LAB.json").write_text(
                json.dumps({"id": "H-LAB", "status": "confirmed"}), encoding="utf-8"
            )

            candidates = sweep_candidates(workspace)
            self.assertEqual(
                [(row.platform, row.target, row.hypothesis_id) for row in candidates],
                [("bugcrowd", "demo", "H-READY")],
            )

    def test_exhausted_balance_stops_reviews_and_notifies_only_on_transition(self):
        class ExhaustedClient:
            def balance(self):
                return {"is_available": False, "balance_infos": [], "utc": "2026-10-30T00:00:00Z"}

            def review(self, _bundle):
                raise AssertionError("review must not run with exhausted balance")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            notifications = []
            first = run_sweep(
                root,
                state_path=root / "state.json",
                client=ExhaustedClient(),
                notify=notifications.append,
            )
            second = run_sweep(
                root,
                state_path=root / "state.json",
                client=ExhaustedClient(),
                notify=notifications.append,
            )
            self.assertEqual(first["status"], "balance-exhausted")
            self.assertEqual(second["status"], "balance-exhausted")
            self.assertEqual(len(notifications), 1)

    def test_unchanged_old_review_is_reused_without_another_model_call(self):
        class NoRepeatClient:
            model = "deepseek-v4-pro"

            def balance(self):
                return {"is_available": True, "balance_infos": []}

            def review(self, _bundle):
                raise AssertionError("unchanged evidence must not trigger another paid review")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            hypothesis_dir = (
                root / "platforms" / "bugcrowd" / "demo" / "research" / "hypotheses"
            )
            review_dir = hypothesis_dir.parent / "reviews"
            hypothesis_dir.mkdir(parents=True)
            review_dir.mkdir()
            (hypothesis_dir / "H-READY.json").write_text(json.dumps({
                "schema": "bbintel.hypothesis.v1",
                "id": "H-READY",
                "platform": "bugcrowd",
                "target": "demo",
                "status": "validated_candidate",
                "expected_behavior": "Only the owner reads the object.",
                "actual_behavior": "A non-owner read the synthetic object.",
                "claim_provenance": [{
                    "claim_type": "OBSERVED",
                    "source_id": "RUN-1:CASE-1",
                }],
            }), encoding="utf-8")
            with use_workspace(root):
                bundle = hypothesis_review_bundle("bugcrowd", "demo", "H-READY")
            stored = review_dir / "H-READY.deepseek.20260101T000000Z.json"
            stored.write_text(json.dumps({
                "schema": "bbintel.independent_review.v1",
                "source": {
                    "candidate_id": "H-READY",
                    "input_sha256": review_input_sha256(bundle),
                },
                "reviewer": {
                    "contract": REVIEW_CONTRACT,
                    "provider": "deepseek",
                    "requested_model": "deepseek-v4-pro",
                    "confirmation_authority": False,
                },
                "can_confirm_finding": False,
            }), encoding="utf-8")
            old = time.time() - (30 * 24 * 60 * 60)
            os.utime(stored, (old, old))
            receipt = root / "synthetic-review.json"
            receipt.write_text(json.dumps({
                "schema": "bbintel.independent_review.v1",
                "source": {"evidence_class": "synthetic"},
                "reviewer": {
                    "provider": "deepseek",
                    "requested_model": "deepseek-v4-pro",
                    "confirmation_authority": False,
                },
                "can_confirm_finding": False,
            }), encoding="utf-8")

            with use_workspace(root):
                result = run_sweep(
                    root,
                    state_path=root / "state.json",
                    client=NoRepeatClient(),
                    notify=lambda _message: None,
                    synthetic_receipt=receipt,
                    max_review_age_hours=168,
                )

            self.assertEqual(result["reviewed"], 0)
            self.assertEqual(result["current"], 1)

    def test_install_creates_private_pro_model_launch_agent_without_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "workspace"
            (workspace / "tools").mkdir(parents=True)
            (workspace / "tools" / "bbctl.py").write_text("# fixture\n", encoding="utf-8")
            receipt = root / "synthetic.json"
            receipt.write_text(json.dumps({
                "schema": "bbintel.independent_review.v1",
                "source": {"evidence_class": "synthetic"},
                "reviewer": {
                    "provider": "deepseek",
                    "requested_model": "deepseek-v4-pro",
                    "confirmation_authority": False,
                },
                "can_confirm_finding": False,
            }), encoding="utf-8")

            result = install_automation(
                workspace=workspace,
                synthetic_receipt=receipt,
                home=root,
                load=False,
                approve_external_transfer=True,
            )
            config_path = Path(result["config"])
            plist_path = Path(result["launch_agent"])
            config = json.loads(config_path.read_text(encoding="utf-8"))
            plist = plist_path.read_text(encoding="utf-8")
            self.assertEqual(config["model"], "deepseek-v4-pro")
            self.assertEqual(config_path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("api_key", plist.lower())
            self.assertNotIn("fixture-key", plist)

    def test_bootstrap_runs_strong_synthetic_gate_before_install(self):
        class SyntheticClient:
            model = "deepseek-v4-pro"

            def balance(self):
                return {"is_available": True, "balance_infos": [], "utc": "2026-10-30T00:00:00Z"}

            def ping(self):
                return {"connected": True, "requested_model": self.model}

            def review(self, _bundle):
                return {
                    "schema": "bbintel.independent_review.v1",
                    "source": {"evidence_class": "synthetic"},
                    "reviewer": {
                        "provider": "deepseek",
                        "requested_model": self.model,
                        "confirmation_authority": False,
                    },
                    "can_confirm_finding": False,
                }

        with tempfile.TemporaryDirectory() as directory:
            result = bootstrap_automation(
                workspace=ROOT,
                client=SyntheticClient(),
                approve_external_transfer=True,
                home=Path(directory),
                load=False,
            )
            self.assertTrue(result["installed"])
            self.assertTrue(result["synthetic_gate_passed"])
            self.assertEqual(result["model"], "deepseek-v4-pro")


if __name__ == "__main__":
    unittest.main()
