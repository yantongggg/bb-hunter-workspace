"""Minimal GPT/Codex RAW CTF solver with a single sandboxed shell tool."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import queue
import re
import resource
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .agent_runner import CodexPlanner


_FLAG = re.compile(
    r"(?i)\b[A-Za-z0-9_-]{0,32}(?:flag|ctf)[A-Za-z0-9_-]{0,32}\{[^}\r\n]{1,256}\}")
_SECRET_ASSIGNMENT = re.compile(
    r'''(?ix)(\b(?:access_token|refresh_token|api[_-]?key|cookie)\b\s*[:=]\s*["']?)([^"'\s,;]+)''')
_BEARER = re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/-]+=*)")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SYSTEM_READ_ROOTS = (
    "/usr", "/bin", "/sbin", "/System", "/Library", "/opt/homebrew",
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _redact(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        value = match.group(0)
        return f"<REDACTED_FLAG sha256={_sha256(value.encode())}>"
    text = _FLAG.sub(replace, text)

    def replace_assignment(match: re.Match[str]) -> str:
        value = match.group(2)
        return f"{match.group(1)}<REDACTED_SECRET sha256={_sha256(value.encode())}>"

    def replace_bearer(match: re.Match[str]) -> str:
        value = match.group(1)
        return f"Bearer <REDACTED_SECRET sha256={_sha256(value.encode())}>"

    return _SECRET_ASSIGNMENT.sub(replace_assignment, _BEARER.sub(replace_bearer, text))


def _sanitize(value: Any) -> Any:
    """Redact strings before JSON escaping so newlines cannot defeat word boundaries."""
    if isinstance(value, str):
        return _redact(value)
    if isinstance(value, dict):
        return {key: _sanitize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize(item) for item in value]
    return value


class MacOSSandboxExecutor:
    """Execute one shell command in a deny-by-default macOS Seatbelt profile."""

    def __init__(self, *, timeout: float = 60.0, max_output: int = 20_000):
        if platform.system() != "Darwin":
            raise RuntimeError("RAW Solver currently requires the verified macOS Seatbelt executor")
        if not Path("/usr/bin/sandbox-exec").is_file():
            raise RuntimeError("sandbox-exec is unavailable")
        self.timeout = timeout
        self.max_output = max_output

    @staticmethod
    def _limits() -> None:
        resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
        resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024 * 1024, 16 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))

    @staticmethod
    def _profile(work: Path) -> str:
        if any(character in str(work) for character in ('"', "\\", "\r", "\n")):
            raise ValueError("challenge path contains characters unsafe for a Seatbelt literal")
        reads = " ".join(f'(subpath "{root}")' for root in _SYSTEM_READ_ROOTS)
        return f'''(version 1)
(deny default)
(allow process-exec)
(allow process-fork)
(allow sysctl-read)
(allow file-read-metadata)
(allow file-read-data (literal "/"))
(allow file-read* (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom"))
(allow file-write* (literal "/dev/null"))
(allow file-read* {reads} (subpath "{work}"))
(allow file-write* (subpath "{work}"))
(deny network*)'''

    def run(self, command: str, work: Path, *, timeout: float | None = None) -> dict[str, Any]:
        work = work.resolve(strict=True)
        task_tmp = work / ".bb-raw-tmp"
        task_tmp.mkdir(exist_ok=True)
        env = {
            "PATH": "/Library/Developer/CommandLineTools/usr/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            "HOME": str(work), "LANG": "C.UTF-8", "TMPDIR": str(task_tmp),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        argv = ["/usr/bin/sandbox-exec", "-p", self._profile(work),
                "/bin/bash", "-c", command]
        started = time.monotonic()
        proc = subprocess.Popen(
            argv, cwd=work, env=env, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, start_new_session=True, preexec_fn=self._limits,
        )
        timed_out, cleanup = False, "not_needed"
        try:
            stdout, stderr = proc.communicate(timeout=timeout or self.timeout)
        except subprocess.TimeoutExpired:
            timed_out, cleanup = True, "sigterm_process_group"
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                stdout, stderr = proc.communicate(timeout=0.5)
            except subprocess.TimeoutExpired:
                cleanup = "sigkill_process_group"
                os.killpg(proc.pid, signal.SIGKILL)
                stdout, stderr = proc.communicate(timeout=1.0)
        code = proc.returncode
        if timed_out:
            classification, exposed = "timeout", 124
        elif code < 0:
            classification, exposed = "signal", code
        elif code:
            classification, exposed = "nonzero_exit", code
        else:
            classification, exposed = "success", 0
        output = stdout + stderr
        return {
            "classification": classification, "exit_code": exposed,
            "raw_returncode": code, "signal": -code if code < 0 else None,
            "timed_out": timed_out, "cleanup": cleanup,
            "duration_ms": round((time.monotonic() - started) * 1000, 2),
            "output": output[:self.max_output],
            "output_truncated": len(output) > self.max_output,
        }


SHELL_PREFLIGHT_REMEDY = ("launch the solver from an unsandboxed terminal; "
                          "do not disable or weaken the sandbox")
_PREFLIGHT_COMMANDS = (("true", None), ("echo ok", "ok"))


def classify_shell_preflight(result: dict[str, Any], expected_output: str | None = None) -> str:
    """Name why a harmless command failed in the solver's own sandboxed shell."""
    code = result.get("raw_returncode")
    output = str(result.get("output") or "")
    if (result.get("classification") == "success" and code == 0 and
            (expected_output is None or expected_output in output.split())):
        return "ok"
    # Seatbelt cannot apply a profile inside an already-sandboxed parent (EX_OSERR).
    if code == 71 or "sandbox_apply" in output:
        return "sandbox_nesting_unsupported"
    if code in (-signal.SIGABRT, 128 + signal.SIGABRT):
        return "shell_aborted"
    return "shell_unavailable"


