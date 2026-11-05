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
import shutil
import subprocess
import time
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


def _bounded(argv: list[str], *, input_bytes: bytes | None = None, timeout: int = 8) -> dict:
    try:
        result = subprocess.run(argv, input=input_bytes, capture_output=True,
                                timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return {"failure": "budget_exhausted"}
    except OSError:
        return {"failure": "tool_unavailable"}
    combined = (result.stdout + result.stderr)[:MAX_OUTPUT_BYTES]
    return {"exit_code": result.returncode, "output": combined.decode(errors="replace"),
            "output_sha256": _sha(combined),
            "truncated": len(result.stdout) + len(result.stderr) > MAX_OUTPUT_BYTES}


class FixedTools:
    """Small read-only/static and isolated dynamic specialist tool layer."""

    def __init__(self, artifact: pathlib.Path, category: str, image: str = DEFAULT_IMAGE):
        self.artifact = artifact.resolve(strict=True)
        self.category = category
        self.image = image

    def allowed(self) -> list[str]:
        common = ["file", "strings"]
        if self.category in {"pwn", "reverse", "rev"}:
            return common + ["elf_triage", "disassemble", "gdb_triage", "run_arg", "run_stdin"]
        if self.category in {"misc", "forensics", "crypto"}:
            return common + ["metadata", "hex_preview"]
        return common

    def call(self, name: str, value: str) -> dict:
        if name not in self.allowed():
            return {"failure": "tool_not_allowed"}
        if name == "file":
            return _bounded(["file", str(self.artifact)])
        if name == "strings":
            return _bounded(["strings", "-a", "-n", "4", str(self.artifact)])
        if name == "metadata":
            if not shutil.which("exiftool"):
                return {"failure": "tool_unavailable"}
            return _bounded(["exiftool", "-G", "-s", str(self.artifact)])
        if name == "hex_preview":
            data = self.artifact.read_bytes()[:4096]
            return {"offset": 0, "bytes": len(data), "hex": data.hex(), "sha256": _sha(data)}
        mount = f"type=bind,src={self.artifact},dst=/challenge/target,readonly"
        base = ["docker", "run", "--rm", "--network", "none", "--read-only",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                "--pids-limit", "64", "--memory", "256m", "--cpus", "1",
                "--user", "65534:65534", "--mount", mount, self.image]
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


def _script_schema(tools: list[str]) -> dict:
    return {"type": "object", "properties": {
        "action": {"type": "string", "enum": ["tool", "script", "stop"]},
        "tool": {"type": "string", "enum": ["", *tools]},
        "input": {"type": "string"}, "solve_py": {"type": "string"},
        "analysis": {"type": "string"},
        "tool_calls": {"type": "array", "items": {"type": "string"}, "maxItems": 0}},
        "required": ["action", "tool", "input", "solve_py", "analysis", "tool_calls"],
        "additionalProperties": False}


def execute_script(script: pathlib.Path, artifact: pathlib.Path, category: str,
                   image: str = DEFAULT_IMAGE) -> tuple[dict | None, dict]:
    mount_script = f"type=bind,src={script.resolve()},dst=/challenge/solve.py,readonly"
    mount_artifact = f"type=bind,src={artifact.resolve()},dst=/challenge/input,readonly"
    argv = ["docker", "run", "--rm", "--network", "none", "--read-only",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", "64", "--memory", "256m", "--cpus", "1",
            "--tmpfs", "/tmp:rw,nosuid,nodev,size=16m", "--user", "65534:65534",
            "--mount", mount_script, "--mount", mount_artifact, image,
            "python3", "/challenge/solve.py", "/challenge/input"]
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
            "solver_version": "bb-hunter-competition-runtime/2.0", "model_identifier": None,
            "hypotheses": [], "candidate_script_reference": None,
            "verification_status": "infrastructure_blocked", "remote_flag_observed": False,
            "platform_accepted": False, "tokens": 0, "runtime_seconds": 0.0,
            "failure_classification": classification, "private_writeup_reference": None,
            "evidence_references": [str(journal.path)], "progress_reference": str(journal.path),
            "last_successful_action": None, "remaining_uncertainty": uncertainty,
            "resume_instructions": resume, "progress_summary": journal.summary()}


