"""Opt-in model-driven CTF runtime with fixed tools and durable evidence.

The model selects one bounded observation or emits a solver script.  It never
receives a shell.  Generated scripts execute in a networkless, read-only
container and cannot promote their own candidate beyond CANDIDATE.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import socket
import ssl
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone

from .agent_runner import CodexPlanner

RESULT_SCHEMA = "satoki2.ctf-lane-result.v1"
PROGRESS_TYPES = {
    "planning", "tool_invocation", "duplicate_suppressed", "observation",
    "solver_created", "solver_executed", "candidate_verification", "failure",
}
EVIDENCE_TYPES = {"observation", "solver_created", "solver_executed", "candidate_verification"}
ACTION_TYPES = {"tool_invocation", "solver_created", "solver_executed"}
MAX_SCRIPT_BYTES = 32 * 1024
MAX_OUTPUT_BYTES = 16 * 1024
DEFAULT_IMAGE = os.environ.get("BB_CTF_RUNTIME_IMAGE", "bb-hunter-competition-runtime:20261106")
DEEP_BLOCKERS = {"solver_failed", "hypothesis_disproved", "environment_blocked",
                 "material_new_observation", "evidence_stalled"}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(path: pathlib.Path, value: object) -> None:
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
    path.chmod(0o600)


class ProgressJournal:
    """Append-only progress classes with duplicate and evidence accounting."""

    def __init__(self, path: pathlib.Path, *, first_action_seconds: int = 60,
                 first_experiment_seconds: int = 180, evidence_stall_seconds: int = 480,
                 prior_reference: pathlib.Path | None = None):
        self.path = pathlib.Path(path)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path.touch(mode=0o600, exist_ok=True)
        self.started = time.monotonic()
        self.thresholds = {"first_action_seconds": first_action_seconds,
                           "first_experiment_seconds": first_experiment_seconds,
                           "evidence_stall_seconds": evidence_stall_seconds}
        self.events: list[dict] = []
        self.action_fingerprints: set[str] = set()
        self.evidence_fingerprints: set[str] = set()
        self.prior_event_count = 0
        if prior_reference:
            prior = pathlib.Path(prior_reference)
            if prior.is_file():
                for line in prior.read_text(errors="replace").splitlines():
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    fingerprint = event.get("action_fingerprint")
                    if isinstance(fingerprint, str):
                        self.action_fingerprints.add(fingerprint)
                    self.prior_event_count += 1

    def record(self, kind: str, payload: dict | None = None) -> dict:
        if kind not in PROGRESS_TYPES:
            raise ValueError("invalid_progress_type")
        payload = payload or {}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()
        fingerprint = _sha(kind.encode() + b"\0" + encoded)
        duplicate = False
        if kind in {"planning", "tool_invocation", "solver_created"}:
            duplicate = fingerprint in self.action_fingerprints
            self.action_fingerprints.add(fingerprint)
        new_evidence = False
        if kind in EVIDENCE_TYPES:
            evidence_fingerprint = _sha(encoded)
            new_evidence = evidence_fingerprint not in self.evidence_fingerprints
            self.evidence_fingerprints.add(evidence_fingerprint)
        event = {"sequence": len(self.events) + 1,
                 "timestamp": datetime.now(timezone.utc).isoformat(),
                 "elapsed_seconds": round(time.monotonic() - self.started, 4),
                 "type": kind, "payload_sha256": _sha(encoded),
                 "duplicate": duplicate, "new_evidence": new_evidence}
        if kind in {"planning", "tool_invocation", "solver_created"}:
            event["action_fingerprint"] = fingerprint
        self.events.append(event)
        with self.path.open("a") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
        self.path.chmod(0o600)
        return event

    def summary(self) -> dict:
        action = next((e for e in self.events if e["type"] in ACTION_TYPES), None)
        experiment = next((e for e in self.events if e["type"] == "tool_invocation"), None)
        evidence = [e for e in self.events if e["new_evidence"]]
        last_evidence = evidence[-1]["elapsed_seconds"] if evidence else 0.0
        elapsed = round(time.monotonic() - self.started, 4)
        return {
            "time_to_first_action_seconds": action["elapsed_seconds"] if action else None,
            "time_to_first_experiment_seconds": experiment["elapsed_seconds"] if experiment else None,
            "duplicate_attempts": sum(e["duplicate"] for e in self.events),
            "tool_calls": sum(e["type"] == "tool_invocation" and not e["duplicate"]
                              for e in self.events),
            "new_evidence_events": len(evidence),
            "time_to_solver_created_seconds": next(
                (e["elapsed_seconds"] for e in self.events if e["type"] == "solver_created"), None),
            "time_to_solver_executed_seconds": next(
                (e["elapsed_seconds"] for e in self.events if e["type"] == "solver_executed"), None),
            "time_to_candidate_seconds": next(
                (e["elapsed_seconds"] for e in self.events if e["type"] == "candidate_verification"), None),
            "research_planning_events": sum(e["type"] == "planning" for e in self.events),
            "resumed_prior_events": self.prior_event_count,
            "evidence_stalled": elapsed - last_evidence > self.thresholds["evidence_stall_seconds"],
            "thresholds": self.thresholds,
        }


class CodexCompetitionProvider:
    """Supported subscription-backed model adapter; no model shell tools."""

    def __init__(self, model: str = "gpt-5.6-sol", timeout: int = 240):
        self.model_identifier = model
        self.planner = CodexPlanner(timeout=timeout, model=model)

    def ask(self, prompt: str, schema: dict, effort: str):
        before = len(self.planner.invocations)
        answer = self.planner._invoke(prompt, schema, effort)
        metric = self.planner.invocations[before]
        usage = metric.get("usage") or {}
        return answer, {"input_tokens": int(usage.get("input_tokens") or 0),
                        "output_tokens": int(usage.get("output_tokens") or 0),
                        "runtime_seconds": float(metric.get("seconds") or 0),
                        "tool_calls": int(metric.get("tool_calls") or 0)}


def _drain(stream, sink: bytearray, total: list[int]) -> None:
    """Read a pipe to EOF, keeping at most MAX_OUTPUT_BYTES + 1 bytes in memory."""
    for chunk in iter(lambda: stream.read(65536), b""):
        total[0] += len(chunk)
        if len(sink) <= MAX_OUTPUT_BYTES:
            sink.extend(chunk[:MAX_OUTPUT_BYTES + 1 - len(sink)])
    stream.close()


def _mount(source: pathlib.Path, destination: str) -> str:
    """Read-only bind mount; refuses paths that could inject extra --mount options."""
    resolved = str(pathlib.Path(source).resolve(strict=True))
    if any(character in resolved for character in ',"\n\r'):
        raise ValueError("artifact_invalid")
    return f"type=bind,src={resolved},dst={destination},readonly"


def _bounded(argv: list[str], *, input_bytes: bytes | None = None, timeout: int = 8) -> dict:
    """Wall-clock and memory-bounded execution.

    Every ``docker run`` gets a unique name and never pulls. On timeout the container
    itself is removed: killing only the docker client leaves the container running.
    """
    container = None
    if argv[:2] == ["docker", "run"]:
        container = "bb-ctf-" + uuid.uuid4().hex[:16]
        argv = [*argv[:2], "--name", container, "--pull", "never", *argv[2:]]
    try:
        process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE)
    except OSError:
        return {"failure": "tool_unavailable"}
    streams = [(process.stdout, bytearray(), [0]), (process.stderr, bytearray(), [0])]
    readers = [threading.Thread(target=_drain, args=row, daemon=True) for row in streams]
    for reader in readers:
        reader.start()
    try:
        process.stdin.write(input_bytes or b"")
        process.stdin.close()
    except OSError:
        pass
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        if container:
            try:
                subprocess.run(["docker", "rm", "-f", container], capture_output=True,
                               timeout=30, check=False)
            except (OSError, subprocess.TimeoutExpired):
                pass
        process.kill()
        process.wait()
        return {"failure": "budget_exhausted"}
    for reader in readers:
        reader.join(timeout=5)
    combined = bytes(streams[0][1] + streams[1][1])[:MAX_OUTPUT_BYTES]
    return {"exit_code": process.returncode, "output": combined.decode(errors="replace"),
            "output_sha256": _sha(combined),
            "truncated": streams[0][2][0] + streams[1][2][0] > MAX_OUTPUT_BYTES}


def _structure(artifact: pathlib.Path) -> dict:
    data = artifact.read_bytes()
    result = {"format": "unknown", "size": len(data), "sha256": _sha(data),
              "signature_hex": data[:16].hex(), "records": []}
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        result["format"] = "png"
        offset = 8
        while offset + 12 <= len(data) and len(result["records"]) < 64:
            length = int.from_bytes(data[offset:offset + 4], "big")
            kind = data[offset + 4:offset + 8]
            end = offset + 12 + length
            if length > 8 * 1024 * 1024 or end > len(data):
                result["malformed_at"] = offset
                break
            payload = data[offset + 8:offset + 8 + length]
            row = {"type": kind.decode("ascii", "replace"), "length": length}
            if kind == b"tEXt":
                key, _, text = payload.partition(b"\0")
                row.update(keyword=key[:80].decode("latin1", "replace"),
                           text=text[:1024].decode("latin1", "replace"))
            result["records"].append(row)
            offset = end
            if kind == b"IEND":
                break
    elif zipfile.is_zipfile(artifact):
        result["format"] = "zip"
        with zipfile.ZipFile(artifact) as archive:
            for info in archive.infolist()[:64]:
                row = {"name": info.filename[:256], "size": info.file_size,
                       "compressed_size": info.compress_size}
                if not info.is_dir() and info.file_size <= 16384:
                    payload = archive.read(info)[:4096]
                    row["text_preview"] = payload.decode("utf-8", "replace")[:1024]
                    row["hex_preview"] = payload[:1024].hex()
                result["records"].append(row)
    return result


STATIC_PARSERS = {
    "file": ["file", "/challenge/target"],
    "strings": ["strings", "-a", "-n", "4", "/challenge/target"],
    "metadata": ["exiftool", "-G", "-s", "/challenge/target"],
}


class FixedTools:
    """Small read-only/static and isolated dynamic specialist tool layer."""

    def __init__(self, artifact: pathlib.Path | None, category: str,
                 endpoint: str | None = None, image: str = DEFAULT_IMAGE):
        self.artifact = artifact.resolve(strict=True) if artifact else None
        self.category = category
        self.endpoint = endpoint
        self.image = image

    def allowed(self) -> list[str]:
        common = ["file", "strings"] if self.artifact else []
        if self.category == "web" and self.endpoint:
            return common + ["http_request"]
        if self.category in {"pwn", "reverse", "rev"}:
            remote = ["tcp_exchange"] if self.category == "pwn" and self.endpoint else []
            binary = (["elf_triage", "disassemble", "gdb_triage", "run_arg", "run_stdin"]
                      if self.artifact else [])
            return common + binary + remote
        if self.category in {"misc", "forensics", "crypto"}:
            return common + (["structure", "metadata", "hex_preview"] if self.artifact else [])
        return common

    def call(self, name: str, value: str) -> dict:
        if name not in self.allowed():
            return {"failure": "tool_not_allowed"}
        if name == "hex_preview":
            data = self.artifact.read_bytes()[:4096]
            return {"offset": 0, "bytes": len(data), "hex": data.hex(), "sha256": _sha(data)}
        if name == "structure":
            return _structure(self.artifact)
        if name == "http_request":
            return self._http_request(value)
        if name == "tcp_exchange":
            return self._tcp_exchange(value)
        try:
            mount = _mount(self.artifact, "/challenge/target")
        except (OSError, ValueError):
            return {"failure": "artifact_invalid"}
        base = ["docker", "run", "--rm", "--network", "none", "--read-only",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--pids-limit", "64", "--memory", "256m", "--cpus", "1",
                "--user", "65534:65534", "--mount", mount, self.image]
        if name in STATIC_PARSERS:
            # Untrusted attachments are parsed only inside the sandbox, never on the host.
            result = _bounded(base + STATIC_PARSERS[name], timeout=15)
            if result.get("exit_code") in {125, 126, 127}:  # image not built / tool missing
                return {"failure": "tool_unavailable"}
            return result
        if name == "elf_triage":
            return _bounded(base + ["sh", "-lc", "file /challenge/target; readelf -hW /challenge/target; nm -n /challenge/target 2>&1; strings -a -n 4 /challenge/target"], timeout=15)
        if name == "disassemble":
            return _bounded(base + ["objdump", "-d", "-M", "intel", "--no-show-raw-insn", "/challenge/target"], timeout=15)
        if name == "gdb_triage":
            gdb_base = base[:]
            cap_index = gdb_base.index("--cap-drop") + 2
            gdb_base[cap_index:cap_index] = ["--cap-add", "SYS_PTRACE"]
            return _bounded(gdb_base + ["gdb", "-q", "-batch", "-ex", "set disassembly-flavor intel",
                                        "-ex", "info functions", "-ex", "disassemble main",
                                        "/challenge/target"], timeout=20)
        if name == "run_arg":
            if not value.isascii() or not 1 <= len(value) <= 256:
                return {"failure": "invalid_input"}
            return _bounded(base + ["/challenge/target", value])
        try:
            data = bytes.fromhex(value)
        except ValueError:
            return {"failure": "invalid_input"}
        if not 1 <= len(data) <= 1024:
            return {"failure": "invalid_input"}
        stdin_base = base[:]
        stdin_base[stdin_base.index("--rm") + 1:stdin_base.index("--rm") + 1] = ["-i"]
        return _bounded(stdin_base + ["/challenge/target"], input_bytes=data)

    def _http_request(self, value: str) -> dict:
        try:
            spec = json.loads(value)
        except ValueError:
            return {"failure": "invalid_input"}
        if not isinstance(spec, dict) or not self.endpoint:
            return {"failure": "invalid_input"}
        method = str(spec.get("method", "GET")).upper()
        path = spec.get("path", "/")
        body = spec.get("body", "")
        if method not in {"GET", "POST"} or not isinstance(path, str) or not path.startswith("/"):
            return {"failure": "invalid_input"}
        if not isinstance(body, str) or len(body.encode()) > 4096:
            return {"failure": "invalid_input"}
        base = urllib.parse.urlsplit(self.endpoint)
        target = urllib.parse.urlsplit(urllib.parse.urljoin(self.endpoint.rstrip("/") + "/", path.lstrip("/")))
        if (target.scheme, target.hostname, target.port) != (base.scheme, base.hostname, base.port):
            return {"failure": "endpoint_scope_violation"}

        class SameOriginRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(inner, request, file_pointer, code, message, headers, new_url):
                redirected = urllib.parse.urlsplit(new_url)
                if (redirected.scheme, redirected.hostname, redirected.port) != (
                        base.scheme, base.hostname, base.port):
                    raise urllib.error.URLError("redirect_scope_violation")
                return super().redirect_request(request, file_pointer, code, message, headers, new_url)

        request = urllib.request.Request(target.geturl(), data=body.encode() if method == "POST" else None,
                                         method=method, headers={"User-Agent": "BB-Hunter-CTF/1"})
        try:
            with urllib.request.build_opener(SameOriginRedirect()).open(request, timeout=8) as response:
                data = response.read(MAX_OUTPUT_BYTES + 1)
                return {"status": response.status,
                        "content_type": response.headers.get("Content-Type", "")[:200],
                        "output": data[:MAX_OUTPUT_BYTES].decode(errors="replace"),
                        "output_sha256": _sha(data[:MAX_OUTPUT_BYTES]),
                        "truncated": len(data) > MAX_OUTPUT_BYTES}
        except (urllib.error.URLError, ValueError, OSError) as exc:
            return {"failure": "remote_interaction_failed", "detail": type(exc).__name__}

    def _tcp_exchange(self, value: str) -> dict:
        try:
            spec = json.loads(value)
            send = bytes.fromhex(spec.get("send_hex", ""))
            limit = int(spec.get("recv_bytes", 4096))
            endpoint = urllib.parse.urlsplit(self.endpoint or "")
        except (ValueError, TypeError):
            return {"failure": "invalid_input"}
        if (endpoint.scheme not in {"tcp", "tls"} or not endpoint.hostname or not endpoint.port
                or len(send) > 4096 or not 1 <= limit <= MAX_OUTPUT_BYTES):
            return {"failure": "invalid_input"}
        try:
            connection = socket.create_connection((endpoint.hostname, endpoint.port), timeout=8)
            if endpoint.scheme == "tls":
                connection = ssl.create_default_context().wrap_socket(
                    connection, server_hostname=endpoint.hostname)
            with connection:
                connection.settimeout(2)
                if send:
                    connection.sendall(send)
                chunks, size = [], 0
                while size < limit:
                    try:
                        chunk = connection.recv(min(4096, limit - size))
                    except TimeoutError:
                        break
                    if not chunk:
                        break
                    chunks.append(chunk)
                    size += len(chunk)
            data = b"".join(chunks)
            return {"bytes": len(data), "output": data.decode(errors="replace"),
                    "output_hex": data.hex(), "output_sha256": _sha(data),
                    "truncated": len(data) == limit}
        except (OSError, ssl.SSLError):
            return {"failure": "remote_interaction_failed"}


def _script_schema(tools: list[str]) -> dict:
    return {"type": "object", "properties": {
        "action": {"type": "string", "enum": ["tool", "script", "stop"]},
        "tool": {"type": "string", "enum": ["", *tools]},
        "input": {"type": "string"}, "solve_py": {"type": "string"},
        "analysis": {"type": "string"},
        "tool_calls": {"type": "array", "maxItems": 4, "items": {
            "type": "object", "properties": {
                "tool": {"type": "string", "enum": tools}, "input": {"type": "string"}},
            "required": ["tool", "input"], "additionalProperties": False}}},
        "required": ["action", "tool", "input", "solve_py", "analysis", "tool_calls"],
        "additionalProperties": False}


def execute_script(script: pathlib.Path, artifacts: list[pathlib.Path] | pathlib.Path, category: str,
                   image: str = DEFAULT_IMAGE) -> tuple[dict | None, dict]:
    artifacts = [artifacts] if isinstance(artifacts, pathlib.Path) else artifacts
    try:
        mount_script = _mount(script, "/challenge/solve.py")
        mounts = [_mount(artifact, f"/challenge/input-{index}")
                  for index, artifact in enumerate(artifacts, 1)]
    except (OSError, ValueError):
        return None, {"failure": "artifact_invalid"}
    argv = ["docker", "run", "--rm", "--network", "none", "--read-only",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", "64", "--memory", "256m", "--cpus", "1",
            "--tmpfs", "/tmp:rw,nosuid,nodev,size=16m", "--user", "65534:65534",
            "--mount", mount_script]
    container_paths = []
    for index, mount in enumerate(mounts, 1):
        argv.extend(["--mount", mount])
        container_paths.append(f"/challenge/input-{index}")
    argv.extend([image, "python3", "/challenge/solve.py", *container_paths])
    result = _bounded(argv, timeout=20)
    if result.get("exit_code") != 0:
        return None, result
    try:
        payload = json.loads(result["output"])
    except (ValueError, KeyError):
        result["failure"] = "solver_protocol_error"
        return None, result
    if not isinstance(payload, dict):
        result["failure"] = "solver_protocol_error"
        return None, result
    return payload, result


def _failure_result(request: dict, output: pathlib.Path, classification: str,
                    uncertainty: list[str], resume: str) -> dict:
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    journal = ProgressJournal(output / "progress.jsonl")
    journal.record("failure", {"classification": classification})
    return {"schema": RESULT_SCHEMA, "challenge_id": request.get("challenge_id", "unknown"),
            "run_id": request.get("run_id", "unknown"), "lane": "bb-hunter",
            "source_artifact_hash": (request.get("source_artifact_hashes") or ["0" * 64])[0],
            "solver_version": "bb-hunter-competition-runtime/3.0-raw-first", "model_identifier": None,
            "hypotheses": [], "candidate_script_reference": None,
            "verification_status": "infrastructure_blocked", "remote_flag_observed": False,
            "platform_accepted": False, "tokens": 0, "runtime_seconds": 0.0,
            "failure_classification": classification, "private_writeup_reference": None,
            "evidence_references": [str(journal.path)], "progress_reference": str(journal.path),
            "last_successful_action": None, "remaining_uncertainty": uncertainty,
            "resume_instructions": resume, "progress_summary": journal.summary()}


def solve_request(request: dict, output: pathlib.Path, *, provider=None,
                  script_executor=execute_script, verifier=None) -> dict:
    """Execute one challenge-first bounded model/tool/script loop."""
    output = pathlib.Path(output)
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    references = request.get("attachment_references") or []
    statement_reference = request.get("statement_reference") or ""
    statement_text = ""
    statement_path = None
    if statement_reference:
        statement_path = pathlib.Path(statement_reference)
        if statement_path.is_file():
            statement_text = statement_path.read_text(errors="replace")[:65536]
    if not references and not statement_text.strip():
        return _failure_result(request, output, "blocked_missing_input",
                               ["challenge statement or artifact is unavailable"],
                               "supply authorized challenge material, then start a new run")
    if not references and not request.get("authorized_endpoint_present"):
        return _failure_result(request, output, "specialist_unavailable",
                               ["no artifact or authorized endpoint is available"],
                               "attach a challenge artifact or provide an authorized endpoint")
    if any(pathlib.Path(reference).is_symlink() for reference in references):
        return _failure_result(request, output, "artifact_invalid",
                               ["symlinked artifact references are not accepted"],
                               "reference the artifact file directly")
    artifacts = [pathlib.Path(reference).resolve(strict=True) for reference in references]
    artifact = artifacts[0] if artifacts else None
    source_path = artifact or statement_path
    if source_path is None or not source_path.is_file():
        return _failure_result(request, output, "blocked_missing_input",
                               ["challenge statement is unavailable"],
                               "supply authorized challenge material")
    digests = [_sha(path.read_bytes()) for path in artifacts] or [_sha(source_path.read_bytes())]
    digest = digests[0]
    expected = request.get("source_artifact_hashes") or []
    if len(expected) != len(digests) or digests != expected:
        return _failure_result(request, output, "artifact_invalid",
                               ["artifact integrity mismatch"], "re-acquire the authorized artifact")
    budget = request.get("budget") or {}
    deep_reason = request.get("deep_mode_reason")
    strategy = ("deep" if str(budget.get("mode", "fast")).lower() == "deep"
                and deep_reason in DEEP_BLOCKERS else "fast")
    journal = ProgressJournal(output / "progress.jsonl",
                              first_action_seconds=int(budget.get("first_action_seconds", 60)),
                              first_experiment_seconds=int(budget.get("first_experiment_seconds", 180)),
                              evidence_stall_seconds=int(budget.get("evidence_stall_seconds", 480)),
                              prior_reference=(pathlib.Path(request["prior_progress_reference"])
                                               if request.get("prior_progress_reference") else None))
    provider = provider or CodexCompetitionProvider()
    category = request.get("category", "unknown")
    endpoint = None
    endpoint_reference = request.get("endpoint_reference")
    if request.get("authorized_endpoint_present") and endpoint_reference:
        endpoint_path = pathlib.Path(endpoint_reference)
        if endpoint_path.is_file():
            endpoint = endpoint_path.read_text(errors="strict").strip()
    tools = FixedTools(artifact, category, endpoint=endpoint)
    schema = _script_schema(tools.allowed())
    transcript: list[dict] = []
    calls: list[dict] = []
    started = time.monotonic()
    wall = max(1, min(int(budget.get("wall_seconds", 300)), 3600))
    last_action = None
    failure = None
    candidate = None
    script_reference = None
    verified_status = None
    verification_receipt = None
    fast_inspection_used = False
    attachment_summary = "\n".join(
        f"Attachment {index}: name={path.name!r}, sha256={item_digest}, size={path.stat().st_size}"
        for index, (path, item_digest) in enumerate(zip(artifacts, digests), 1))
    if not attachment_summary:
        attachment_summary = "Attachments: none"
    endpoint_summary = ("Authorized endpoint: " + endpoint) if endpoint else "Authorized endpoint: none"
    for turn in range(1, 9 if strategy == "deep" else 4):
        if time.monotonic() - started >= wall:
            failure = "budget_exhausted"
            break
        strategy_instruction = (
            "DEEP CTF mode was explicitly authorized for blocker " + str(deep_reason) + ". "
            if strategy == "deep" else
            "FAST CTF mode: inspect, solve, execute, verify, then report. ")
        prompt = (
            strategy_instruction + "Recover a Flag candidate quickly; "
            "execute a solver as soon as it is ready. Do not build a research graph or replan merely because "
            "documentation is incomplete. Solve this authorized CTF challenge. The primary objective is a "
            "reproducible candidate, not "
            "platform research. Select one fixed specialist tool or emit a complete Python 3 standard-library "
            "solve script. The script reads attachment paths argv[1:] and prints exactly one JSON object containing "
            "candidate for Rev/Misc or input_hex for Pwn. Derive it from supplied evidence when practical, but "
            "do not delay candidate delivery for fresh-instance generalization or documentation. Do not claim "
            "verification; an independent grader decides. The controller dispatches the primary tool plus up "
            "to four requested tool_calls in one bounded inspection batch. The solver receives every attachment "
            "as argv[1:] in the listed "
            "order.\nCategory: " + category + "\nStatement: " + statement_text +
            "\n" + attachment_summary + "\n" + endpoint_summary +
            "\nAllowed tools: " + ", ".join(tools.allowed()) +
            "\nObservations: " + json.dumps(transcript, ensure_ascii=True)[-24000:])
        if strategy == "deep":
            journal.record("planning", {"turn": turn, "prompt_sha256": _sha(prompt.encode())})
        try:
            answer, metric = provider.ask(prompt, schema, "high")
        except Exception as exc:  # provider adapters translate details into a durable class
            detail = str(exc).lower()
            failure = ("provider_timeout" if "timed out" in detail or "timeout" in detail
                       else "provider_authentication" if "auth" in detail
                       else "provider_policy_denied" if "policy" in detail
                       else "provider_failure")
            transcript.append({"provider_failure": failure})
            break
        calls.append(metric)
        if answer["action"] == "tool":
            if strategy == "fast" and fast_inspection_used:
                failure = "evidence_stalled"
                transcript.append({"failure": failure,
                                   "instruction": "FAST permits one inspection batch; emit the solver or request DEEP with a concrete blocker"})
                break
            fast_inspection_used = True
            requested = answer.get("tool_calls") or [{"tool": answer["tool"],
                                                        "input": answer["input"]}]
            for requested_call in requested[:4]:
                tool_name, tool_input = requested_call["tool"], requested_call["input"]
                event = journal.record("tool_invocation", {"tool": tool_name,
                                                            "input_sha256": _sha(tool_input.encode())})
                if event["duplicate"]:
                    journal.record("duplicate_suppressed", {"action_sha256": event["payload_sha256"]})
                    transcript.append({"duplicate_suppressed": tool_name,
                                       "instruction": "choose a different evidence-producing action"})
                    continue
                observed = tools.call(tool_name, tool_input)
                transcript.append({"tool": tool_name, "result": observed,
                                   "hypothesis": answer["analysis"][:1000]})
                journal.record("observation", {"tool": tool_name,
                                               "result_sha256": _sha(json.dumps(observed, sort_keys=True).encode()),
                                               "failure": observed.get("failure")})
                last_action = "observation:" + tool_name
                if observed.get("failure") in {"tool_unavailable", "target_hash_mismatch"}:
                    failure = observed["failure"]
                    break
            if failure:
                break
            continue
        if answer["action"] == "stop":
            failure = "solver_failure"
            break
        script_bytes = answer["solve_py"].encode()
        if not script_bytes or len(script_bytes) > MAX_SCRIPT_BYTES:
            failure = "invalid_script_artifact"
            break
        try:
            compile(script_bytes, "solve.py", "exec")
        except SyntaxError:
            failure = "invalid_script_artifact"
            transcript.append({"script_failure": failure})
            continue
        script = output / f"solve-attempt-{turn}.py"
        script.write_bytes(script_bytes)
        script.chmod(0o644)  # read by container uid 65534; output dir stays 0700
        solver_event = journal.record("solver_created", {"script_sha256": _sha(script_bytes)})
        if solver_event["duplicate"]:
            journal.record("duplicate_suppressed", {"action_sha256": solver_event["payload_sha256"]})
            failure = "duplicate_solver_suppressed"
            break
        payload, execution = script_executor(script, artifacts, category)
        journal.record("solver_executed", {"script_sha256": _sha(script_bytes),
                                            "execution_sha256": _sha(json.dumps(execution, sort_keys=True).encode()),
                                            "exit_code": execution.get("exit_code")})
        last_action = "solver_executed"
        if payload is None:
            failure = execution.get("failure", "solver_execution_failure")
            transcript.append({"script_sha256": _sha(script_bytes), "execution": execution})
            continue
        raw = payload.get("input_hex") if category == "pwn" else payload.get("candidate")
        if not isinstance(raw, str) or not raw or len(raw) > 4096:
            failure = "invalid_candidate"
            transcript.append({"script_sha256": _sha(script_bytes), "failure": failure})
            continue
        if category == "pwn":
            try:
                bytes.fromhex(raw)
            except ValueError:
                failure = "invalid_candidate"
                continue
        candidate = raw.encode()
        candidate_path = output / ("candidate-" + _sha(candidate))
        candidate_path.write_bytes(candidate + b"\n")
        candidate_path.chmod(0o600)
        script_reference = str(script)
        journal.record("candidate_verification", {"candidate_sha256": _sha(candidate),
                                                   "status": "candidate_requires_independent_receipt"})
        if verifier is not None:
            verification = verifier(candidate, artifacts, category)
            status = verification.get("status") if isinstance(verification, dict) else None
            reference = verification.get("receipt_reference") if isinstance(verification, dict) else None
            if status in {"local_verified", "remote_flag_observed", "platform_accepted"} and reference:
                receipt = pathlib.Path(reference).expanduser().resolve(strict=True)
                if receipt.is_file() and not receipt.is_symlink():
                    receipt_value = json.loads(receipt.read_text())
                    binding = {"status": status, "challenge_id": request["challenge_id"],
                               "run_id": request["run_id"], "source_artifact_hash": digest,
                               "candidate_sha256": _sha(candidate)}
                    if all(receipt_value.get(key) == value for key, value in binding.items()):
                        verified_status = status
                        verification_receipt = str(receipt)
                        journal.record("candidate_verification", {
                            "candidate_sha256": _sha(candidate), "status": status,
                            "receipt_sha256": _sha(receipt.read_bytes())})
        failure = None
        break
    summary = journal.summary()
    usage = {"input_tokens": sum(int(x.get("input_tokens") or 0) for x in calls),
             "output_tokens": sum(int(x.get("output_tokens") or 0) for x in calls)}
    evidence = {"artifact_sha256": digest, "model_calls": len(calls), "usage": usage,
                "progress": summary, "candidate_sha256": _sha(candidate) if candidate else None,
                "failure_classification": failure}
    evidence_path = output / "evidence.json"
    _json(evidence_path, evidence)
    writeup = output / "writeup.md"
    writeup.write_text("# Private competition run\n\n"
                       f"Category: {category}. Candidate: {'present' if candidate else 'absent'}. "
                       "Independent receipt required.\n")
    writeup.chmod(0o600)
    if failure:
        journal.record("failure", {"classification": failure})
    return {"schema": RESULT_SCHEMA, "challenge_id": request["challenge_id"],
            "run_id": request["run_id"], "lane": "bb-hunter", "source_artifact_hash": digest,
            "solver_version": "bb-hunter-competition-runtime/3.0-raw-first",
            "model_identifier": provider.model_identifier, "hypotheses": [],
            "candidate_script_reference": script_reference,
            "candidate_reference": str(candidate_path) if candidate else None,
            "candidate_status": "FLAG_CANDIDATE" if candidate else None,
            "strategy": strategy,
            "deep_mode_reason": deep_reason if strategy == "deep" else None,
            "verification_status": verified_status or "candidate_found" if candidate else
                                   "infrastructure_blocked" if failure in {
                                       "tool_unavailable", "provider_authentication",
                                       "provider_policy_denied", "provider_timeout",
                                       "provider_failure"} else "solver_failed",
            "remote_flag_observed": verified_status in {"remote_flag_observed", "platform_accepted"},
            "platform_accepted": verified_status == "platform_accepted",
            "verification_receipt_reference": verification_receipt,
            "tokens": usage["input_tokens"] + usage["output_tokens"],
            "model_calls": len(calls),
            "runtime_seconds": round(time.monotonic() - started, 4),
            "failure_classification": failure, "private_writeup_reference": str(writeup),
            "evidence_references": [str(evidence_path)], "progress_reference": str(journal.path),
            "last_successful_action": last_action,
            "remaining_uncertainty": [] if candidate else ["no independently verified candidate"],
            "resume_instructions": ("import a bound independent verification receipt" if candidate else
                                    "resume with prior progress and choose a distinct experiment"),
            "progress_summary": summary}
