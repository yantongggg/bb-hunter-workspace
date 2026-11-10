"""Budget reservation and usage-accounting regressions for model-backed planners."""
from __future__ import annotations

import json
import subprocess
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.agent_runner import CodexPlanner
from bbintel.model_budget import BudgetUnavailable, ModelBudgetLedger, ModelBudgetPolicy


SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}},
          "required": ["ok"], "additionalProperties": False}


class ModelBudgetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "budget.json"

    def planner(self, *, limit=1000, reserve=500, hidden=0, output=0):
        policy = ModelBudgetPolicy(
            token_limit=limit, per_call_reserve=reserve,
            hidden_input_reserve=hidden, output_reserve=output)
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"):
            return CodexPlanner(budget_policy=policy, budget_path=self.path)

    @staticmethod
    def completed(cmd, stdout, *, returncode=0):
        output = Path(cmd[cmd.index("--output-last-message") + 1])
        output.write_text('{"ok":true}')
        return subprocess.CompletedProcess(cmd, returncode, stdout, "provider diagnostic")

    def test_oversized_prompt_is_rejected_before_cli_launch(self):
        planner = self.planner(limit=100, reserve=50)
        with patch("bbintel.agent_runner.subprocess.run") as run:
            with self.assertRaises(BudgetUnavailable):
                planner._invoke("x" * 101, SCHEMA, "low")
        run.assert_not_called()
        self.assertEqual(planner.budget_snapshot()["invocations_started"], 0)

    def test_cache_and_reasoning_are_subsets_not_double_charged(self):
        planner = self.planner()
        event = {"type": "turn.completed", "usage": {
            "input_tokens": 100, "cached_input_tokens": 90,
            "cache_write_input_tokens": 10, "output_tokens": 20,
            "reasoning_output_tokens": 15,
        }}
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=lambda cmd, **_: self.completed(cmd, json.dumps(event))):
            self.assertEqual(planner._invoke("small", SCHEMA, "low"), {"ok": True})
        snapshot = planner.budget_snapshot()
        self.assertEqual(snapshot["consumed_tokens"], 120)
        self.assertEqual(snapshot["remaining_tokens"], 880)
        self.assertEqual(planner.invocations[0]["usage_event_count"], 1)

    def test_multiple_cli_usage_events_are_not_assumed_to_be_one_request(self):
        planner = self.planner()
        events = "\n".join(json.dumps({"type": "turn.completed", "usage": usage}) for usage in (
            {"input_tokens": 100, "output_tokens": 10},
            {"input_tokens": 50, "output_tokens": 5},
        ))
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=lambda cmd, **_: self.completed(cmd, events)):
            planner._invoke("small", SCHEMA, "low")
        self.assertEqual(planner.budget_snapshot()["consumed_tokens"], 165)
        self.assertEqual(planner.invocations[0]["usage_event_count"], 2)
        self.assertEqual(planner.invocations[0]["upstream_request_count"], "unknown")

    def test_success_without_usage_consumes_full_reservation(self):
        planner = self.planner(reserve=400)
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=lambda cmd, **_: self.completed(cmd, "{}")):
            planner._invoke("small", SCHEMA, "low")
        self.assertEqual(planner.budget_snapshot()["consumed_tokens"], 400)
        self.assertEqual(planner.invocations[0]["status"], "ok_unknown_usage")

    def test_provider_failure_retains_reported_usage(self):
        planner = self.planner()
        event = json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 200, "output_tokens": 20}})
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=lambda cmd, **_: self.completed(cmd, event, returncode=1)) as run:
            with self.assertRaises(RuntimeError):
                planner._invoke("small", SCHEMA, "low")
        self.assertEqual(run.call_count, 1)
        self.assertEqual(planner.budget_snapshot()["consumed_tokens"], 220)
        self.assertEqual(planner.invocations[0]["status"], "failed")

    def test_provider_failure_without_usage_consumes_reservation(self):
        planner = self.planner(reserve=350)
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=lambda cmd, **_: self.completed(cmd, "", returncode=1)):
            with self.assertRaises(RuntimeError):
                planner._invoke("small", SCHEMA, "low")
        self.assertEqual(planner.budget_snapshot()["consumed_tokens"], 350)
        self.assertEqual(planner.invocations[0]["usage_status"],
                         "unknown_charged_reservation")

    def test_interruption_with_unknown_usage_consumes_reservation(self):
        planner = self.planner(reserve=450)
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=subprocess.TimeoutExpired(["codex"], 1)):
            with self.assertRaises(RuntimeError):
                planner._invoke("small", SCHEMA, "low")
        self.assertEqual(planner.budget_snapshot()["consumed_tokens"], 450)
        self.assertEqual(planner.invocations[0]["usage_status"], "unknown_charged_reservation")

    def test_interruption_retains_partial_reported_usage(self):
        planner = self.planner(reserve=450)
        partial = json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 80, "output_tokens": 20}})
        error = subprocess.TimeoutExpired(["codex"], 1, output=partial)
        with patch("bbintel.agent_runner.subprocess.run", side_effect=error):
            with self.assertRaises(RuntimeError):
                planner._invoke("small", SCHEMA, "low")
        self.assertEqual(planner.budget_snapshot()["consumed_tokens"], 100)
        self.assertEqual(planner.invocations[0]["usage_status"], "reported")
        self.assertEqual(planner.invocations[0]["usage"]["input_tokens"], 80)

    def test_resume_recovers_inflight_reservation_without_reset(self):
        policy = ModelBudgetPolicy(token_limit=1000, per_call_reserve=400,
                                   hidden_input_reserve=0, output_reserve=0)
        ledger = ModelBudgetLedger(self.path, policy)
        ledger.reserve(prompt_bytes=10)
        resumed = ModelBudgetLedger(self.path, policy)
        snapshot = resumed.snapshot()
        self.assertEqual(snapshot["consumed_tokens"], 400)
        self.assertEqual(snapshot["active_reservations"], 0)
        self.assertEqual(snapshot["unknown_usage_invocations"], 1)

    def test_cumulative_usage_is_shared_by_new_planner_instance(self):
        first = self.planner(limit=700, reserve=500)
        event = json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 200, "output_tokens": 50}})
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=lambda cmd, **_: self.completed(cmd, event)):
            first._invoke("small", SCHEMA, "low")
        second = self.planner(limit=700, reserve=500)
        with patch("bbintel.agent_runner.subprocess.run") as run:
            with self.assertRaises(BudgetUnavailable):
                second._invoke("small", SCHEMA, "low")
        run.assert_not_called()
        self.assertEqual(second.budget_snapshot()["consumed_tokens"], 250)

    def test_policy_change_cannot_reset_persisted_budget(self):
        self.planner(limit=700, reserve=300)
        with self.assertRaisesRegex(ValueError, "policy mismatch"):
            self.planner(limit=701, reserve=300)

    def test_reported_usage_above_reservation_is_preserved_as_soft_overshoot(self):
        planner = self.planner(limit=300, reserve=200)
        event = json.dumps({"type": "turn.completed", "usage": {
            "input_tokens": 250, "output_tokens": 100}})
        with patch("bbintel.agent_runner.subprocess.run",
                   side_effect=lambda cmd, **_: self.completed(cmd, event)):
            planner._invoke("small", SCHEMA, "low")
        snapshot = planner.budget_snapshot()
        self.assertEqual(snapshot["consumed_tokens"], 350)
        self.assertEqual(snapshot["remaining_tokens"], 0)
        self.assertTrue(snapshot["records"][0]["reservation_exceeded"])
        self.assertTrue(snapshot["records"][0]["budget_exceeded_after_settlement"])

    def test_cli_budget_is_explicitly_soft_not_a_claimed_hard_cap(self):
        planner = self.planner()
        snapshot = planner.budget_snapshot()
        self.assertEqual(snapshot["enforcement"], "soft_fail_closed_reservation")
        self.assertFalse(snapshot["provider_native_output_limit"])
        self.assertFalse(snapshot["hard_cap_supported"])
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)

    def test_evidence_gap_planner_accepts_the_same_durable_budget_contract(self):
        from bbintel.agent_runner import CodexEvidenceGapResearchPlanner
        policy = ModelBudgetPolicy(token_limit=1000, per_call_reserve=500,
                                   hidden_input_reserve=0, output_reserve=0)
        with patch("bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"):
            planner = CodexEvidenceGapResearchPlanner(
                budget_policy=policy, budget_path=self.path)
        self.assertEqual(planner.budget_snapshot()["remaining_tokens"], 1000)


if __name__ == "__main__":
    unittest.main()
