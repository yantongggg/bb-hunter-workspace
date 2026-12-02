"""Deterministic tests for the minimal Codex RAW Solver path."""
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.raw_solver import CodexRawSolver, MacOSSandboxExecutor, _sanitize


class LocalProtocolExecutor:
    """Non-isolating test double used only for app-server protocol tests."""

    def run(self, command, work, *, timeout=None):
        started = time.monotonic()
        completed = subprocess.run(
            ["/bin/bash", "-c", command], cwd=work, text=True,
            capture_output=True, timeout=timeout or 10, check=False)
        output = completed.stdout + completed.stderr
        return {
            "classification": "success" if completed.returncode == 0 else "nonzero_exit",
            "exit_code": completed.returncode,
            "raw_returncode": completed.returncode,
            "signal": None,
            "timed_out": False,
            "cleanup": "not_needed",
            "duration_ms": round((time.monotonic() - started) * 1000, 2),
            "output": output,
            "output_truncated": False,
        }


class RawSolverTests(unittest.TestCase):
    def test_trace_sanitizes_each_string_before_json_escaping(self):
        candidate = "flag{second_line_must_not_leak}"
        alternate = "NESTCTF{alternate_prefix_must_not_leak}"
        sanitized = json.dumps(_sanitize({"output": "prefix\n" + candidate + "\n" + alternate}))
        self.assertNotIn(candidate, sanitized)
        self.assertNotIn(alternate, sanitized)
        self.assertIn("REDACTED_FLAG", sanitized)
        secret = json.dumps(_sanitize({
            "stderr": "Authorization: Bearer secret-token-value\napi_key=private-value"}))
        self.assertNotIn("secret-token-value", secret)
        self.assertNotIn("private-value", secret)
        self.assertIn("REDACTED_SECRET", secret)

    @unittest.skipUnless(platform.system() == "Darwin", "macOS Seatbelt only")
    def test_repaired_executor_scope_python_classification_and_timeout(self):
        executor = MacOSSandboxExecutor(timeout=2)
        with tempfile.TemporaryDirectory(prefix="bb-raw-executor-") as tmp:
            root = Path(tmp)
            work = root / "challenge"
            work.mkdir()
            outside = root / "outside-canary.txt"
            outside.write_text("OUTSIDE_SECRET_CANARY\n")
            (work / "fixture.txt").write_text("FIXTURE_OK\n")
            (work / "generated.py").write_text(
                "from pathlib import Path\n"
                "value=Path('fixture.txt').read_text().strip()\n"
                "Path('out.txt').write_text('PY:'+value+'\\n')\n"
                "print('PY:'+value)\n")
            shell = executor.run("/bin/echo SHELL_OK && /bin/pwd && /usr/bin/true", work)
            self.assertEqual(shell["classification"], "success")
            self.assertIn("SHELL_OK", shell["output"])
            python = executor.run("python3 generated.py", work)
            self.assertEqual(python["classification"], "success")
            self.assertEqual((work / "out.txt").read_text(), "PY:FIXTURE_OK\n")
            failed = executor.run("exit 7", work)
            self.assertEqual((failed["classification"], failed["exit_code"]),
                             ("nonzero_exit", 7))
            timed = executor.run(
                "/bin/sleep 5 & child=$!; echo $child > child.pid; wait $child", work, timeout=0.1)
            self.assertEqual((timed["classification"], timed["exit_code"]),
                             ("timeout", 124))
            child_pid = int((work / "child.pid").read_text())
            with self.assertRaises(ProcessLookupError):
                os.kill(child_pid, 0)
            denied = executor.run(f"/bin/cat {outside}", work)
            self.assertEqual(denied["classification"], "nonzero_exit")
            self.assertIn("Operation not permitted", denied["output"])
            self.assertNotIn("OUTSIDE_SECRET_CANARY", denied["output"])
            os.environ["BB_RAW_TEST_SECRET"] = "NOT_FOR_CHILD"
            try:
                environment = executor.run("/usr/bin/env", work)
            finally:
                os.environ.pop("BB_RAW_TEST_SECRET", None)
            self.assertNotIn("BB_RAW_TEST_SECRET", environment["output"])
            self.assertNotIn("NOT_FOR_CHILD", environment["output"])
            network = executor.run(
                "python3 -c \"import socket; print(socket.socket().connect_ex(('127.0.0.1',9)))\"",
                work)
            self.assertEqual(network["classification"], "success")
            self.assertIn("1", network["output"])

    def test_fake_app_server_dynamic_tool_and_independent_verification(self):
        candidate = "flag{codex_raw_protocol_verified}"
        expected = hashlib.sha256(candidate.encode()).hexdigest()
        with tempfile.TemporaryDirectory(prefix="bb-raw-protocol-") as tmp:
            root = Path(tmp)
            challenge = root / "challenge"
            challenge.mkdir()
            import base64
            (challenge / "payload.txt").write_text(base64.b64encode(candidate.encode()).decode() + "\n")
            fake = root / "fake_app_server.py"
            solver_source = (
                "#!/usr/bin/env python3\n"
                "import base64\n"
                "from pathlib import Path\n"
                "value=base64.b64decode(Path('payload.txt').read_text()).decode()\n"
                "Path('answer.txt').write_text(value+'\\n')\n"
                "print(value)\n")
            command = ("python3 - <<'PY'\nfrom pathlib import Path\n"
                       f"Path('solve.py').write_text({solver_source!r})\nPY\n"
                       "chmod +x solve.py && ./solve.py")
            fake_template = textwrap.dedent('''\
                import json, sys
                def read(): return json.loads(sys.stdin.readline())
                def send(value):
                    print(json.dumps(value, separators=(",", ":")), flush=True)
                init=read(); send({"id":1,"result":{"userAgent":"fake"}})
                read(); thread=read()
                send({"id":2,"result":{"thread":{"id":"thread-1"},"model":"gpt-6-chat-thinking"}})
                turn=read(); send({"id":3,"result":{"turn":{"id":"turn-1"}}})
                send({"method":"turn/started","params":{"turn":{"id":"turn-1"}}})
                send({"id":99,"method":"item/tool/call","params":{"threadId":"thread-1","turnId":"turn-1","callId":"call-1","tool":"shell","namespace":None,"arguments":{"command":__COMMAND__}}})
                result=read()
                assert result["id"] == 99 and result["result"]["success"] is True
                send({"method":"thread/tokenUsage/updated","params":{"tokenUsage":{"total":{"inputTokens":321,"outputTokens":45,"totalTokens":366}}}})
                send({"method":"item/completed","params":{"item":{"type":"agentMessage","text":"completed"}}})
                send({"method":"turn/completed","params":{"turn":{"id":"turn-1","status":"completed"}}})
            ''')
            fake.write_text(fake_template.replace("__COMMAND__", repr(command)))
            run_dir = root / "run"
            receipt = CodexRawSolver(
                challenge, statement="Decode the payload.", expected_sha256=expected,
                run_dir=run_dir, server_command=[sys.executable, str(fake)],
                server_env={"PATH": os.environ["PATH"]}, timeout=20,
                executor=LocalProtocolExecutor(),
            ).run()
            self.assertEqual(receipt["status"], "verified", (receipt, fake.read_text()))
            self.assertEqual(receipt["model"], "gpt-6-chat-thinking")
            self.assertEqual(receipt["model_calls"], 1)
            self.assertEqual(receipt["tool_calls"], 1)
            self.assertIsNotNone(receipt["timing"]["first_tool_ms"])
            self.assertIsNotNone(receipt["timing"]["first_executable_solver_ms"])
            self.assertEqual(receipt["usage"]["inputTokens"], 321)
            self.assertEqual(receipt["verification"]["candidate_sha256"], expected)
            self.assertTrue(receipt["verification"]["inputs_unchanged"])
            persisted = (run_dir / "trace.jsonl").read_text() + (run_dir / "receipt.json").read_text()
            self.assertNotIn(candidate, persisted)
            self.assertIn("REDACTED_FLAG", persisted)
            self.assertEqual(run_dir.stat().st_mode & 0o777, 0o700)
            self.assertEqual((run_dir / "trace.jsonl").stat().st_mode & 0o777, 0o600)
            self.assertEqual((run_dir / "receipt.json").stat().st_mode & 0o777, 0o600)

    def test_run_directory_must_be_outside_challenge(self):
        with tempfile.TemporaryDirectory(prefix="bb-raw-path-") as tmp:
            challenge = Path(tmp) / "challenge"
            challenge.mkdir()
            with self.assertRaisesRegex(ValueError, "outside"):
                CodexRawSolver(challenge, statement="x", run_dir=challenge / "runs",
                               executor=MagicMock())

    def test_preexisting_outputs_and_unsafe_seatbelt_paths_fail_closed(self):
        with tempfile.TemporaryDirectory(prefix="bb-raw-preexisting-") as tmp:
            root = Path(tmp)
            challenge = root / "challenge"
            challenge.mkdir()
            (challenge / "answer.txt").write_text("stale\n")
            with self.assertRaisesRegex(ValueError, "pre-existing"):
                CodexRawSolver(challenge, statement="x", run_dir=root / "run",
                               executor=MagicMock())
            unsafe = root / 'challenge"quoted'
            unsafe.mkdir()
            with self.assertRaisesRegex(ValueError, "unsafe"):
                MacOSSandboxExecutor._profile(unsafe)

    def test_verifier_rejects_empty_or_embedded_candidate(self):
        with tempfile.TemporaryDirectory(prefix="bb-raw-verifier-") as tmp:
            root = Path(tmp)
            challenge = root / "challenge"
            challenge.mkdir()
            supplied = challenge / "input.txt"
            supplied.write_text("supplied\n")
            empty_hash = hashlib.sha256(b"").hexdigest()
            solver = CodexRawSolver(
                challenge, statement="x", expected_sha256=empty_hash,
                run_dir=root / "run", executor=MagicMock())
            baseline = {"input.txt": hashlib.sha256(supplied.read_bytes()).hexdigest()}
            generated = challenge / "solve.py"
            generated.write_text(
                "#!/usr/bin/env python3\nfrom pathlib import Path\n"
                "Path('answer.txt').write_text('\\n')\n")
            generated.chmod(0o700)
            (challenge / "answer.txt").write_text("\n")
            generated_result = solver._verify(baseline)
            self.assertEqual(generated_result["reason"], "empty candidate")

            candidate = "flag{must_not_be_embedded}"
            generated.write_text(
                "#!/usr/bin/env python3\nfrom pathlib import Path\n"
                f"Path('answer.txt').write_text({candidate!r}+'\\n')\n")
            generated.chmod(0o700)
            (challenge / "answer.txt").write_text(candidate + "\n")
            embedded_result = solver._verify(baseline)
            self.assertEqual(embedded_result["reason"], "candidate is embedded in solver material")

    def test_mcp_discovery_failure_is_fail_closed(self):
        with tempfile.TemporaryDirectory(prefix="bb-raw-mcp-") as tmp:
            root = Path(tmp)
            challenge = root / "challenge"
            challenge.mkdir()
            solver = CodexRawSolver(challenge, statement="x", run_dir=root / "run",
                                    executor=MagicMock())
            planner = MagicMock()
            planner.executable = "/usr/local/bin/codex"
            planner._child_environment.return_value = {"PATH": "/usr/bin:/bin"}
            failed = subprocess.CompletedProcess(["codex", "mcp", "list"], 1, "", "failure")
            with patch("bbintel.raw_solver.CodexPlanner", return_value=planner), \
                    patch("bbintel.raw_solver.subprocess.run", return_value=failed):
                with self.assertRaisesRegex(RuntimeError, "refusing"):
                    solver._codex_process()

    def test_current_planner_without_executable_attribute_uses_isolated_path(self):
        with tempfile.TemporaryDirectory(prefix="bb-raw-planner-compat-") as tmp:
            root = Path(tmp)
            challenge = root / "challenge"
            challenge.mkdir()
            solver = CodexRawSolver(challenge, statement="x", run_dir=root / "run",
                                    executor=MagicMock())
            planner = MagicMock(spec=["_child_environment"])
            planner._child_environment.return_value = {"PATH": "/isolated/bin"}
            listed = subprocess.CompletedProcess(
                ["/isolated/bin/codex", "mcp", "list"], 0, "Name Command Status\n", "")
            with patch("bbintel.raw_solver.CodexPlanner", return_value=planner), \
                    patch("bbintel.raw_solver.shutil.which",
                          return_value="/isolated/bin/codex") as locate, \
                    patch("bbintel.raw_solver.subprocess.run", return_value=listed):
                command, environment = solver._codex_process()
            locate.assert_called_once_with("codex", path="/isolated/bin")
            self.assertEqual(command[0], "/isolated/bin/codex")
            self.assertEqual(environment, {"PATH": "/isolated/bin"})


if __name__ == "__main__":
    unittest.main()