def solve_request(request: dict, output: pathlib.Path, *, provider=None,
                  script_executor=execute_script) -> dict:
    """Execute one challenge-first bounded model/tool/script loop."""
    output = pathlib.Path(output)
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    references = request.get("attachment_references") or []
    statement_reference = request.get("statement_reference") or ""
    statement_text = ""
    if statement_reference:
        path = pathlib.Path(statement_reference)
        if path.is_file():
            statement_text = path.read_text(errors="replace")[:65536]
    if not references and not statement_text.strip():
        return _failure_result(request, output, "blocked_missing_input",
                               ["challenge statement or artifact is unavailable"],
                               "supply authorized challenge material, then start a new run")
    if not references:
        return _failure_result(request, output, "specialist_unavailable",
                               ["statement-only category execution is not implemented"],
                               "attach an executable fixture or artifact")
    artifact = pathlib.Path(references[0]).resolve(strict=True)
    digest = _sha(artifact.read_bytes())
    expected = request.get("source_artifact_hashes") or []
    if not expected or digest != expected[0]:
        return _failure_result(request, output, "artifact_invalid",
                               ["artifact integrity mismatch"], "re-acquire the authorized artifact")
    budget = request.get("budget") or {}
    journal = ProgressJournal(output / "progress.jsonl",
                              first_action_seconds=int(budget.get("first_action_seconds", 60)),
                              first_experiment_seconds=int(budget.get("first_experiment_seconds", 180)),
                              evidence_stall_seconds=int(budget.get("evidence_stall_seconds", 480)),
                              prior_reference=(pathlib.Path(request["prior_progress_reference"])
                                               if request.get("prior_progress_reference") else None))
    provider = provider or CodexCompetitionProvider()
    category = request.get("category", "unknown")
    tools = FixedTools(artifact, category)
    schema = _script_schema(tools.allowed())
    transcript: list[dict] = []
    calls: list[dict] = []
    started = time.monotonic()
    wall = max(1, min(int(budget.get("wall_seconds", 300)), 3600))
    last_action = None
    failure = None
    candidate = None
    script_reference = None
    for turn in range(1, 9):
        if time.monotonic() - started >= wall:
            failure = "budget_exhausted"
            break
        prompt = (
            "Solve this authorized CTF challenge. The primary objective is a reproducible candidate, not "
            "platform research. Select one fixed specialist tool or emit a complete Python 3 standard-library "
            "solve script. The script reads artifact path argv[1] and prints exactly one JSON object containing "
            "candidate for Rev/Misc or input_hex for Pwn. It must derive values from the artifact and work on a "
            "fresh instance. Do not claim verification; an independent grader decides. Set tool_calls=[] because "
            "the controller dispatches tools.\nCategory: " + category + "\nStatement: " + statement_text +
            "\nArtifact SHA-256: " + digest + "\nAllowed tools: " + ", ".join(tools.allowed()) +
            "\nObservations: " + json.dumps(transcript, ensure_ascii=True)[-24000:])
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
            event = journal.record("tool_invocation", {"tool": answer["tool"],
                                                        "input_sha256": _sha(answer["input"].encode())})
            if event["duplicate"]:
                journal.record("duplicate_suppressed", {"action_sha256": event["payload_sha256"]})
                transcript.append({"duplicate_suppressed": answer["tool"],
                                   "instruction": "choose a different evidence-producing action"})
                continue
            observed = tools.call(answer["tool"], answer["input"])
            safe = {"tool": answer["tool"], "result": observed,
                    "hypothesis": answer["analysis"][:1000]}
            transcript.append(safe)
            journal.record("observation", {"tool": answer["tool"],
                                           "result_sha256": _sha(json.dumps(observed, sort_keys=True).encode()),
                                           "failure": observed.get("failure")})
            last_action = "observation:" + answer["tool"]
            if observed.get("failure") in {"tool_unavailable", "target_hash_mismatch"}:
                failure = observed["failure"]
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
        script.chmod(0o600)
        journal.record("solver_created", {"script_sha256": _sha(script_bytes)})
        payload, execution = script_executor(script, artifact, category)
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
            "solver_version": "bb-hunter-competition-runtime/2.0",
            "model_identifier": provider.model_identifier, "hypotheses": [],
            "candidate_script_reference": script_reference,
            "verification_status": "candidate_found" if candidate else
                                   "infrastructure_blocked" if failure in {
                                       "tool_unavailable", "provider_authentication",
                                       "provider_policy_denied", "provider_timeout",
                                       "provider_failure"} else "solver_failed",
            "remote_flag_observed": False, "platform_accepted": False,
            "tokens": usage["input_tokens"] + usage["output_tokens"],
            "runtime_seconds": round(time.monotonic() - started, 4),
            "failure_classification": failure, "private_writeup_reference": str(writeup),
            "evidence_references": [str(evidence_path)], "progress_reference": str(journal.path),
            "last_successful_action": last_action,
            "remaining_uncertainty": [] if candidate else ["no independently verified candidate"],
            "resume_instructions": ("import a bound independent verification receipt" if candidate else
                                    "resume with prior progress and choose a distinct experiment"),
            "progress_summary": summary}
