from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from tests.test_git_exchange import candidate


def git(repo: Path, *args: str, env: dict | None = None) -> str:
    result = subprocess.run(["git", *args], cwd=repo, env=env, check=True,
                            capture_output=True, text=True)
    return result.stdout.strip()


class ExchangeCommitPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repo"
        git(Path(self.tmp.name), "init", "-b", "research-partnership-exchange", str(self.repo))
        git(self.repo, "config", "user.name", "seed")
        git(self.repo, "config", "user.email", "seed@example.invalid")
        (self.repo / "README.md").write_text("seed\n")
        git(self.repo, "add", "README.md")
        git(self.repo, "commit", "-m", "seed")
        self.base = git(self.repo, "rev-parse", "HEAD")

    def commit_as(self, role: str, path: str, payload: object) -> str:
        destination = self.repo / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(payload, indent=2) + "\n")
        git(self.repo, "add", path)
        git(self.repo, "-c", f"user.name={role}", "-c",
            f"user.email={role}@research-partners.invalid", "commit", "-m", f"{role} exchange")
        return git(self.repo, "rev-parse", "HEAD")

    def test_role_bound_additive_candidate_commit_is_accepted(self):
        from bbintel.exchange_policy import validate_range

        row = candidate()
        head = self.commit_as("xixi", "collaboration/inbox/candidates/RC-XIXI-TRANSPORT.v1.json", row)
        report = validate_range(self.repo, self.base, head)
        self.assertEqual(report["commits"], 1)
        self.assertEqual(report["records"], 1)

    def test_wrong_role_and_non_exchange_paths_are_rejected(self):
        from bbintel.exchange_policy import PolicyViolation, validate_range

        review = {"schema": "research-partners-review.v1", "kind": "REVIEW",
                  "id": "RC-XIXI-TRANSPORT", "version": 1, "sha256": "0" * 64,
                  "approved": True, "reviewer": "xixi", "reason": "self review",
                  "utc": "2026-11-05T00:00:00Z"}
        head = self.commit_as("xixi", "collaboration/reviews/RC-XIXI-TRANSPORT.v1.json", review)
        with self.assertRaises(PolicyViolation):
            validate_range(self.repo, self.base, head)

