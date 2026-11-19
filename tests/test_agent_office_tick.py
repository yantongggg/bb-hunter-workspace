from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from run_agent_office import ProductionPorts, official_policy_url, tick
from tests.test_office_gate import ready


class FakePorts:
    def __init__(self, *, ambiguous=False, package=None):
        self.ambiguous = ambiguous
        self.package = package
        self.calls = []

    def scout(self, mission):
        self.calls.append("scout")
        return {"platform": "hackerone", "program": "example",
                "policy_url": "https://example.invalid/policy",
                "policy_excerpt": "app.example allowed", "hosts": ["app.example"],
                "ambiguous": ["wildcard"] if self.ambiguous else []}

    def record_scope(self, candidate): self.calls.append("scope")
    def library(self, mission, candidate):
        self.calls.append("library")
        return {"url": "https://example.invalid/note", "published": "2026-11-19",
                "layer": "layer1-sources"}
    def scope_exists(self, candidate):
        self.calls.append("scope_exists")
        return not self.ambiguous
    def hunter(self, candidate):
        self.calls.append("hunter")
        return self.package
    def review(self, package):
        self.calls.append("review")
        return package.get("review")
    def screenshot_check(self, package):
        self.calls.append("screenshot")
        return True


class TickTests(unittest.TestCase):
    def test_scout_waits_for_signed_in_pocket(self):
        candidate = {"platform": "bugcrowd", "program": "etsy",
                     "policy_url": "https://bugcrowd.com/engagements/etsy",
                     "policy_excerpt": "www.etsy.com in scope", "hosts": ["www.etsy.com"],
                     "exclusions": [], "ambiguous": []}
        with patch("scout_pocket.ranked", return_value=[]), \
             patch.object(ProductionPorts, "_claude") as invoke:
            self.assertIsNone(ProductionPorts().scout({}))
            invoke.assert_not_called()
        self.assertFalse(official_policy_url("https://etsy.com/security", "bugcrowd"))
        self.assertFalse(official_policy_url("https://bugcrowd.com/engagements/etsy", "hackerone"))

    def test_claude_cli_envelope_is_unwrapped_with_tools_restricted(self):
        class Result:
            stdout = json.dumps({"is_error": False, "result": '{"case":"one.json"}'})

        with patch("run_agent_office.subprocess.run", return_value=Result()) as run:
            self.assertEqual(ProductionPorts()._claude("choose", tools="WebFetch"),
                             {"case": "one.json"})
        command = run.call_args.args[0]
        self.assertEqual(command[command.index("--tools") + 1], "WebFetch")
        self.assertIn("--no-session-persistence", command)

    def test_claude_structured_output_takes_precedence(self):
        class Result:
            stdout = json.dumps({"is_error": False, "result": "explanation",
                                 "structured_output": {"case": "one.json"}})

        with patch("run_agent_office.subprocess.run", return_value=Result()):
            self.assertEqual(ProductionPorts()._claude("choose", schema={"type": "object"}),
                             {"case": "one.json"})

    def test_ambiguous_policy_blocks_hunter_but_library_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            ports = FakePorts(ambiguous=True)
            output = Path(directory) / "office.json"
            tick({"submit_external": False}, ports, output)
            self.assertEqual(ports.calls, ["scout", "library"])
            desks = json.loads(output.read_text())["desks"]
            self.assertEqual([row["id"] for row in desks],
                             ["scout", "hunter", "library", "reviewer"])
            self.assertTrue(all(set(row) == {"id", "title", "mood", "line", "at"} for row in desks))
            self.assertEqual(desks[1]["mood"], "sleep")
            self.assertIn("wildcard", desks[0]["line"])

    def test_evidence_package_goes_to_review_without_submission(self):
        package, mission = ready()
        mission["submit_external"] = False
        package["report_ref"] = "reports/draft.md"
        with tempfile.TemporaryDirectory() as directory:
            ports = FakePorts(package=package)
            output = Path(directory) / "office.json"
            result = tick(mission, ports, output)
            self.assertEqual(ports.calls,
                             ["scout", "scope", "library", "scope_exists", "hunter", "review", "screenshot"])
            self.assertFalse(result["gate"].allow)
            view = json.loads(output.read_text())
            self.assertEqual(view["schema"], "research-observatory.office.v1")
            self.assertEqual(view["desks"][3]["mood"], "report")
            self.assertNotIn("submit", ports.calls)

    def test_no_package_keeps_found_and_report_off(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "office.json"
            tick({"submit_external": False}, FakePorts(), output)
            self.assertTrue(all(row["mood"] == "sleep" for row in
                                json.loads(output.read_text())["desks"]))

    def test_evidence_without_report_may_show_found_but_not_report(self):
        package, mission = ready()
        mission["submit_external"] = False
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "office.json"
            tick(mission, FakePorts(package=package), output)
            reviewer = json.loads(output.read_text())["desks"][3]
            self.assertEqual(reviewer["mood"], "found")
            self.assertIn("submit_external_grant", reviewer["line"])

    def test_scope_record_failure_keeps_hunter_asleep(self):
        class FailingScope(FakePorts):
            def record_scope(self, candidate):
                self.calls.append("scope")
                raise ValueError("unverified host")

        with tempfile.TemporaryDirectory() as directory:
            ports = FailingScope()
            output = Path(directory) / "office.json"
            tick({"submit_external": False}, ports, output)
            view = json.loads(output.read_text())["desks"]
            self.assertNotIn("hunter", ports.calls)
            self.assertIn("Scope record blocked", view[0]["line"])
            self.assertEqual(view[1]["mood"], "sleep")

    def test_library_runtime_error_does_not_stop_the_tick(self):
        # DeepSeekReviewError is a RuntimeError (locked Keychain under launchd).
        class LockedLibrary(FakePorts):
            def library(self, mission, candidate):
                self.calls.append("library")
                raise RuntimeError("Keychain unavailable")

        with tempfile.TemporaryDirectory() as directory:
            ports = LockedLibrary()
            output = Path(directory) / "office.json"
            tick({"submit_external": False}, ports, output)
            view = json.loads(output.read_text())["desks"]
            self.assertIn("hunter", ports.calls)
            self.assertIn("Source check blocked: RuntimeError", view[2]["line"])

    def test_hunter_failure_is_shown_and_review_never_runs(self):
        # A missing `claude` binary or a failed executor must not crash the tick.
        class BrokenHunter(FakePorts):
            def hunter(self, candidate):
                self.calls.append("hunter")
                raise FileNotFoundError("claude")

        with tempfile.TemporaryDirectory() as directory:
            ports = BrokenHunter()
            output = Path(directory) / "office.json"
            result = tick({"submit_external": False}, ports, output)
            view = json.loads(output.read_text())["desks"]
            self.assertNotIn("review", ports.calls)
            self.assertIsNone(result["package"])
            self.assertEqual(view[1]["mood"], "sleep")
            self.assertIn("Hunter blocked: FileNotFoundError", view[1]["line"])
            self.assertEqual(view[3]["line"], "No candidate package to review")

    def test_library_does_not_reingest_a_known_source_url(self):
        candidate = {"program": "example", "source_note": {
            "url": "https://example.com/writeup", "published": "2026-11-19"}}
        known = [{"id": "SRC-001", "title": "Writeup", "url": "https://example.com/writeup",
                  "published": "2026-11-19"}]
        with patch("bbintel.knowledge.sources", return_value=known), \
             patch("bbintel.ingest.ingest_source") as ingest, \
             patch("bbintel.deepseek_reviewer.DeepSeekClient") as client:
            source = ProductionPorts().library({}, candidate)
        ingest.assert_not_called()
        client.assert_not_called()
        self.assertEqual(source["url"], "https://example.com/writeup")
        self.assertEqual(source["layer"], "layer1-sources")

    def test_hunter_returns_draft_from_run_results(self):
        """hunter() reads the latest run and returns a draft observation instead of None."""
        import datetime
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        candidate = {
            "platform": "bugcrowd", "program": "test-prog",
            "hosts": ["api.test-prog.com"],
            "policy_url": "https://bugcrowd.com/engagements/test-prog",
            "policy_excerpt": "api.test-prog.com is in scope",
            "source_mode": "authenticated_browser",
        }
        fake_result = json.dumps({
            "case_file": "AUTHZ-001.json", "case_id": "AUTHZ-001",
            "title": "Cross-account read denied",
            "actor": "account-A", "method": "GET",
            "path": "/api/accounts/B/data",
            "utc": "2026-11-20T00:00:00+00:00",
            "verdict": "FAIL", "status": 200,
        })
        fake_case = json.dumps({
            "id": "AUTHZ-001", "title": "Cross-account read denied",
            "category": "api-authz-hunter", "actor": "account-A",
            "request": {"method": "GET", "path": "/api/accounts/B/data"},
            "assert": {"status": [403, 404]},
        })
        with tempfile.TemporaryDirectory() as root:
            root_path = Path(root)
            cases_dir = root_path / "platforms/bugcrowd/test-prog/cases"
            cases_dir.mkdir(parents=True)
            (cases_dir / "AUTHZ-001.json").write_text(fake_case)
            runs_dir = root_path / "platforms/bugcrowd/test-prog/runs" / stamp
            runs_dir.mkdir(parents=True)
            (runs_dir / "results.jsonl").write_text(fake_result + "\n")

            with patch("bbintel.core.target_dir",
                       return_value=root_path / "platforms/bugcrowd/test-prog"), \
                 patch.object(ProductionPorts, "_claude",
                              return_value={"case": "AUTHZ-001.json"}), \
                 patch("subprocess.run"):
                package = ProductionPorts().hunter(candidate)

        self.assertIsNotNone(package)
        self.assertEqual(package["hypothesis"]["id"], "AUTHZ-001")
        self.assertEqual(package["claim"],
                         "Cross-account read denied: HTTP 200 (verdict FAIL)")
        self.assertIn("FAIL", package["claim"])
        self.assertEqual(package["target"]["bug_class"], "api-authz-hunter")
        self.assertFalse(package["evidence"]["evidence_gate_passed"])
        self.assertIsNotNone(package["evidence"]["replayable_poc"])

    def test_hunter_generates_case_when_cases_dir_empty(self):
        """When cases/ is empty, hunter() asks Claude to generate one and writes it."""
        import datetime
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        candidate = {
            "platform": "bugcrowd", "program": "test-prog",
            "hosts": ["api.test-prog.com"],
            "policy_url": "https://bugcrowd.com/engagements/test-prog",
            "policy_excerpt": "api.test-prog.com is in scope",
            "source_mode": "authenticated_browser",
        }
        generated_case = {
            "id": "GEN-001", "title": "API surface probe",
            "category": "api-surface-mapper", "actor": "unauthenticated",
            "preconditions": "none", "invariant": "must return 200",
            "host": "api.test-prog.com",
            "request": {"method": "GET", "path": "/", "headers": {}, "body": None},
            "assert": {"status": [200]},
        }
        fake_result = json.dumps({
            "case_file": "GEN-001.json", "case_id": "GEN-001",
            "title": "API surface probe", "actor": "unauthenticated",
            "method": "GET", "path": "/", "utc": "2026-11-20T00:00:00+00:00",
            "verdict": "PASS", "status": 200,
        })
        with tempfile.TemporaryDirectory() as root:
            root_path = Path(root)
            cases_dir = root_path / "platforms/bugcrowd/test-prog/cases"
            cases_dir.mkdir(parents=True)
            # Empty cases dir — no JSON files
            runs_dir = root_path / "platforms/bugcrowd/test-prog/runs" / stamp
            runs_dir.mkdir(parents=True)
            (runs_dir / "results.jsonl").write_text(fake_result + "\n")

            claude_calls = []
            def fake_claude(prompt, *, tools="", schema=None):
                claude_calls.append(prompt[:40])
                return generated_case  # first call generates the case

            with patch("bbintel.core.target_dir",
                       return_value=root_path / "platforms/bugcrowd/test-prog"), \
                 patch.object(ProductionPorts, "_claude", side_effect=fake_claude), \
                 patch("subprocess.run"):
                package = ProductionPorts().hunter(candidate)

            # Case file must have been written (checked inside the tempdir context)
            self.assertTrue((cases_dir / "GEN-001.json").is_file())
            # Package returned with the generated case's data
            self.assertIsNotNone(package)
            self.assertEqual(package["hypothesis"]["id"], "GEN-001")

    def test_hunter_returns_none_when_no_runs_dir(self):
        """hunter() returns None when the case ran but produced no runs directory."""
        candidate = {
            "platform": "bugcrowd", "program": "test-prog",
            "hosts": ["api.test-prog.com"],
            "policy_url": "https://bugcrowd.com/engagements/test-prog",
        }
        fake_case = json.dumps({
            "id": "BASE-001", "title": "Home", "category": "api-surface-mapper",
            "request": {"method": "GET", "path": "/"}, "assert": {"status": [200]},
        })
        with tempfile.TemporaryDirectory() as root:
            root_path = Path(root)
            cases_dir = root_path / "platforms/bugcrowd/test-prog/cases"
            cases_dir.mkdir(parents=True)
            (cases_dir / "BASE-001.json").write_text(fake_case)
            # No runs/ directory created

            with patch("bbintel.core.target_dir",
                       return_value=root_path / "platforms/bugcrowd/test-prog"), \
                 patch.object(ProductionPorts, "_claude",
                              return_value={"case": "BASE-001.json"}), \
                 patch("subprocess.run"):
                package = ProductionPorts().hunter(candidate)

        self.assertIsNone(package)


if __name__ == "__main__":
    unittest.main()