def shell_preflight(executor: Any, work: Path) -> dict[str, Any]:
    """Run `true` then `echo ok` through the solver's executor; fail closed on the first miss."""
    checks = []
    for command, expected in _PREFLIGHT_COMMANDS:
        try:
            result = executor.run(command, work, timeout=10)
        except Exception as exc:  # an executor that cannot start is not ready
            result = {"classification": "error", "raw_returncode": None,
                      "output": f"{type(exc).__name__}: {exc}"}
        status = classify_shell_preflight(result, expected)
        checks.append({"command": command, "status": status,
                       "exit_code": result.get("raw_returncode"),
                       "output": _redact(str(result.get("output") or ""))[:300]})
        if status != "ok":
            return {"status": status, "ready": False,
                    "remedy": SHELL_PREFLIGHT_REMEDY, "checks": checks}
    return {"status": "ok", "ready": True, "checks": checks}


class CodexRawSolver:
    """Drive one Codex app-server turn and service only its dynamic shell tool."""

    def __init__(
        self, challenge_dir: Path, *, statement: str,
        model: str = "gpt-6-chat-thinking", reasoning_effort: str = "high",
        expected_sha256: str | None = None, max_tools: int = 20,
        timeout: float = 1200.0, command_timeout: float = 60.0,
        run_dir: Path | None = None, executor: MacOSSandboxExecutor | Any | None = None,
        server_command: list[str] | None = None, server_env: dict[str, str] | None = None,
    ):
        self.challenge_dir = challenge_dir.resolve(strict=True)
        if not self.challenge_dir.is_dir():
            raise ValueError("challenge_dir must be a directory")
        if expected_sha256 is not None and not _SHA256.fullmatch(expected_sha256):
            raise ValueError("expected_sha256 must be 64 lowercase hexadecimal characters")
        self.statement = statement
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.expected_sha256 = expected_sha256
        self.max_tools = max_tools
        self.timeout = timeout
        self.executor = executor or MacOSSandboxExecutor(timeout=command_timeout)
        existing_outputs = [name for name in ("solve.py", "answer.txt")
                            if (self.challenge_dir / name).exists()]
        if existing_outputs:
            raise ValueError("challenge directory must not contain pre-existing solver outputs: "
                             + ", ".join(existing_outputs))
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        default_run = self.challenge_dir.parent / ".bb-raw-runs" / self.challenge_dir.name / timestamp
        self.run_dir = (run_dir or default_run).resolve()
        if self.run_dir == self.challenge_dir or self.challenge_dir in self.run_dir.parents:
            raise ValueError("run_dir must be outside the model-writable challenge directory")
        self.run_dir.mkdir(parents=True, exist_ok=False)
        os.chmod(self.run_dir, 0o700)
        self.trace_path = self.run_dir / "trace.jsonl"
        self.server_command = server_command
        self.server_env = server_env
        self._started = 0.0
        self._tool_calls = 0
        self._model_calls = 0
        self._first_tool_ms: float | None = None
        self._first_solver_ms: float | None = None

    def _trace(self, event: str, **fields: Any) -> None:
        safe = _sanitize(fields)
        row = {"elapsed_ms": round((time.monotonic() - self._started) * 1000, 1),
               "event": event, **safe}
        with self.trace_path.open("a") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        os.chmod(self.trace_path, 0o600)

    def _codex_process(self) -> tuple[list[str], dict[str, str]]:
        if self.server_command is not None:
            return self.server_command, dict(self.server_env or os.environ)
        existing = CodexPlanner(timeout=int(self.timeout), model=self.model)
        env = existing._child_environment()
        executable = getattr(existing, "executable", None) or shutil.which(
            "codex", path=env.get("PATH"))
        if not executable:
            raise RuntimeError("Codex CLI is unavailable in the isolated child environment")
        mcp = subprocess.run([executable, "mcp", "list"], env=env,
                             text=True, capture_output=True, timeout=10, check=False)
        if mcp.returncode != 0:
            raise RuntimeError("cannot enumerate MCP configuration; refusing to start RAW Solver")
        names = []
        for line in mcp.stdout.splitlines()[1:]:
            name = line.split(maxsplit=1)[0] if line.strip() else ""
            if not name:
                continue
            if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
                raise RuntimeError("unsafe MCP server name; refusing to start RAW Solver")
            names.append(name)
        cmd = [executable, "app-server", "--listen", "stdio://", "--strict-config",
               "--disable", "apps", "--disable", "plugins", "--disable", "multi_agent",
               "--disable", "shell_tool", "--disable", "browser_use",
               "--disable", "computer_use", "--disable", "in_app_browser",
               "--disable", "image_generation", "--disable", "view_image",
               "--disable", "workspace_dependencies", "--disable", "hooks",
               "--disable", "skill_search", "--disable", "tool_suggest",
               "--disable", "recommended_plugins", "--disable", "remote_plugin",
               "-c", 'web_search="disabled"', "-c", "plugins._default.enabled=false"]
        for name in names:
            # Names are restricted above so the dotted override targets the existing
            # entry. Quoting the segment makes Codex treat the quotes as part of the
            # key and creates an invalid, transport-less MCP entry.
            cmd.extend(["-c", f"mcp_servers.{name}.enabled=false"])
        return cmd, env

    @staticmethod
    def _baseline(root: Path) -> dict[str, str]:
        result = {}
        for path in sorted(root.rglob("*")):
            if path.is_file() and ".bb-raw-tmp" not in path.parts:
                result[str(path.relative_to(root))] = _sha256(path.read_bytes())
        return result

    def _verify(self, baseline: dict[str, str]) -> dict[str, Any]:
        solver = self.challenge_dir / "solve.py"
        answer = self.challenge_dir / "answer.txt"
        unchanged = all((self.challenge_dir / rel).is_file() and
                        _sha256((self.challenge_dir / rel).read_bytes()) == digest
                        for rel, digest in baseline.items())
        if not solver.is_file() or not os.access(solver, os.X_OK) or not answer.is_file():
            return {"status": "failed", "reason": "missing executable solve.py or answer.txt",
                    "inputs_unchanged": unchanged}
        candidate = answer.read_text(errors="replace").strip()
        if not candidate:
            return {"status": "failed", "reason": "empty candidate",
                    "inputs_unchanged": unchanged}
        candidate_hash = _sha256(candidate.encode())
        for path in self.challenge_dir.rglob("*"):
            if not path.is_file() or path == answer or ".bb-raw-tmp" in path.parts:
                continue
            if candidate.encode() and candidate.encode() in path.read_bytes():
                return {"status": "failed", "reason": "candidate is embedded in solver material",
                        "candidate_sha256": candidate_hash, "inputs_unchanged": unchanged}
        with tempfile.TemporaryDirectory(prefix="bb-raw-verify-") as tmp:
            verify_root = Path(tmp)
            for path in self.challenge_dir.rglob("*"):
                if not path.is_file() or path == answer or ".bb-raw-tmp" in path.parts:
                    continue
                target = verify_root / path.relative_to(self.challenge_dir)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
            verify_solver = verify_root / "solve.py"
            verify_solver.chmod(verify_solver.stat().st_mode | 0o100)
            execution = self.executor.run("./solve.py", verify_root)
            regenerated = verify_root / "answer.txt"
            regenerated_hash = (_sha256(regenerated.read_text(errors="replace").strip().encode())
                                if regenerated.is_file() else None)
        reproduced = execution["classification"] == "success" and regenerated_hash == candidate_hash
        expected = self.expected_sha256 is not None and candidate_hash == self.expected_sha256
        status = "verified" if reproduced and expected and unchanged else (
            "candidate_unverified" if reproduced and self.expected_sha256 is None and unchanged else "failed")
        return {
            "status": status, "candidate_sha256": candidate_hash,
            "regenerated_sha256": regenerated_hash, "expected_sha256": self.expected_sha256,
            "reproduced": reproduced, "expected_match": expected,
            "inputs_unchanged": unchanged,
            "verification_execution": {key: value for key, value in execution.items() if key != "output"},
        }

    def _preflight_failure(self, preflight: dict[str, Any]) -> dict[str, Any]:
        receipt = {
            "status": "failed", "turn_status": "not_started",
            "reason": f"shell preflight {preflight['status']}",
            "remedy": preflight["remedy"], "preflight": preflight,
            "requested_model": self.model, "model": None,
            "model_calls": 0, "tool_calls": 0,
            "review": {"claude": "PENDING"},
        }
        (self.run_dir / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        os.chmod(self.run_dir / "receipt.json", 0o600)
        self._trace("preflight_failed", preflight=preflight)
        return receipt

    def run(self) -> dict[str, Any]:
        baseline = self._baseline(self.challenge_dir)
        self._started = time.monotonic()
        # Before Codex starts: a shell that cannot run `true` would burn the model's turns.
        preflight = shell_preflight(self.executor, self.challenge_dir)
        if not preflight["ready"]:
            return self._preflight_failure(preflight)
        command, env = self._codex_process()
        self._started = time.monotonic()
        self._trace("run_started", model=self.model, reasoning_effort=self.reasoning_effort,
                    max_tools=self.max_tools, timeout_seconds=self.timeout,
                    baseline_files=baseline, command=[Path(command[0]).name, *command[1:]])
        proc = subprocess.Popen(command, cwd=self.challenge_dir, env=env, text=True,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, bufsize=1, close_fds=True)
        messages: queue.Queue[tuple[str, str | None]] = queue.Queue()

        def pump(kind: str, stream: Any) -> None:
            try:
                for stream_line in stream:
                    messages.put((kind, stream_line))
            finally:
                messages.put((kind, None))

        stdout_thread = threading.Thread(target=pump, args=("stdout", proc.stdout), daemon=True)
        stderr_thread = threading.Thread(target=pump, args=("stderr", proc.stderr), daemon=True)
        stdout_thread.start()
        stderr_thread.start()
        request_id, thread_id, turn_id = 1, None, None
        model_used, final_text, turn_status = None, "", "failed"
        turn_error: Any = None
        usage: dict[str, Any] = {}
        stderr_tail = ""

        def send(value: dict[str, Any]) -> None:
            assert proc.stdin is not None
            proc.stdin.write(json.dumps(value, separators=(",", ":")) + "\n")
            proc.stdin.flush()

        send({"id": request_id, "method": "initialize", "params": {
            "clientInfo": {"name": "bb_hunter_raw_solver", "title": "BB Hunter RAW Solver", "version": "1"},
            "capabilities": {"experimentalApi": True}}})
        deadline = self._started + self.timeout
        try:
            done = False
            while time.monotonic() < deadline and not done:
                try:
                    kind, line = messages.get(
                        timeout=min(0.5, max(0.0, deadline - time.monotonic())))
                except queue.Empty:
                    if proc.poll() is not None:
                        break
                    continue
                if line is None:
                    if kind == "stdout" and proc.poll() is not None:
                        break
                    continue
                if kind == "stderr":
                    stderr_tail = (stderr_tail + line)[-20_000:]
                    continue
                try:
                    message = json.loads(line)
                except ValueError:
                    self._trace("invalid_server_json", text=line[:1000])
                    continue
                if message.get("id") == 1 and "result" in message:
                        send({"method": "initialized", "params": {}})
                        request_id = 2
                        send({"id": request_id, "method": "thread/start", "params": {
                            "cwd": str(self.challenge_dir), "model": self.model,
                            "approvalPolicy": "never", "sandbox": "read-only", "ephemeral": True,
                            "experimentalRawEvents": False, "selectedCapabilityRoots": [],
                            "baseInstructions": "You are a focused CTF solver. Inspect, reason, use the one shell tool, create a reproducible solver, execute it, and verify the candidate. Do not delegate.",
                            "developerInstructions": "Use only the supplied shell tool. Do not use MCP, plugins, web, apps, skills, planning frameworks, or subagents.",
                            "dynamicTools": [{"type": "function", "name": "shell",
                                "description": "Run one bounded command in the authorised challenge directory.",
                                "inputSchema": {"type": "object", "properties": {
                                    "command": {"type": "string"}}, "required": ["command"],
                                    "additionalProperties": False}}],
                            "multiAgentMode": {"custom": "Do not delegate."}}})
                elif message.get("id") == 2 and "result" in message:
                        result = message["result"]
                        thread_id = result["thread"]["id"]
                        model_used = result.get("model")
                        request_id = 3
                        prompt = (self.statement.strip() + "\n\nWork only in the current challenge directory. "
                                  "Preserve supplied inputs. Create executable solve.py, run it, and write the candidate to answer.txt. "
                                  "Do not claim success without tool evidence.")
                        send({"id": request_id, "method": "turn/start", "params": {
                            "threadId": thread_id, "input": [{"type": "text", "text": prompt}],
                            "model": self.model, "effort": self.reasoning_effort,
                            "approvalPolicy": "never", "sandboxPolicy": {"type": "readOnly", "networkAccess": False},
                            "multiAgentMode": {"custom": "Do not delegate."}}})
                        self._model_calls = 1
                elif message.get("method") == "item/tool/call" and "id" in message:
                        params = message.get("params", {})
                        arguments = params.get("arguments")
                        command_text = arguments.get("command") if isinstance(arguments, dict) else None
                        if params.get("tool") != "shell" or not isinstance(command_text, str):
                            output = {"classification": "rejected", "error": "invalid dynamic tool request"}
                            success = False
                        elif self._tool_calls >= self.max_tools:
                            output = {"classification": "rejected", "error": "tool budget exhausted"}
                            success = False
                        else:
                            self._tool_calls += 1
                            output = self.executor.run(command_text, self.challenge_dir)
                            elapsed_ms = round((time.monotonic() - self._started) * 1000, 1)
                            if self._first_tool_ms is None:
                                self._first_tool_ms = elapsed_ms
                            solver_path = self.challenge_dir / "solve.py"
                            if (self._first_solver_ms is None and solver_path.is_file()
                                    and os.access(solver_path, os.X_OK)):
                                self._first_solver_ms = elapsed_ms
                            success = True
                            self._trace("tool_completed", call=self._tool_calls,
                                        command=_redact(command_text), result=output)
                        send({"id": message["id"], "result": {"contentItems": [{"type": "inputText",
                            "text": json.dumps(output, ensure_ascii=False, separators=(",", ":"))}],
                            "success": success}})
                elif message.get("method") == "thread/tokenUsage/updated":
                        usage = message.get("params", {}).get("tokenUsage", {})
                elif message.get("method") == "item/completed":
                        item = message.get("params", {}).get("item", {})
                        if item.get("type") == "agentMessage":
                            final_text = item.get("text", "")
                elif message.get("method") == "turn/started":
                        turn_id = message.get("params", {}).get("turn", {}).get("id")
                elif message.get("method") == "turn/completed":
                        completed_turn = message.get("params", {}).get("turn", {})
                        turn_status = completed_turn.get("status", "failed")
                        turn_error = completed_turn.get("error")
                        if turn_error:
                            self._trace("turn_error", error=turn_error)
                        done = True
                elif "id" in message and "method" in message:
                        send({"id": message["id"], "error": {"code": -32601,
                              "message": "Unsupported server request"}})
            if not done:
                turn_status = "timeout" if time.monotonic() >= deadline else "server_exited"
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=1)
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None:
                    stream.close()
            stdout_thread.join(timeout=1)
            stderr_thread.join(timeout=1)

        verification = self._verify(baseline) if turn_status == "completed" else {
            "status": "failed", "reason": f"turn status {turn_status}"}
        total = usage.get("total", {}) if isinstance(usage, dict) else {}
        receipt = {
            "status": verification["status"], "turn_status": turn_status,
            "turn_error": turn_error,
            "requested_model": self.model, "model": model_used,
            "reasoning_effort": self.reasoning_effort,
            "runtime_ms": round((time.monotonic() - self._started) * 1000, 1),
            "model_calls": self._model_calls, "tool_calls": self._tool_calls,
            "timing": {"first_tool_ms": self._first_tool_ms,
                       "first_executable_solver_ms": self._first_solver_ms},
            "usage": total,
            "verification": verification,
            "final_message_sha256": _sha256(final_text.encode()) if final_text else None,
            "stderr": _redact(stderr_tail),
            "thread_id": thread_id, "turn_id": turn_id,
            "preflight": preflight,
            "review": {"claude": "PENDING"},
        }
        (self.run_dir / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        os.chmod(self.run_dir / "receipt.json", 0o600)
        self._trace("run_completed", receipt=receipt)
        return receipt
