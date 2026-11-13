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
            package = repo / "tools" / "bbintel"
            package.mkdir(parents=True)
            (package / "__init__.py").write_text("VALUE = 'isolated'\n", encoding="utf-8")
            self.git(repo, "add", ".")
            self.git(repo, "commit", "-qm", "isolated import fixture")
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
                "argv": ["python3.11", "-c", "import bbintel; assert bbintel.VALUE == 'isolated'"],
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

    # ── Review-integrity regressions ─────────────────────────────────────────

    def git(self, repo: Path, *args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()

    def make_feature_repo(self, root: Path) -> tuple[Path, Path, Path]:
        repo, fixture, evidence = self.make_repo(root)
        self.git(repo, "branch", "-M", "main")
        self.git(repo, "checkout", "-qb", "feature")
        (repo / "tools").mkdir()
        (repo / "tools" / "gate.py").write_text(
            "def gate(evidence):\n    return bool(evidence)  # REVIEWED-CODE-MARKER\n"
            "TOKEN = 'ghp_" + "A" * 30 + "'\n", encoding="utf-8")
        for private in ("platforms/acme/notes.md", "validation/mtc/codex/implementation-report.md", "logs/run.log"):
            (repo / private).parent.mkdir(parents=True, exist_ok=True)
            (repo / private).write_text("PRIVATE-OR-AUTHOR-CONTENT\n", encoding="utf-8")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "feature")
        return repo, fixture, evidence

    @staticmethod
    def deepseek_response(recommendation: str, sink: list):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self, _limit):
                return json.dumps({"id": "r", "model": "deepseek-fixture", "usage": {}, "choices": [{"message": {
                    "content": json.dumps({"status": "PASS", "recommendation": recommendation, "summary": "s",
                                           "critical_findings": []})}}]}).encode()

        def urlopen(request, timeout):
            sink.append((json.loads(request.data), timeout))
            return Response()
        return urlopen

    def test_deepseek_reviews_candidate_diff_without_private_paths_or_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_feature_repo(Path(temp))
            manifest_path = Path(temp) / "manifest.json"
            mmv.freeze_candidate(repo, fixtures=[fixture], evidence=[evidence], training_environment="isolated",
                                 fixture_version="v1", output=manifest_path)
            sent: list = []
            with patch.object(mmv, "ROOT", repo), \
                    patch.object(mmv, "_keychain_deepseek_key", return_value="fixture-key"), \
                    patch.object(mmv.urllib.request, "urlopen", side_effect=self.deepseek_response("GO", sent)):
                receipt = mmv.deepseek_evaluate(manifest_path, output_dir=Path(temp) / "out")
            body, timeout = sent[0]
            prompt = body["messages"][1]["content"]
            self.assertIn("REVIEWED-CODE-MARKER", prompt)
            self.assertIn("tools/gate.py", prompt)
            for leaked in ("PRIVATE-OR-AUTHOR-CONTENT", "platforms/acme", "implementation-report", "run.log", "ghp_AAAA"):
                self.assertNotIn(leaked, prompt)
            self.assertGreaterEqual(body["max_tokens"], 32000)
            self.assertGreaterEqual(timeout, 600)
            self.assertEqual(receipt["recommendation"], "GO")
            self.assertEqual(receipt["review_packet"]["included_files"], 1)
            self.assertFalse(receipt["review_packet"]["truncated"])

    def test_truncated_review_packet_cannot_yield_go(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_feature_repo(Path(temp))
            manifest_path = Path(temp) / "manifest.json"
            mmv.freeze_candidate(repo, fixtures=[fixture], evidence=[evidence], training_environment="isolated",
                                 fixture_version="v1", output=manifest_path)
            with patch.object(mmv, "ROOT", repo), patch.object(mmv, "REVIEW_PACKET_MAX_CHARS", 120), \
                    patch.object(mmv, "_keychain_deepseek_key", return_value="fixture-key"), \
                    patch.object(mmv.urllib.request, "urlopen", side_effect=self.deepseek_response("GO", [])):
                receipt = mmv.deepseek_evaluate(manifest_path, output_dir=Path(temp) / "out")
            self.assertTrue(receipt["review_packet"]["truncated"])
            self.assertEqual(receipt["recommendation"], "INCONCLUSIVE")
            self.assertEqual(receipt["recommendation_downgraded"], "review packet was truncated")

    def test_critical_finding_needs_candidate_bound_hashed_evidence_to_resolve(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            root = repo / "validation"
            manifest = mmv.freeze_candidate(repo, fixtures=[fixture], evidence=[evidence], training_environment="isolated",
                                            fixture_version="v1", output=root / "manifest.json")
            bound = {"candidate_commit": manifest["candidate_commit"], "candidate_digest": manifest["candidate_digest"]}
            receipt = {"schema": mmv.RECEIPT_SCHEMA, "status": "PASS", "recommendation": "GO", "model": "m",
                       "evaluated_utc": "2026-11-06T00:00:00Z", **bound}
            finding = "Unsafe default"
            for reviewer, payload in (("deepseek", {**receipt, "reviewer": "deepseek", "assessment": {"critical_findings": [finding]}}),
                                      ("claude", {**receipt, "reviewer": "claude", "assessment": {"critical_findings": []}})):
                (root / reviewer).mkdir(parents=True, exist_ok=True)
                name = "evaluation.json" if reviewer == "deepseek" else "code-review.json"
                (root / reviewer / name).write_text(json.dumps(payload), encoding="utf-8")
            (root / "claude" / "retest-results.json").write_text(json.dumps({"status": "PASS", **bound}), encoding="utf-8")
            (root / "codex").mkdir()
            for name in ("test-results.json", "competition-results.json"):
                (root / "codex" / name).write_text(json.dumps({"status": "PASS", **bound}), encoding="utf-8")
            sha = mmv._digest({"reviewer": "deepseek", "finding": finding})
            proof = repo / "fixture.json"

            def resolve_with(row):
                (root / "final").mkdir(exist_ok=True)
                (root / "final" / "resolutions.json").write_text(json.dumps({"resolutions": [row]}), encoding="utf-8")
                with patch.object(mmv, "ROOT", repo):
                    return mmv.acceptance(root)

            good = {"finding_sha256": sha, "status": "PASS", **bound,
                    "resolution_type": "REVIEWER_DISPOSITION", "reviewer": "claude",
                    "evidence": [{"path": "fixture.json", "sha256": mmv._file_hash(proof)}]}
            for label, row in (
                ("legacy free-text refs", {"finding_sha256": sha, "status": "PASS", "evidence_refs": ["does/not/exist.json"]}),
                ("missing file", {**good, "evidence": [{"path": "does/not/exist.json", "sha256": "0" * 64}]}),
                ("hash mismatch", {**good, "evidence": [{"path": "fixture.json", "sha256": "0" * 64}]}),
                ("other candidate", {**good, "candidate_commit": "0" * 40}),
                ("escapes repo", {**good, "evidence": [{"path": "../outside.json", "sha256": "0" * 64}]}),
            ):
                result = resolve_with(row)
                self.assertEqual(result["gates"]["critical_reviewer_findings"], "FAIL", label)
                self.assertEqual(result["verdict"], "NO-GO", label)
            result = resolve_with(good)
            self.assertEqual(result["gates"]["critical_reviewer_findings"], "FAIL")
            self.assertEqual(result["verdict"], "NO-GO")

            resolving_receipt = {
                **receipt,
                "reviewer": "claude",
                "assessment": {"critical_findings": [], "resolved_findings": [{
                    "finding_sha256": sha,
                    "disposition": "RESOLVED",
                }]},
            }
            (root / "claude" / "code-review.json").write_text(
                json.dumps(resolving_receipt), encoding="utf-8"
            )
            result = resolve_with(good)
            self.assertEqual(result["gates"]["critical_reviewer_findings"], "FAIL")
            self.assertEqual(result["verdict"], "NO-GO")

            receipt_path = root / "claude" / "code-review.json"
            disposition = {
                **good,
                "evidence": [{
                    "path": receipt_path.relative_to(repo).as_posix(),
                    "sha256": mmv._file_hash(receipt_path),
                }],
            }
            result = resolve_with(disposition)
            self.assertEqual(result["gates"]["critical_reviewer_findings"], "PASS")
            self.assertEqual(result["gates"]["enforceable_reviewer_identity"], "BLOCKED")
            self.assertEqual(result["verdict"], "NO-GO")

    def test_structured_critical_finding_cannot_be_dropped_to_go(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            root = repo / "validation"
            manifest = mmv.freeze_candidate(
                repo, fixtures=[fixture], evidence=[evidence], training_environment="isolated",
                fixture_version="v1", output=root / "manifest.json",
            )
            bound = {
                "candidate_commit": manifest["candidate_commit"],
                "candidate_digest": manifest["candidate_digest"],
            }
            receipt = {
                "schema": mmv.RECEIPT_SCHEMA, "status": "PASS", "recommendation": "GO",
                "model": "m", "evaluated_utc": "2026-11-06T00:00:00Z", **bound,
            }
            structured = {
                "severity": "critical",
                "title": "Forged acceptance",
                "details": ["unresolved", {"path": "acceptance"}],
            }
            for reviewer, findings in (("deepseek", [structured]), ("claude", [])):
                target = root / reviewer
                target.mkdir(parents=True, exist_ok=True)
                name = "evaluation.json" if reviewer == "deepseek" else "code-review.json"
                (target / name).write_text(json.dumps({
                    **receipt, "reviewer": reviewer,
                    "assessment": {"critical_findings": findings},
                }), encoding="utf-8")
            (root / "claude" / "retest-results.json").write_text(
                json.dumps({"status": "PASS", **bound}), encoding="utf-8"
            )
            (root / "codex").mkdir()
            for name in ("test-results.json", "competition-results.json"):
                (root / "codex" / name).write_text(
                    json.dumps({"status": "PASS", **bound}), encoding="utf-8"
                )
            with patch.object(mmv, "ROOT", repo):
                result = mmv.acceptance(root)
            self.assertEqual(result["gates"]["critical_reviewer_findings"], "FAIL")
            self.assertEqual(result["verdict"], "NO-GO")
            self.assertEqual(len(result["unresolved_critical_findings"]), 1)
            self.assertIn("Forged acceptance", result["unresolved_critical_findings"][0]["finding"])
            for malformed in ([], None, 7):
                (root / "deepseek" / "evaluation.json").write_text(json.dumps({
                    **receipt, "reviewer": "deepseek",
                    "assessment": {"critical_findings": [malformed]},
                }), encoding="utf-8")
                with patch.object(mmv, "ROOT", repo):
                    result = mmv.acceptance(root)
                self.assertEqual(result["gates"]["critical_reviewer_findings"], "FAIL")
                self.assertEqual(result["verdict"], "NO-GO")
                self.assertEqual(len(result["unresolved_critical_findings"]), 1)
            (root / "deepseek" / "evaluation.json").write_text(json.dumps({
                **receipt, "reviewer": "deepseek",
                "assessment": {"critical_findings": None},
            }), encoding="utf-8")
            with patch.object(mmv, "ROOT", repo):
                result = mmv.acceptance(root)
            self.assertEqual(result["gates"]["critical_reviewer_findings"], "FAIL")
            self.assertEqual(result["verdict"], "NO-GO")

    def test_retest_catalog_must_be_frozen_and_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            catalog = repo / "validation" / "mtc2026" / "retest-catalog.json"
            catalog.parent.mkdir(parents=True)
            catalog.write_text(json.dumps([{
                "id": "UNIT", "purpose": "fixture", "argv": ["python3.11", "-V"]
            }]), encoding="utf-8")
            self.git(repo, "add", ".")
            self.git(repo, "commit", "-qm", "freeze retest catalog fixture")
            root = repo / "validation" / "candidate"
            mmv.freeze_candidate(
                repo, fixtures=[fixture, catalog], evidence=[evidence],
                training_environment="isolated", fixture_version="v1", output=root / "manifest.json",
            )
            with patch.object(mmv, "ROOT", repo):
                result = mmv.acceptance(root)
            self.assertEqual(result["gates"]["retest_catalog_binding"], "PASS")

            catalog.write_text("[]\n", encoding="utf-8")
            with patch.object(mmv, "ROOT", repo):
                result = mmv.acceptance(root)
            self.assertEqual(result["gates"]["manifest_integrity"], "FAIL")
            self.assertEqual(result["gates"]["retest_catalog_binding"], "FAIL")

    def test_candidate_binding_rejects_code_changes_after_freeze(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            manifest = mmv.freeze_candidate(repo, fixtures=[fixture], evidence=[evidence], training_environment="isolated",
                                            fixture_version="v1", output=Path(temp) / "manifest.json")
            self.assertEqual(mmv.candidate_binding(manifest, repo)["status"], "PASS")
            (repo / "docs").mkdir()
            (repo / "docs" / "notes.md").write_text("later notes\n", encoding="utf-8")
            self.git(repo, "add", "."); self.git(repo, "commit", "-qm", "docs only")
            self.assertEqual(mmv.candidate_binding(manifest, repo)["status"], "PASS")
            (repo / "tool.py").write_text("print('changed after freeze')\n", encoding="utf-8")
            self.git(repo, "add", "."); self.git(repo, "commit", "-qm", "code after freeze")
            binding = mmv.candidate_binding(manifest, repo)
            self.assertEqual(binding["status"], "FAIL")
            self.assertEqual(binding["code_changes_after_candidate"], ["tool.py"])

    def test_retest_runner_scrubs_environment_and_flags_tree_mutation(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            manifest_path = Path(temp) / "manifest.json"
            mmv.freeze_candidate(repo, fixtures=[fixture], evidence=[evidence], training_environment="isolated",
                                 fixture_version="v1", output=manifest_path)
            catalog_path = Path(temp) / "catalog.json"
            catalog_path.write_text(json.dumps([
                {"id": "ENV-CHECK", "purpose": "secrets are not inherited", "timeout_seconds": 10,
                 "argv": ["python3", "-c", "import os,sys; sys.exit(1 if os.environ.get('DEEPSEEK_API_KEY') else 0)"]},
                {"id": "MUTATES", "purpose": "rewrites tracked state", "timeout_seconds": 10,
                 "argv": ["python3", "-c", "open('fixture.json','a').write('x')"]},
            ]), encoding="utf-8")
            real_run = subprocess.run

            def fake_run(argv, *args, **kwargs):
                if argv and argv[0] == "claude":
                    return subprocess.CompletedProcess(argv, 0, json.dumps({"result": json.dumps({
                        "recommendation": "GO", "summary": "s", "critical_findings": [], "regression_risks": [],
                        "selected_test_ids": ["ENV-CHECK", "MUTATES"], "selection_rationale": "r"})}), "")
                return real_run(argv, *args, **kwargs)

            with patch.object(mmv, "ROOT", repo), patch.object(mmv.subprocess, "run", side_effect=fake_run), \
                    patch.dict("os.environ", {"DEEPSEEK_API_KEY": "sk-should-not-leak-0000000000"}):
                result = mmv.claude_review_and_retest(manifest_path, catalog_path, output_dir=repo / "validation" / "claude",
                                                      model="claude-fixture")
            tests = {row["test_id"]: row["status"] for row in result["retest"]["tests"]}
            self.assertEqual(tests, {"ENV-CHECK": "PASS", "MUTATES": "PASS"})
            self.assertFalse(result["retest"]["tree_clean_after"])
            self.assertEqual(result["retest"]["modified_paths"], ["fixture.json"])
            self.assertEqual(result["retest"]["status"], "INCONCLUSIVE")

    def test_remote_credentials_never_enter_the_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            self.git(repo, "remote", "set-url", "origin", "https://x-access-token:ghp_" + "B" * 30 + "@github.com/example/private.git")
            manifest = mmv.freeze_candidate(repo, fixtures=[fixture], evidence=[evidence], training_environment="isolated",
                                            fixture_version="v1", output=Path(temp) / "manifest.json")
            self.assertEqual(manifest["repository"], "https://github.com/example/private.git")
            mmv._assert_sanitized({"manifest": manifest})
            with self.assertRaisesRegex(mmv.ValidationError, "Secret-like value"):
                mmv._assert_sanitized({"note": "token ghp_" + "C" * 30})

    def test_symlinked_artifact_is_rejected_even_inside_the_repository(self):
        with tempfile.TemporaryDirectory() as temp:
            repo, fixture, evidence = self.make_repo(Path(temp))
            link = repo / "linked-evidence.json"
            link.symlink_to(evidence)
            self.git(repo, "add", "."); self.git(repo, "commit", "-qm", "link")
            with self.assertRaisesRegex(mmv.ValidationError, "non-symlink"):
                mmv.freeze_candidate(repo, fixtures=[fixture], evidence=[link], training_environment="isolated",
                                     fixture_version="v1", output=Path(temp) / "manifest.json")

    def test_hidden_ground_truth_plurals_and_answer_files_are_rejected(self):
        for name in ("fixtures/oracles/case1.json", "fixtures/answers.json", "fixtures/expected_answers.json",
                     "fixtures/answer-key.json", "fixtures/solutions/ch1.py", "fixtures/ground_truths.json"):
            self.assertTrue(mmv.HIDDEN_GROUND_TRUTH.search(name), name)
        for name in ("fixtures/feature-flags.json", "fixtures/checkout.json", "evidence/run-1.json"):
            self.assertFalse(mmv.HIDDEN_GROUND_TRUTH.search(name), name)


if __name__ == "__main__":
    unittest.main()
