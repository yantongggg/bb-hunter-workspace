"""Operational intake: optional RC context, honest dispositions and staged-draft gates."""
from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel import core
from bbintel.collaboration import Exchange, digest, ref, validate
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research
from tests.test_collaboration import candidate
from tests.test_multistep_research import BusinessChainPlanner, StatefulBusinessFixture

STAGING = ROOT / "collaboration/staging/claude"
DRAFTS = sorted((STAGING / "candidates").glob("RC-*.json"))


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()


class RcDecidingPlanner(BusinessChainPlanner):
    """Scripted core decisions plus a per-call partnership batch."""

    def __init__(self, batches: dict[int, list]):
        super().__init__()
        self.batches = batches
        self.contexts: list[dict] = []

    def decide(self, context):
        self.contexts.append(copy.deepcopy(context.get("research_partnership")))
        decision = super().decide(context)
        return {**decision, "partnership": self.batches.get(self.calls, []),
                "research_question": ""}


class OptionalContextLoopTests(unittest.TestCase):
    def run_loop(self, *, approved_rc: bool, batches: dict[int, list]):
        fixture = StatefulBusinessFixture("vulnerable")
        base = fixture.start()
        self.addCleanup(fixture.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        planner = RcDecidingPlanner(batches)
        with patch.object(core, "ROOT", root), patch.dict(os.environ, {
                "CHAIN_A": "chain-a", "CHAIN_B": "chain-b"}, clear=False):
            if approved_rc:
                exchange = Exchange()
                exchange.put(candidate())
                exchange.review("RC-TEST", 1, reviewer="independent-test-reviewer",
                                reason="checked", approve=True)
            target = root / "platforms/lab/intake-fixture"
            target.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({
                "base_url": base, "lab": True, "research_profile": "isolated_lab",
                "multi_step_research": True, "entrypoints": ["/"],
                "actors": {"A": {"auth": {"kind": "bearer", "env": "CHAIN_A"}},
                           "B": {"auth": {"kind": "bearer", "env": "CHAIN_B"}}},
            }))
            record_scope("lab", "intake-fixture", {
                "source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            })
            state = run_web_research("lab", "intake-fixture", max_experiments=5,
                                     planner=planner, validate=True,
                                     collaboration_feedback=False)
            exchange = Exchange()
            summary = exchange.adoption_summary("lab", "intake-fixture")
            runs = list((root / "platforms/lab/intake-fixture/research/partnership_runs").glob("*.json"))
            snapshot = json.loads(runs[0].read_text()) if runs else {}
        executed = [(row["experiment"]["endpoint"], row["experiment"]["actor"])
                    for row in state["decisions"] if row.get("action") == "experiment"]
        return state, summary, snapshot, planner, executed

    def test_no_rc_available_never_blocks_research(self):
        state, summary, _snapshot, planner, executed = self.run_loop(approved_rc=False, batches={})
        self.assertNotIn("interruption", state)
        self.assertTrue(state["chain_validations"][0]["independently_validated"])
        self.assertEqual(summary, [])
        self.assertTrue(all(ctx["candidates"] == [] for ctx in planner.contexts))
        self.assertEqual(len(executed), 5)

    def test_invalid_rc_decision_is_quarantined_without_interrupting_research(self):
        bad = {2: [{"id": "RC-UNRECEIVED", "version": 1, "action": "USE", "reason": "x"}],
               3: [{"id": "RC-TEST", "version": 1, "action": "USE", "reason": "a"},
                   {"id": "RC-TEST", "version": 1, "action": "SKIP", "reason": "b"}],
               4: [{"bad": "entry"}]}
        state, summary, snapshot, _planner, executed = self.run_loop(approved_rc=True, batches=bad)
        _base_state, _s, _snap, _p, baseline = self.run_loop(approved_rc=False, batches={})
        self.assertNotIn("interruption", state)
        self.assertTrue(state["chain_validations"][0]["independently_validated"])
        # RC context never changed which scoped experiments ran.
        self.assertEqual(executed, baseline)
        rejected = snapshot["partnership_rejected_decisions"]
        self.assertEqual([row["decision_id"] for row in rejected], ["D-002", "D-003", "D-004"])
        self.assertEqual(rejected[2]["entries"], [{"id": "None", "version": "None", "action": "None"}])
        # Whole invalid batch dropped: no partial USE from the mixed batch.
        self.assertEqual(summary[0]["statuses"], ["RECEIVED", "CONSIDERED", "SKIPPED"])
        self.assertEqual(summary[0]["model_actions"], [])
        self.assertEqual(snapshot["partnership_decisions"], [])

    def test_strict_pre_fix_behavior_reproduces_the_phase4_interruption(self):
        from bbintel.partnership import Partnership

        def strict(self, decision, decision_id):
            self.prepare_decision(decision, decision_id)
            return decision
        bad = {2: [{"id": "RC-UNRECEIVED", "version": 1, "action": "USE", "reason": "x"}]}
        with patch.object(Partnership, "prepare_optional", strict):
            state, *_ = self.run_loop(approved_rc=True, batches=bad)
        self.assertIn("Unknown, repeated or unreceived", state["interruption"]["message"])
        self.assertEqual(state["chain_validations"], [])

    def test_defer_then_use_and_defer_only_are_recorded_honestly(self):
        rc = {"id": "RC-TEST", "version": 1}
        _state, summary, snapshot, _p, _e = self.run_loop(approved_rc=True, batches={
            1: [{**rc, "action": "DEFER", "reason": "needs workflow state first"}],
            3: [{**rc, "action": "USE", "reason": "child authorization now testable"}]})
        self.assertEqual(summary[0]["statuses"], ["RECEIVED", "CONSIDERED", "USED"])
        self.assertEqual(summary[0]["model_actions"], ["DEFER", "USE"])
        self.assertEqual(summary[0]["decision_sources"], ["scripted"])
        self.assertEqual([d["action"] for d in snapshot["partnership_decisions"]], ["DEFER", "USE"])
        _state, summary, _snap, _p, _e = self.run_loop(approved_rc=True, batches={
            1: [{**rc, "action": "DEFER", "reason": "not yet applicable"}]})
        self.assertEqual(summary[0]["statuses"], ["RECEIVED", "CONSIDERED", "SKIPPED"])
        self.assertEqual(summary[0]["final"], "SKIPPED")
        self.assertEqual(summary[0]["model_actions"], ["DEFER"])


class StagedDraftTests(unittest.TestCase):
    def test_two_distinct_drafts_exist(self):
        self.assertEqual(len(DRAFTS), 2)
        ids = {json.loads(path.read_text())["id"] for path in DRAFTS}
        self.assertEqual(len(ids), 2)

    def test_drafts_are_schema_valid_claude_attributed_and_privacy_clean(self):
        from bbintel.git_exchange import reject_sensitive_content

        for path in DRAFTS:
            row = validate(json.loads(path.read_text()))
            self.assertEqual(path.name, f"{row['id']}.v{row['version']}.json")
            self.assertEqual(row["author"], "claude-staging")
            self.assertTrue(row["id"].startswith("RC-CLAUDE-STAGING-"))
            self.assertNotIn("xixi", row["author"].casefold())
            reject_sensitive_content(row)
            labels = {claim["label"] for claim in row["claims"]}
            self.assertIn("UNKNOWN", labels)
            self.assertIn("lab-only", row["research"]["tags"])
            text = json.dumps(row)
            self.assertNotRegex(text, r"(?i)bearer\s+[A-Za-z0-9._-]{8,}")
            self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[\w.]+")

    def test_review_packets_bind_exact_draft_hash_and_stay_unapproved(self):
        for path in DRAFTS:
            row = json.loads(path.read_text())
            packet = (STAGING / "review-packets" / (path.stem + ".md")).read_text()
            bound = re.search(r"Canonical SHA-256: `([a-f0-9]{64})`", packet).group(1)
            self.assertEqual(bound, digest(row))
            self.assertIn("NOT REVIEWED", packet)
            self.assertFalse((ROOT / "collaboration/reviews" / path.name).exists())

    def test_drafts_are_never_offered_to_the_planner_or_inbox(self):
        offered = {row["id"] for row in Exchange(ROOT).records("RC")}
        for path in DRAFTS:
            self.assertNotIn(json.loads(path.read_text())["id"], offered)
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)):
            from bbintel.partnership import Partnership
            staged = Path(tmp) / "collaboration/staging/claude/candidates"
            staged.mkdir(parents=True)
            for path in DRAFTS:
                (staged / path.name).write_bytes(path.read_bytes())
            (Path(tmp) / "collaboration/inbox/candidates").mkdir(parents=True)
            self.assertEqual(Partnership("lab", "staging-check").context("research_start")["candidates"], [])

    def test_author_cannot_self_review_and_unreviewed_draft_is_not_curated(self):
        from bbintel.partnership import curate_candidate

        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)):
            exchange = Exchange()
            row = json.loads(DRAFTS[0].read_text())
            exchange.put(row)
            with self.assertRaisesRegex(ValueError, "cannot review"):
                exchange.review(row["id"], 1, reviewer="Claude-Staging", reason="self", approve=True)
            self.assertFalse(exchange.approved(row))
            self.assertEqual(exchange.poll("lab", "staging-check", "start"), [])
            with self.assertRaises(ValueError):
                curate_candidate(exchange, row)

    def test_xixi_transport_refuses_to_publish_a_claude_draft(self):
        from bbintel.git_exchange import GitExchangeTransport, RoleViolation

        transport = GitExchangeTransport(remote="/nonexistent/never-cloned.git",
                                         branch="research-partnership-exchange", role="xixi")
        for path in DRAFTS:
            with self.assertRaisesRegex(RoleViolation, "attributed to xixi"):
                transport.publish_record(json.loads(path.read_text()))

    def test_policy_and_sync_reject_drafts_that_bypass_the_transport(self):
        from bbintel.exchange_policy import PolicyViolation, validate_range
        from bbintel.git_exchange import GitExchangeTransport

        with tempfile.TemporaryDirectory() as tmp:
            remote, seed = Path(tmp) / "exchange.git", Path(tmp) / "seed"
            git(Path(tmp), "init", "--bare", str(remote))
            git(Path(tmp), "init", "-b", "research-partnership-exchange", str(seed))
            git(seed, "config", "user.name", "seed")
            git(seed, "config", "user.email", "seed@example.invalid")
            (seed / "README.md").write_text("seed\n")
            git(seed, "add", "README.md")
            git(seed, "commit", "-m", "seed")
            base = git(seed, "rev-parse", "HEAD")
            row = json.loads(DRAFTS[0].read_text())
            inbox = seed / "collaboration/inbox/candidates"
            inbox.mkdir(parents=True)
            (inbox / DRAFTS[0].name).write_text(json.dumps(row, indent=2) + "\n")
            git(seed, "add", ".")
            git(seed, "-c", "user.name=xixi", "-c", "user.email=xixi@research-partners.invalid",
                "commit", "-m", "misrouted draft")
            with self.assertRaisesRegex(PolicyViolation, "author must match"):
                validate_range(seed, base, git(seed, "rev-parse", "HEAD"))
            git(seed, "remote", "add", "origin", str(remote))
            git(seed, "push", "origin", "research-partnership-exchange")
            sync = GitExchangeTransport(remote=str(remote), branch="research-partnership-exchange",
                                        role="bb-hunter")
            local = Exchange(Path(tmp) / "bb-root")
            result = sync.sync_candidates(local)
            self.assertEqual(result["accepted"], [])
            self.assertEqual(result["rejected"][0]["classification"], "review_missing")
            reviews = seed / "collaboration/reviews"
            reviews.mkdir(parents=True)
            for reviewer, sha, expected in (("claude-staging", digest(row), "self_review"),
                                            ("independent-reviewer", "0" * 64, "review_hash_mismatch")):
                (reviews / DRAFTS[0].name).write_text(json.dumps({
                    "schema": "research-partners-review.v1", "kind": "REVIEW", "id": row["id"],
                    "version": 1, "sha256": sha, "approved": True, "reviewer": reviewer,
                    "reason": "gate test", "utc": "2026-11-06T00:00:00Z"}) + "\n")
                git(seed, "add", ".")
                git(seed, "commit", "-m", f"review by {reviewer}")
                git(seed, "push", "origin", "research-partnership-exchange")
                result = sync.sync_candidates(local)
                self.assertEqual(result["accepted"], [])
                self.assertEqual(result["rejected"][0]["classification"], expected)
            self.assertEqual(local.records("RC"), [])


if __name__ == "__main__":
    unittest.main()
