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


if __name__ == "__main__":
    unittest.main()
