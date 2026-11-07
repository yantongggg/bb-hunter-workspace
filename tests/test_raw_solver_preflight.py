"""The RAW Solver refuses to start Codex when its sandboxed shell cannot run `true`."""
import json
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.raw_solver import (SHELL_PREFLIGHT_REMEDY, CodexRawSolver,
                                classify_shell_preflight, shell_preflight)

NESTED_STDERR = "sandbox-exec: sandbox_apply: Operation not permitted\n"


def result(code, output="", classification=None):
    return {"classification": classification or ("success" if code == 0 else "nonzero_exit"),
            "raw_returncode": code, "output": output}


class ScriptedExecutor:
    """Returns canned executor results; never runs a command."""

    def __init__(self, *results):
        self.results = list(results)
        self.commands = []

    def run(self, command, work, *, timeout=None):
        self.commands.append(command)
        outcome = self.results.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class ClassificationTests(unittest.TestCase):
    def test_each_class(self):
        cases = [
            (result(0), None, "ok"),
            (result(0, "ok\n"), "ok", "ok"),
            (result(71, NESTED_STDERR), None, "sandbox_nesting_unsupported"),
            (result(1, NESTED_STDERR), None, "sandbox_nesting_unsupported"),
            (result(-6, classification="signal"), None, "shell_aborted"),
            (result(134), None, "shell_aborted"),
            (result(127, "bash: not found"), None, "shell_unavailable"),
            (result(0, ""), "ok", "shell_unavailable"),
            (result(0, "token"), "ok", "shell_unavailable"),
            (result(124, classification="timeout"), None, "shell_unavailable"),
        ]
        for value, expected_output, status in cases:
            with self.subTest(value=value, expected_output=expected_output):
                self.assertEqual(classify_shell_preflight(value, expected_output), status)

    def test_stops_at_first_failure_with_remedy(self):
        executor = ScriptedExecutor(result(71, NESTED_STDERR))
        report = shell_preflight(executor, Path("."))
        self.assertEqual(executor.commands, ["true"])
        self.assertEqual(report["status"], "sandbox_nesting_unsupported")
        self.assertFalse(report["ready"])
        self.assertEqual(report["remedy"], SHELL_PREFLIGHT_REMEDY)
        self.assertEqual(report["checks"][0]["exit_code"], 71)

    def test_executor_exception_is_not_ready(self):
        report = shell_preflight(ScriptedExecutor(OSError("sandbox-exec missing")), Path("."))
        self.assertEqual((report["status"], report["ready"]), ("shell_unavailable", False))
        self.assertIn("OSError", report["checks"][0]["output"])

    def test_both_commands_must_pass(self):
        executor = ScriptedExecutor(result(0), result(0, "ok\n"))
        report = shell_preflight(executor, Path("."))
        self.assertEqual(executor.commands, ["true", "echo ok"])
        self.assertEqual((report["status"], report["ready"]), ("ok", True))
        self.assertNotIn("remedy", report)


class SolverFailClosedTests(unittest.TestCase):
    def test_failed_preflight_never_starts_codex(self):
        for failure, status in ((result(71, NESTED_STDERR), "sandbox_nesting_unsupported"),
                                (result(-6, classification="signal"), "shell_aborted"),
                                (result(127), "shell_unavailable")):
            with self.subTest(status=status), \
                    tempfile.TemporaryDirectory(prefix="bb-raw-preflight-") as tmp:
                root = Path(tmp)
                challenge = root / "challenge"
                challenge.mkdir()
                run_dir = root / "run"
                solver = CodexRawSolver(challenge, statement="x", run_dir=run_dir,
                                        executor=ScriptedExecutor(failure))
                with patch.object(CodexRawSolver, "_codex_process") as codex, \
                        patch("bbintel.raw_solver.subprocess.Popen") as popen:
                    receipt = solver.run()
                codex.assert_not_called()
                popen.assert_not_called()
                self.assertEqual(receipt["status"], "failed")
                self.assertEqual(receipt["turn_status"], "not_started")
                self.assertEqual(receipt["reason"], f"shell preflight {status}")
                self.assertEqual(receipt["remedy"], SHELL_PREFLIGHT_REMEDY)
                self.assertEqual((receipt["model_calls"], receipt["tool_calls"]), (0, 0))
                stored = run_dir / "receipt.json"
                self.assertEqual(json.loads(stored.read_text()), receipt)
                self.assertEqual(stored.stat().st_mode & 0o777, 0o600)
                events = [json.loads(line)["event"]
                          for line in (run_dir / "trace.jsonl").read_text().splitlines()]
                self.assertEqual(events, ["preflight_failed"])


@unittest.skipUnless(platform.system() == "Darwin", "macOS Seatbelt only")
class RealSeatbeltPreflightTests(unittest.TestCase):
    """No model and no network: the CLI's --preflight-only path with the real executor."""

    OUTER = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)"]

    def preflight(self, work, prefix=()):
        completed = subprocess.run(
            [*prefix, sys.executable, str(ROOT / "tools" / "raw_solver.py"), str(work),
             "--preflight-only"], capture_output=True, text=True, timeout=60, check=False)
        return completed.returncode, json.loads(completed.stdout)

    def test_direct_and_nested_launch(self):
        with tempfile.TemporaryDirectory(prefix="bb-raw-preflight-real-") as tmp:
            outer = subprocess.run([*self.OUTER, "/usr/bin/true"], capture_output=True,
                                   text=True, timeout=20, check=False)
            code, report = self.preflight(Path(tmp))
            if outer.returncode != 0:
                # This test process is already sandboxed: the preflight must say so.
                self.assertEqual((code, report["status"]), (2, "sandbox_nesting_unsupported"))
                self.skipTest("test runner is already sandboxed; nested case covered above")
            self.assertEqual((code, report["status"]), (0, "ok"), report)
            code, report = self.preflight(Path(tmp), prefix=self.OUTER)
            self.assertEqual((code, report["status"]), (2, "sandbox_nesting_unsupported"), report)
            self.assertEqual(report["checks"][0]["exit_code"], 71)
            self.assertEqual(report["remedy"], SHELL_PREFLIGHT_REMEDY)


if __name__ == "__main__":
    unittest.main()
