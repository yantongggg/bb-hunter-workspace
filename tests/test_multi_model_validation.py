import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bbintel import multi_model_validation as mmv


class MultiModelValidationTests(unittest.TestCase):
    def make_repo(self, root: Path) -> tuple[Path, Path, Path]:
        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "fixture@example.test"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Fixture"], check=True)
        subprocess.run(["git", "-C", str(repo), "remote", "add", "origin",
                        "https://github.com/example/private.git"], check=True)
        fixture = repo / "fixture.json"
        evidence = repo / "evidence.json"
        fixture.write_text('{"version":"1"}\n', encoding="utf-8")
        evidence.write_text('{"status":"PASS"}\n', encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "fixture"], check=True)
        return repo, fixture, evidence

    def test_freeze_binds_commit_and_artifact_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            output = repo / "manifest.json"
            manifest = mmv.freeze_candidate(
                repo, fixtures=[fixture], evidence=[evidence],
                training_environment="isolated fixture", fixture_version="v1", output=output
            )
            self.assertEqual(mmv.validate_manifest(manifest, repo)["status"], "PASS")
            evidence.write_text('{"status":"FAIL"}\n', encoding="utf-8")
            result = mmv.validate_manifest(manifest, repo)
            self.assertEqual(result["status"], "FAIL")
            self.assertIn("artifact hash mismatch: evidence.json", result["errors"])

    def test_freeze_rejects_dirty_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            fixture.write_text("changed\n", encoding="utf-8")
            with self.assertRaisesRegex(mmv.ValidationError, "clean"):
                mmv.freeze_candidate(
                    repo, fixtures=[fixture], evidence=[evidence],
                    training_environment="isolated fixture", fixture_version="v1",
                )

    def test_freeze_rejects_hidden_ground_truth(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            hidden = repo / "hidden-ground-truth.json"
            hidden.write_text("{}\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "hidden"], check=True)
            with self.assertRaisesRegex(mmv.ValidationError, "ground truth"):
                mmv.freeze_candidate(
                    repo, fixtures=[hidden], evidence=[evidence],
                    training_environment="isolated fixture", fixture_version="v1",
                )

    def test_deepseek_unavailable_records_blocked_not_fake_evaluation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            manifest_path = repo / "manifest.json"
            mmv.freeze_candidate(
                repo, fixtures=[fixture], evidence=[evidence],
                training_environment="isolated fixture", fixture_version="v1",
                output=manifest_path,
            )
            output = repo / "validation" / "deepseek"
            with patch.object(mmv, "ROOT", repo), patch.object(
                mmv, "_keychain_deepseek_key", side_effect=mmv.ValidationError("locked")
            ):
                result = mmv.deepseek_evaluate(manifest_path, output_dir=output)
            self.assertEqual(result["status"], "BLOCKED")
            self.assertFalse((output / "evaluation.json").exists())
            self.assertTrue((output / "availability.json").is_file())

    def test_deepseek_transport_success_binds_real_receipt_to_candidate(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self, _limit):
                return json.dumps({
                    "id": "request-1",
                    "model": "deepseek-fixture",
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                    "choices": [{"message": {"content": json.dumps({
                        "status": "PASS",
                        "recommendation": "INCONCLUSIVE",
                        "summary": "More evidence is needed.",
                        "critical_findings": [],
                        "unsupported_claims": [],
                        "regression_risks": [],
                        "rubric_scores": {},
                        "required_actions": [],
                    })}}],
                }).encode()

        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            manifest_path = repo / "manifest.json"
            manifest = mmv.freeze_candidate(
                repo, fixtures=[fixture], evidence=[evidence],
                training_environment="isolated fixture", fixture_version="v1",
                output=manifest_path,
            )
            output = repo / "validation" / "deepseek"
            with patch.object(mmv, "ROOT", repo), \
                    patch.object(mmv, "_keychain_deepseek_key", return_value="fixture-key"), \
                    patch.object(mmv.urllib.request, "urlopen", return_value=Response()):
                result = mmv.deepseek_evaluate(manifest_path, output_dir=output)
            self.assertEqual(result["schema"], mmv.RECEIPT_SCHEMA)
            self.assertEqual(result["candidate_digest"], manifest["candidate_digest"])
            self.assertEqual(result["recommendation"], "INCONCLUSIVE")
            self.assertTrue((output / "raw-response.json").is_file())

    def test_claude_prose_is_not_structured_execution_evidence(self):
        envelope = json.dumps({"result": "I ran every test and everything passed."})
        with self.assertRaises((json.JSONDecodeError, mmv.ValidationError)):
            mmv._claude_result(envelope)

    def test_provider_timeout_reason_never_contains_prompt_or_argv(self):
        exc = subprocess.TimeoutExpired(["claude", "-p", "PRIVATE PROMPT"], 30)
        reason = mmv._failure_reason(exc)
        self.assertIn("exceeded 30 seconds", reason)
        self.assertNotIn("PRIVATE PROMPT", reason)
        self.assertNotIn("claude", reason)

    def test_claude_selects_and_host_executes_in_isolated_clone(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            manifest_path = repo / "manifest.json"
            manifest = mmv.freeze_candidate(
                repo, fixtures=[fixture], evidence=[evidence],
                training_environment="isolated fixture", fixture_version="v1",
                output=manifest_path,
            )
            catalog_path = repo / "catalog.json"
            catalog_path.write_text(json.dumps([{
                "id": "TEST-1",
                "purpose": "isolated smoke check",
                "argv": ["python3", "-c", "print('ok')"],
                "timeout_seconds": 10,
            }]), encoding="utf-8")
            output = repo / "validation" / "claude"
            real_run = subprocess.run

            def fake_run(argv, *args, **kwargs):
                if argv and argv[0] == "claude":
                    payload = {
                        "session_id": "fixture-session",
                        "total_cost_usd": 0.01,
                        "usage": {"input_tokens": 10, "output_tokens": 10},
                        "result": json.dumps({
                            "recommendation": "INCONCLUSIVE",
                            "summary": "Selected a smoke test.",
                            "critical_findings": [],
                            "regression_risks": [],
                            "selected_test_ids": ["TEST-1"],
                            "selection_rationale": "Risk-based fixture selection.",
                        }),
                    }
                    return subprocess.CompletedProcess(argv, 0, json.dumps(payload), "")
                return real_run(argv, *args, **kwargs)

            with patch.object(mmv, "ROOT", repo), patch.object(mmv.subprocess, "run", side_effect=fake_run):
                result = mmv.claude_review_and_retest(
                    manifest_path, catalog_path, output_dir=output, model="claude-fixture"
                )
            self.assertEqual(result["review"]["candidate_digest"], manifest["candidate_digest"])
            self.assertEqual(result["retest"]["status"], "PASS")
            self.assertEqual(result["retest"]["tests"][0]["status"], "PASS")
            self.assertTrue((output / "logs" / "TEST-1.log").is_file())

    def test_acceptance_is_no_go_when_reviewers_are_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "validation"
            with patch.object(mmv, "ROOT", Path(temp)):
                result = mmv.acceptance(root)
            self.assertEqual(result["verdict"], "NO-GO")
            self.assertEqual(result["gates"]["deepseek"], "PENDING")
            self.assertEqual(result["gates"]["claude_retest"], "PENDING")
            self.assertEqual(result["gates"]["critical_reviewer_findings"], "PENDING")

    def test_acceptance_refreshes_markdown_report_from_same_current_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            root = repo / "validation"
            manifest = mmv.freeze_candidate(
                repo, fixtures=[fixture], evidence=[evidence],
                training_environment="isolated fixture", fixture_version="v1",
                output=root / "manifest.json",
            )
            (root / "codex").mkdir(parents=True)
            (root / "deepseek").mkdir(parents=True)
            (root / "claude").mkdir(parents=True)
            for path, payload in (
                (root / "codex" / "test-results.json", {
                    "status": "PASS", "candidate_commit": manifest["candidate_commit"],
                    "candidate": {"tests_run": 7, "skipped": 1},
                }),
                (root / "codex" / "competition-results.json", {
                    "status": "PASS", "candidate_commit": manifest["candidate_commit"],
                    "reason": "Bounded fixture workflow passed",
                }),
                (root / "deepseek" / "availability.json", {
                    "status": "BLOCKED", "reason": "fixture key unavailable",
                }),
                (root / "claude" / "availability.json", {
                    "status": "BLOCKED", "reason": "fixture CLI timed out",
                }),
            ):
                path.write_text(json.dumps(payload), encoding="utf-8")
            stale = root / "final" / "acceptance-report.md"
            stale.parent.mkdir(parents=True)
            stale.write_text("stale candidate old-commit\n", encoding="utf-8")

            with patch.object(mmv, "ROOT", repo):
                result = mmv.acceptance(root)

            report = stale.read_text(encoding="utf-8")
            self.assertIn(manifest["candidate_commit"], report)
            self.assertIn(manifest["candidate_digest"], report)
            self.assertIn("7 tests, 1 skipped", report)
            self.assertIn("fixture key unavailable", report)
            self.assertIn("fixture CLI timed out", report)
            self.assertNotIn("old-commit", report)
            self.assertIn(f"Final validation report — {result['verdict']}", report)

    def test_resource_projection_includes_blocked_provider_cost_and_latency(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "validation"
            (root / "deepseek").mkdir(parents=True)
            (root / "deepseek" / "availability.json").write_text(json.dumps({
                "status": "BLOCKED", "model": "deepseek-test",
                "latency_ms": 12.5, "estimated_cost_usd": None,
            }), encoding="utf-8")
            with patch.object(mmv, "ROOT", Path(temp)):
                center = mmv.validation_center(root)
            resource = center["resource_consumption"]["deepseek"]
            self.assertEqual(resource["status"], "BLOCKED")
            self.assertEqual(resource["latency_ms"], 12.5)
            self.assertIsNone(resource["estimated_cost_usd"])

    def test_disagreement_cannot_be_resolved_by_voting(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "validation"
            (root / "deepseek").mkdir(parents=True)
            (root / "claude").mkdir(parents=True)
            (root / "codex").mkdir(parents=True)
            for path, payload in (
                (root / "deepseek" / "evaluation.json", {"status": "PASS", "recommendation": "GO"}),
                (root / "claude" / "code-review.json", {"status": "PASS", "recommendation": "NO-GO"}),
                (root / "claude" / "retest-results.json", {"status": "PASS"}),
                (root / "codex" / "test-results.json", {"status": "PASS"}),
                (root / "codex" / "competition-results.json", {"status": "PASS"}),
            ):
                path.write_text(json.dumps(payload), encoding="utf-8")
            with patch.object(mmv, "ROOT", Path(temp)):
                result = mmv.acceptance(root)
            self.assertEqual(result["verdict"], "NO-GO")
            self.assertEqual(result["disagreements"][0]["status"], "UNRESOLVED")

    def test_receipt_for_old_candidate_is_invalidated(self):
        manifest = {
            "candidate_commit": "new",
            "candidate_digest": "new-digest",
        }
        receipt = {
            "status": "PASS",
            "candidate_commit": "old",
            "candidate_digest": "old-digest",
        }
        result = mmv._bound_record(receipt, None, manifest)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["invalidated_reason"], "candidate changed")

    def test_execution_record_binds_commit_without_circular_manifest_digest(self):
        manifest = {"candidate_commit": "same", "candidate_digest": "digest"}
        execution = {"status": "PASS", "candidate_commit": "same"}
        result = mmv._bound_record(execution, None, manifest, require_digest=False)
        self.assertEqual(result["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
