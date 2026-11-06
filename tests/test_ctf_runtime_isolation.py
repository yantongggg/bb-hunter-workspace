"""Container isolation contract for generated CTF solvers (no network, no image pulls)."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))

from bbintel import ctf_runtime as runtime


def docker_with_local_busybox() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "image", "inspect", "busybox:latest"], capture_output=True,
                              timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class SolverContainerContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.script = self.tmp / "solve.py"
        self.script.write_text("print('{}')\n")
        self.artifact = self.tmp / "challenge.bin"
        self.artifact.write_bytes(b"\x7fELF")

    def test_docker_command_enforces_isolation_flags(self):
        seen = {}

        def capture(argv, **_kwargs):
            seen["argv"] = argv
            return {"exit_code": 0, "output": "{}", "output_sha256": "", "truncated": False}
        with patch.object(runtime, "_bounded", side_effect=capture):
            runtime.execute_script(self.script, [self.artifact], "pwn", image="bb-test-image")
        argv = seen["argv"]
        joined = " ".join(argv)
        for flag in ("--network none", "--read-only", "--cap-drop ALL", "no-new-privileges",
                     "--pids-limit 64", "--memory 256m", "--user 65534:65534"):
            self.assertIn(flag, joined)
        self.assertNotIn("-e", argv)
        self.assertNotIn("--env", argv)
        self.assertNotIn("--privileged", argv)
        mounts = [argv[i + 1] for i, value in enumerate(argv) if value == "--mount"]
        self.assertEqual(len(mounts), 2)
        self.assertTrue(all(m.startswith("type=bind,") and m.endswith(",readonly") for m in mounts))

    def test_mount_option_injection_is_refused_before_docker_runs(self):
        hostile = self.tmp / "x,src=etc"
        hostile.write_bytes(b"data")
        with patch.object(runtime, "_bounded") as bounded:
            payload, result = runtime.execute_script(self.script, [hostile], "misc")
        self.assertIsNone(payload)
        self.assertEqual(result, {"failure": "artifact_invalid"})
        bounded.assert_not_called()

    def test_solver_script_is_readable_by_the_container_user(self):
        self.assertIn("script.chmod(0o644)", pathlib.Path(runtime.__file__).read_text())

    def test_docker_runs_are_named_and_never_pull(self):
        with patch.object(runtime.subprocess, "Popen", side_effect=OSError("stop")) as popen:
            self.assertEqual(runtime._bounded(["docker", "run", "img", "true"]),
                             {"failure": "tool_unavailable"})
        argv = popen.call_args.args[0]
        self.assertEqual(argv[2], "--name")
        self.assertTrue(argv[3].startswith("bb-ctf-"))
        self.assertEqual(argv[4:6], ["--pull", "never"])


class StaticParserSandboxTests(unittest.TestCase):
    """Untrusted attachments are parsed only inside the container, never on the host."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.artifact = self.tmp / "evidence.bin"
        self.artifact.write_bytes(b"\x00\x01MARKER-sandboxed-strings\x00")

    def test_file_strings_and_exiftool_run_only_in_the_isolated_container(self):
        tools = runtime.FixedTools(self.artifact, "misc", image="bb-test-image")
        for name in ("file", "strings", "metadata"):
            seen = {}

            def capture(argv, **kwargs):
                seen["argv"] = argv
                return {"exit_code": 0, "output": "", "output_sha256": "", "truncated": False}
            with patch.object(runtime, "_bounded", side_effect=capture):
                tools.call(name, "")
            argv = seen["argv"]
            self.assertEqual(argv[:2], ["docker", "run"], name)
            joined = " ".join(argv)
            for flag in ("--network none", "--read-only", "--cap-drop ALL", "--user 65534:65534"):
                self.assertIn(flag, joined, name)
            mount = argv[argv.index("--mount") + 1]
            self.assertTrue(mount.endswith("dst=/challenge/target,readonly"), name)
            host_path = str(self.artifact.resolve())
            self.assertEqual([arg for arg in argv if host_path in arg], [mount], name)
            self.assertEqual(argv[argv.index("bb-test-image") + 1:][-1], "/challenge/target", name)

    def test_missing_image_or_tool_reports_unavailable(self):
        tools = runtime.FixedTools(self.artifact, "misc", image="bb-test-image")
        for code in (125, 126, 127):
            with patch.object(runtime, "_bounded", return_value={"exit_code": code, "output": ""}):
                self.assertEqual(tools.call("metadata", ""), {"failure": "tool_unavailable"})

    @unittest.skipUnless(docker_with_local_busybox(), "docker daemon or local busybox image unavailable")
    def test_strings_really_runs_inside_a_container(self):
        tools = runtime.FixedTools(self.artifact, "misc", image="busybox:latest")
        result = tools.call("strings", "")
        self.assertEqual(result["exit_code"], 0, result)
        self.assertIn("MARKER-sandboxed-strings", result["output"])
        # busybox has no `file`: proves the host's `file` binary is not used as a fallback.
        self.assertEqual(tools.call("file", ""), {"failure": "tool_unavailable"})


class BoundedExecutionTests(unittest.TestCase):
    def test_output_is_capped_in_memory_and_marked_truncated(self):
        result = runtime._bounded([sys.executable, "-c", "import sys; sys.stdout.write('x' * 5_000_000)"],
                                  timeout=30)
        self.assertEqual(result["exit_code"], 0)
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["output"]), runtime.MAX_OUTPUT_BYTES)

    def test_timeout_returns_promptly(self):
        started = time.monotonic()
        result = runtime._bounded([sys.executable, "-c", "import time; time.sleep(60)"], timeout=1)
        self.assertEqual(result, {"failure": "budget_exhausted"})
        self.assertLess(time.monotonic() - started, 15)

    @unittest.skipUnless(docker_with_local_busybox(), "docker daemon or local busybox image unavailable")
    def test_timed_out_container_is_removed_not_orphaned(self):
        label = "bb-ctf-isolation-test=" + str(time.time_ns())
        argv = ["docker", "run", "--rm", "--network", "none", "--label", label,
                "busybox:latest", "sh", "-c", "while true; do sleep 1; done"]
        def remove_leftovers():
            ids = subprocess.run(["docker", "ps", "-aq", "--filter", f"label={label}"],
                                 capture_output=True, text=True, timeout=15).stdout.split()
            if ids:
                subprocess.run(["docker", "rm", "-f", *ids], capture_output=True, timeout=30)
        self.addCleanup(remove_leftovers)
        self.assertEqual(runtime._bounded(argv, timeout=4), {"failure": "budget_exhausted"})
        time.sleep(2)
        running = subprocess.run(["docker", "ps", "-q", "--filter", f"label={label}"],
                                 capture_output=True, text=True, timeout=15).stdout.strip()
        self.assertEqual(running, "", "timed-out solver container is still running")


if __name__ == "__main__":
    unittest.main()
