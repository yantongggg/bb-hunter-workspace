"""Offline contract for the risk-based merge gate (no GitHub calls)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import merge_gate as gate

SHA = "a" * 40


def pr(**overrides):
    row = {"number": 7, "state": "OPEN", "isDraft": False, "baseRefName": "main",
           "headRefName": "codex/example", "headRefOid": SHA, "mergeable": "MERGEABLE", "body": "",
           "statusCheckRollup": [{"name": "unit-tests", "workflowName": "CI",
                                  "status": "COMPLETED", "conclusion": "SUCCESS"}]}
    row.update(overrides)
    return row


def receipt(reviewer="claude", author="codex", verdict="GO", critical=0, sha=SHA):
    return (f"MERGE-GATE-VERIFICATION sha={sha} reviewer={reviewer} author={author} "
            f"verdict={verdict} critical_open={critical}")


class RiskTierTests(unittest.TestCase):
    def test_docs_and_test_additions_are_low(self):
        files = [{"path": "docs/notes.md", "status": "added"},
                 {"path": "tests/test_x.py", "status": "modified"}]
        self.assertEqual(gate.classify(files)["tier"], "LOW")

    def test_fail_closed_for_unknown_code_and_sensitive_areas(self):
        for path, area in (("tools/bbintel/scope.py", "scope, identity, authorization"),
                           ("tools/bbintel/web_research.py", "core planner"),
                           ("tools/bbintel/ctf_runtime.py", "execution and transport"),
                           (".github/workflows/ci.yml", "merge gates / CI / agent rules"),
                           ("docs/HUNTING_PLAYBOOK.md", "merge gates / CI / agent rules"),
                           ("tools/bbintel/brand_new.py", "other code or config")):
            result = gate.classify([{"path": path, "status": "modified"}])
            self.assertEqual(result["tier"], "OPERATOR", path)
            self.assertIn(area, result["reasons"], path)

    def test_removing_a_regression_test_needs_operator(self):
        result = gate.classify([{"path": "tests/test_scope.py", "status": "removed"}])
        self.assertEqual(result["tier"], "OPERATOR")
        self.assertIn("removes a regression test", result["reasons"])


class GateTests(unittest.TestCase):
    def evaluate(self, pr_row, comments=(), files=None):
        return gate.evaluate(pr_row, files or [{"path": "docs/a.md", "status": "added"}], list(comments))

    def test_all_gates_pass_with_independent_exact_sha_go(self):
        report = self.evaluate(pr(), [receipt()])
        self.assertTrue(report["mergeable_now"], report["gates"])
        self.assertFalse(report["needs_operator"])

    def test_self_approval_and_author_agent_approval_are_rejected(self):
        for comment in (receipt(reviewer="codex", author="codex"),
                        receipt(reviewer="codex", author="claude")):
            report = self.evaluate(pr(), [comment])
            self.assertFalse(report["gates"]["independent_verification"]["ok"], comment)

    def test_stale_sha_no_go_and_open_critical_block(self):
        for comment in (receipt(sha="b" * 40), receipt(verdict="NO-GO"), receipt(critical=1)):
            self.assertFalse(self.evaluate(pr(), [comment])["mergeable_now"], comment)
        # A later NO-GO on the same head supersedes an earlier GO.
        self.assertFalse(self.evaluate(pr(), [receipt(), receipt(reviewer="deepseek", verdict="NO-GO")])
                         ["mergeable_now"])

    def test_known_failures_missing_ci_drafts_stacks_and_conflicts_block(self):
        failing = [{"name": "unit-tests", "workflowName": "CI", "status": "COMPLETED", "conclusion": "FAILURE"}]
        other_only = [{"name": "isolated-regression", "workflowName": "Research Partners",
                       "status": "COMPLETED", "conclusion": "SUCCESS"}]
        running = [{"name": "unit-tests", "workflowName": "CI", "status": "IN_PROGRESS", "conclusion": None}]
        for row, gate_name in ((pr(statusCheckRollup=failing), "ci"), (pr(statusCheckRollup=[]), "ci"),
                               (pr(statusCheckRollup=other_only), "ci"), (pr(statusCheckRollup=running), "ci"),
                               (pr(isDraft=True), "open_and_ready"), (pr(baseRefName="feature/x"), "targets_main"),
                               (pr(mergeable="CONFLICTING"), "no_conflicts")):
            report = self.evaluate(row, [receipt()])
            self.assertFalse(report["gates"][gate_name]["ok"], gate_name)
            self.assertFalse(report["mergeable_now"])

    def test_operator_tier_cannot_merge_without_explicit_approval_or_unattended(self):
        files = [{"path": "tools/bbintel/web_research.py", "status": "modified"}]
        report = self.evaluate(pr(), [receipt()], files)
        self.assertTrue(report["mergeable_now"])
        self.assertTrue(report["needs_operator"])
        with patch.object(gate, "fetch", return_value=(pr(), files, [receipt()])), \
             patch.object(gate, "enforcement", return_value={"enforced": True, "detail": ""}), \
             patch.object(gate, "gh") as gh:
            self.assertEqual(gate.merge(7, operator_approved=False, unattended=False), 1)
            self.assertEqual(gate.merge(7, operator_approved=True, unattended=True), 1)
            gh.assert_not_called()

    def test_unattended_merge_refused_when_github_cannot_enforce(self):
        with patch.object(gate, "enforcement", return_value={"enforced": False, "detail": "HTTP 403"}), \
             patch.object(gate, "fetch") as fetch, patch.object(gate, "gh") as gh:
            self.assertEqual(gate.merge(7, operator_approved=True, unattended=True), 2)
            fetch.assert_not_called()
            gh.assert_not_called()

    def test_author_agent_comes_from_declaration_or_branch_prefix(self):
        self.assertEqual(gate.author_agent("codex/x", ""), "codex")
        self.assertEqual(gate.author_agent("feature/x", "Author-Agent: Claude\n"), "claude")
        self.assertIsNone(gate.author_agent("feature/x", ""))


if __name__ == "__main__":
    unittest.main()
