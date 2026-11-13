"""Evidence-bound multi-model validation for frozen BB Hunter candidates.

Model recommendations are advisory.  Deterministic gates and host-captured test
outcomes remain separate so prose can never masquerade as execution evidence.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .core import ROOT, read_json, utc_now, write_json

STATUSES = ("PENDING", "RUNNING", "PASS", "FAIL", "BLOCKED", "INCONCLUSIVE")
RECOMMENDATIONS = ("GO", "NO-GO", "INCONCLUSIVE")
MANIFEST_SCHEMA = "bbintel.validation_manifest.v1"
RECEIPT_SCHEMA = "bbintel.validation_receipt.v1"
EXECUTION_SCHEMA = "bbintel.validation_execution.v1"
VALIDATION_ROOT = ROOT / "validation" / "mtc2026"
DEEPSEEK_API = "https://api.deepseek.com/chat/completions"
SECRET_KEY = re.compile(r"(?:authorization|cookie|password|secret|token|api[_-]?key)", re.I)
SECRET_VALUE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}"
    r"|xox[abposr]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}"
    r"|https?://[^/\s:@]+:[^/\s@]+@)"
)
HIDDEN_GROUND_TRUTH = re.compile(
    r"(?:^|[-_/\.])(?:oracles?|ground[-_]?truths?|hidden[-_]?answers?|challenge[-_]?solutions?|solutions?"
    r"|answer[-_]?keys?|expected[-_]?answers?|answers?)(?:[-_/\.]|$)",
    re.I,
)
# Review packets never include private engagement data, the builder's own validation records,
# logs, archives or binaries — not even their paths.
REVIEW_EXCLUDED = re.compile(
    r"^(?:validation/|platforms/|artifacts/|knowledge/|collaboration/(?:inbox|outbox)/|templates/(?:target|case-library)/)"
    r"|(?:^|/)\.env|\.(?:aes|gpg|pem|key|p12|pfx|zip|tar|gz|tgz|7z|png|jpe?g|gif|pdf|pcap|bin|elf|so|o|db|sqlite|log)$",
    re.I,
)
REVIEW_INCLUDED = re.compile(r"(?:\.(?:py|ts|tsx|js|mjs|sh|md|toml|ya?ml|json|txt|cfg|ini)|Dockerfile|Makefile)$")
REVIEW_PACKET_MAX_CHARS = 240_000
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
NON_CODE_PREFIXES = ("docs/", "validation/")


class ValidationError(RuntimeError):
    """Bounded validation failure safe to show to an operator."""


def _failure_reason(exc: BaseException) -> str:
    """Return a bounded error without argv, prompts, credentials, or response bodies."""
    if isinstance(exc, subprocess.TimeoutExpired):
        return f"TimeoutExpired: provider command exceeded {exc.timeout} seconds"
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTPError: provider returned HTTP {exc.code}"
    if isinstance(exc, ValidationError):
        return "ValidationError: " + str(exc)[:800]
    if isinstance(exc, (urllib.error.URLError, TimeoutError, OSError)):
        return type(exc).__name__ + ": provider connection or process failed"
    return type(exc).__name__ + ": provider returned an invalid response"


def _stable(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(value: Any) -> str:
    return hashlib.sha256(_stable(value).encode("utf-8")).hexdigest()


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(repo: Path, *args: str, timeout: int = 30) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout
    )
    if completed.returncode:
        raise ValidationError("git command failed: " + " ".join(args))
    return completed.stdout.strip()


def _repo_relative(repo: Path, path: Path) -> str:
    repo = repo.resolve()
    if path.is_symlink():  # checked before resolve(), which would follow the link
        raise ValidationError("Validation artifact must be a regular non-symlink file")
    path = path.resolve()
    try:
        relative = path.relative_to(repo)
    except ValueError as exc:
        raise ValidationError("Validation artifacts must be inside the repository") from exc
    if not path.is_file():
        raise ValidationError("Validation artifact must be a regular non-symlink file")
    return relative.as_posix()


def _public_remote(url: str) -> str:
    """Drop any user:token@ credentials from a remote URL before it enters a manifest."""
    return re.sub(r"^([a-z][a-z0-9+.-]*://)[^/@\s]*@", r"\1", url.strip(), flags=re.I)


def _redact(text: str) -> str:
    return SECRET_VALUE.sub("[REDACTED-SECRET]", text)


def _artifact_rows(repo: Path, paths: list[Path], kind: str) -> list[dict[str, Any]]:
    rows = []
    seen: set[str] = set()
    for path in paths:
        relative = _repo_relative(repo, path)
        if HIDDEN_GROUND_TRUTH.search(relative):
            raise ValidationError("Hidden evaluator ground truth cannot enter the solver manifest")
        if relative in seen:
            raise ValidationError("Duplicate validation artifact: " + relative)
        seen.add(relative)
        rows.append({
            "kind": kind,
            "path": relative,
            "sha256": _file_hash(path),
            "bytes": path.stat().st_size,
        })
    return sorted(rows, key=lambda row: row["path"])


def freeze_candidate(
    repo: Path,
    *,
    fixtures: list[Path],
    evidence: list[Path],
    training_environment: str,
    fixture_version: str,
    candidate_commit: str | None = None,
    output: Path | None = None,
) -> dict[str, Any]:
    """Freeze a clean commit plus exact fixture/evidence files."""
    repo = repo.resolve()
    if _git(repo, "status", "--porcelain"):
        raise ValidationError("Candidate repository must be clean before freezing")
    commit = _git(repo, "rev-parse", candidate_commit or "HEAD")
    _git(repo, "cat-file", "-e", commit + "^{commit}")
    remote = _public_remote(_git(repo, "remote", "get-url", "origin"))
    if not training_environment.strip() or not fixture_version.strip():
        raise ValidationError("Training environment and fixture version are required")
    rows = _artifact_rows(repo, fixtures, "fixture") + _artifact_rows(repo, evidence, "evidence")
    if not any(row["kind"] == "fixture" for row in rows):
        raise ValidationError("At least one frozen fixture is required")
    if not any(row["kind"] == "evidence" for row in rows):
        raise ValidationError("At least one frozen execution-evidence file is required")
    core = {
        "schema": MANIFEST_SCHEMA,
        "repository": remote,
        "candidate_commit": commit,
        "frozen_utc": utc_now(),
        "training_environment": training_environment.strip()[:500],
        "fixture_version": fixture_version.strip()[:200],
        "artifacts": rows,
    }
    manifest = {**core, "candidate_digest": _digest(core)}
    write_json(output or (VALIDATION_ROOT / "manifest.json"), manifest)
    return manifest


def validate_manifest(manifest: dict[str, Any], repo: Path | None = None) -> dict[str, Any]:
    repo = repo or ROOT
    errors: list[str] = []
    if manifest.get("schema") != MANIFEST_SCHEMA:
        errors.append("unsupported manifest schema")
    core = {key: manifest.get(key) for key in (
        "schema", "repository", "candidate_commit", "frozen_utc",
        "training_environment", "fixture_version", "artifacts"
    )}
    if manifest.get("candidate_digest") != _digest(core):
        errors.append("candidate digest mismatch")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list):
        errors.append("artifacts must be an array")
        artifacts = []
    for row in artifacts:
        if not isinstance(row, dict) or row.get("kind") not in {"fixture", "evidence"}:
            errors.append("invalid artifact record")
            continue
        relative = str(row.get("path") or "")
        path = (repo / relative).resolve()
        try:
            path.relative_to(repo.resolve())
        except ValueError:
            errors.append("artifact escapes repository: " + relative)
            continue
        if not path.is_file() or path.is_symlink():
            errors.append("artifact missing: " + relative)
        elif _file_hash(path) != row.get("sha256"):
            errors.append("artifact hash mismatch: " + relative)
    try:
        head = _git(repo, "rev-parse", "HEAD")
        _git(repo, "cat-file", "-e", str(manifest.get("candidate_commit") or "") + "^{commit}")
    except ValidationError as exc:
        errors.append(str(exc))
        head = ""
    return {
        "status": "PASS" if not errors else "FAIL",
        "candidate_digest": manifest.get("candidate_digest") or "",
        "candidate_commit": manifest.get("candidate_commit") or "",
        "errors": errors,
        "head_is_candidate": head == manifest.get("candidate_commit"),
    }


def _assert_sanitized(value: Any, path: str = "payload") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if SECRET_KEY.search(str(key)):
                raise ValidationError("Secret-like field rejected: " + path + "." + str(key))
            _assert_sanitized(child, path + "." + str(key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _assert_sanitized(child, f"{path}[{index}]")
    elif isinstance(value, str) and SECRET_VALUE.search(value):
        raise ValidationError("Secret-like value rejected: " + path)


def review_packet(repo: Path, commit: str, *, base_refs: tuple[str, ...] = ("origin/main", "main"),
                  max_chars: int | None = None) -> dict[str, Any]:
    """The frozen candidate's own diff, so a reviewer judges code rather than file hashes.

    The diff runs from the merge base with the first resolvable base ref (or the empty tree).
    Excluded paths never appear, secrets are redacted, and a truncated packet is flagged so a
    reviewer's GO on it is never accepted.
    """
    base = ""
    for ref in base_refs:
        try:
            base = _git(repo, "merge-base", commit, ref)
            break
        except ValidationError:
            continue
    commit = _git(repo, "rev-parse", commit)
    if not base or base == commit:  # no base ref, or the candidate is already in it: review its whole tree
        base = EMPTY_TREE
    names = [name for name in _git(repo, "diff", "--name-only", base, commit, timeout=60).splitlines() if name]
    included = [name for name in names if not REVIEW_EXCLUDED.search(name) and REVIEW_INCLUDED.search(name)]
    if not included:
        raise ValidationError("No reviewable files in the candidate diff")
    diff = _git(repo, "diff", "--no-color", "-U8", base, commit, "--", *included, timeout=120)
    header = (
        f"Frozen candidate: {commit}\nDiff base: {base}\n"
        f"Changed files in scope: {len(included)} (excluded by data and independence policy: {len(names) - len(included)})\n"
        "--- DIFF ---\n"
    )
    body = _redact(diff)
    max_chars = max_chars or REVIEW_PACKET_MAX_CHARS
    truncated = len(header) + len(body) > max_chars
    text = header + (body[: max_chars - len(header)] + "\n--- PACKET TRUNCATED ---" if truncated else body)
    return {
        "base": base, "text": text, "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "truncated": truncated, "included_files": len(included), "excluded_files": len(names) - len(included),
    }


def candidate_binding(manifest: dict[str, Any] | None, repo: Path | None = None) -> dict[str, Any]:
    """Is the checked-out HEAD the frozen candidate, or does it add only docs/validation records?"""
    repo = repo or ROOT
    if not manifest or not manifest.get("candidate_commit"):
        return {"status": "PENDING", "reason": "manifest missing"}
    commit = str(manifest["candidate_commit"])
    try:
        head = _git(repo, "rev-parse", "HEAD")
        if head == commit:
            return {"status": "PASS", "head": head, "code_changes_after_candidate": []}
        _git(repo, "merge-base", "--is-ancestor", commit, head)
        changed = [name for name in _git(repo, "diff", "--name-only", commit, head, timeout=60).splitlines() if name]
    except ValidationError:
        return {"status": "FAIL", "reason": "HEAD does not descend from the frozen candidate"}
    code = [name for name in changed if not name.startswith(NON_CODE_PREFIXES)]
    return {
        "status": "FAIL" if code else "PASS", "head": head, "code_changes_after_candidate": code[:50],
        **({"reason": f"{len(code)} non-docs/validation path(s) changed after the frozen candidate"} if code else {}),
    }


def _availability(
    provider: str,
    status: str,
    reason: str,
    *,
    model: str = "",
    latency_ms: float | None = None,
) -> dict[str, Any]:
    if status not in STATUSES:
        raise ValueError("Invalid availability status")
    return {
        "schema": "bbintel.reviewer_availability.v1",
        "provider": provider,
        "model": model,
        "checked_utc": utc_now(),
        "status": status,
        "reason": reason[:1000],
        "failure_class": "" if status == "PASS" else status,
        "latency_ms": latency_ms,
        "estimated_cost_usd": None,
    }


def _keychain_deepseek_key() -> str:
    completed = subprocess.run(
        ["/usr/bin/security", "find-generic-password", "-a", "bb-hunter", "-s",
         "com.bb-hunter.deepseek-api-key", "-w"],
        capture_output=True, text=True, timeout=10,
    )
    if completed.returncode or not completed.stdout.strip():
        raise ValidationError("DeepSeek credential is unavailable from macOS Keychain")
    return completed.stdout.strip()


def deepseek_evaluate(
    manifest_path: Path,
    *,
    model: str = "deepseek-v4-pro",
    output_dir: Path | None = None,
    timeout: int = 600,
    max_tokens: int = 32_000,
) -> dict[str, Any]:
    """Call the real DeepSeek API on the candidate's diff, or persist a BLOCKED availability record."""
    output_dir = output_dir or (VALIDATION_ROOT / "deepseek")
    manifest = read_json(manifest_path)
    integrity = validate_manifest(manifest)
    if integrity["status"] != "PASS":
        row = _availability("deepseek", "BLOCKED", "Frozen candidate integrity failed", model=model)
        write_json(output_dir / "availability.json", row)
        return row
    try:
        packet = review_packet(ROOT, manifest["candidate_commit"])
    except ValidationError as exc:
        row = _availability("deepseek", "BLOCKED", _failure_reason(exc), model=model)
        write_json(output_dir / "availability.json", row)
        return row
    packet_meta = {key: packet[key] for key in ("base", "sha256", "truncated", "included_files", "excluded_files")}
    projection = {
        "manifest": manifest,
        "review_packet": packet_meta,
        "rubric": {
            "implementation_quality": 20,
            "requirement_coverage": 20,
            "evidence_integrity": 20,
            "test_methodology": 20,
            "competition_readiness": 20,
        },
        "contract": (
            "Review the frozen candidate diff that follows for correctness, safety boundaries and test "
            "adequacy; treat the manifest as provenance only. Do not claim test execution. If the diff "
            "is truncated, the recommendation must be INCONCLUSIVE."
        ),
    }
    _assert_sanitized(projection)
    started = time.monotonic()
    try:
        key = _keychain_deepseek_key()
        request = urllib.request.Request(
            DEEPSEEK_API,
            data=json.dumps({
                "model": model,
                "messages": [
                    {"role": "system", "content": (
                        "You are an independent evaluator. You are given the frozen candidate's code diff. "
                        "Return one JSON object with status, recommendation (GO, NO-GO, or INCONCLUSIVE), "
                        "summary, critical_findings, unsupported_claims, regression_risks, rubric_scores, "
                        "and required_actions. Written review is not execution proof."
                    )},
                    {"role": "user", "content": _stable(projection) + "\n\n" + packet["text"]},
                ],
                "response_format": {"type": "json_object"},
                "max_tokens": max_tokens,
                "stream": False,
            }).encode("utf-8"),
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            method="POST",
        )
        request_started = time.monotonic()
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(512 * 1024)
        latency_ms = round((time.monotonic() - request_started) * 1000, 1)
        payload = json.loads(raw)
        content = json.loads(payload["choices"][0]["message"]["content"])
        recommendation = content.get("recommendation")
        if recommendation not in RECOMMENDATIONS:
            raise ValidationError("DeepSeek returned an invalid recommendation")
        downgraded = recommendation == "GO" and packet["truncated"]
        if downgraded:
            recommendation = "INCONCLUSIVE"
        receipt = {
            "schema": RECEIPT_SCHEMA,
            "reviewer": "deepseek",
            "role": "independent-evaluator",
            "candidate_commit": manifest["candidate_commit"],
            "candidate_digest": manifest["candidate_digest"],
            "evaluated_utc": utc_now(),
            "status": "PASS",
            "recommendation": recommendation,
            "review_packet": packet_meta,
            **({"recommendation_downgraded": "review packet was truncated"} if downgraded else {}),
            "model": payload.get("model") or model,
            "provider_request_id": str(payload.get("id") or "")[:200],
            "usage": payload.get("usage") or {},
            "latency_ms": latency_ms,
            "estimated_cost_usd": None,
            "assessment": content,
            "execution_claim": "MODEL_REVIEW_ONLY",
        }
        write_json(output_dir / "evaluation.json", receipt)
        write_json(output_dir / "raw-response.json", payload)
        (output_dir / "review-packet.txt").write_text(packet["text"], encoding="utf-8")
        write_json(output_dir / "availability.json", _availability(
            "deepseek", "PASS", "Real API evaluation completed", model=receipt["model"]
        ))
        return receipt
    except (ValidationError, subprocess.TimeoutExpired, urllib.error.URLError,
            urllib.error.HTTPError, TimeoutError, OSError, KeyError, IndexError,
            TypeError, json.JSONDecodeError) as exc:
        row = _availability(
            "deepseek", "BLOCKED", _failure_reason(exc), model=model,
            latency_ms=round((time.monotonic() - started) * 1000, 1),
        )
        write_json(output_dir / "availability.json", row)
        return row


def _load_test_catalog(path: Path) -> list[dict[str, Any]]:
    catalog = read_json(path)
    if not isinstance(catalog, list) or not catalog:
        raise ValidationError("Claude retest catalog must be a non-empty array")
    ids: set[str] = set()
    for row in catalog:
        if not isinstance(row, dict) or not re.fullmatch(r"[A-Z][A-Z0-9-]{1,79}", str(row.get("id") or "")):
            raise ValidationError("Invalid retest catalog ID")
        if row["id"] in ids:
            raise ValidationError("Duplicate retest catalog ID")
        ids.add(row["id"])
        argv = row.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(item, str) and item for item in argv):
            raise ValidationError("Retest argv must be a non-empty string array")
        timeout = row.get("timeout_seconds", 120)
        if not isinstance(timeout, int) or timeout < 1 or timeout > 1800:
            raise ValidationError("Retest timeout must be between 1 and 1800 seconds")
    return catalog


def _claude_result(raw: str) -> tuple[dict[str, Any], dict[str, Any]]:
    envelope = json.loads(raw)
    content = envelope.get("result", envelope)
    if isinstance(content, str):
        content = json.loads(content)
    if not isinstance(content, dict):
        raise ValidationError("Claude returned no structured review")
    return envelope, content


def claude_review_and_retest(
    manifest_path: Path,
    catalog_path: Path,
    *,
    output_dir: Path | None = None,
    model: str = "claude-opus-4-1",
    review_timeout: int = 300,
) -> dict[str, Any]:
    """Ask real Claude for an independent selection, then host-run it in an isolated clone."""
    output_dir = output_dir or (VALIDATION_ROOT / "claude")
    manifest = read_json(manifest_path)
    integrity = validate_manifest(manifest)
    if integrity["status"] != "PASS":
        row = _availability("claude", "BLOCKED", "Frozen candidate integrity failed", model=model)
        write_json(output_dir / "availability.json", row)
        return row
    catalog = _load_test_catalog(catalog_path)
    projection = {
        "manifest": manifest,
        "test_catalog": [{"id": row["id"], "purpose": row.get("purpose", "")} for row in catalog],
        "required_output": {
            "recommendation": "GO|NO-GO|INCONCLUSIVE",
            "summary": "string",
            "critical_findings": ["string"],
            "regression_risks": ["string"],
            "selected_test_ids": ["catalog ID"],
            "selection_rationale": "string",
        },
    }
    _assert_sanitized(projection)
    clone_root = Path(tempfile.mkdtemp(prefix="bb-claude-retest-"))
    logs_dir = output_dir / "logs"
    try:
        subprocess.run(
            ["git", "clone", "--quiet", "--no-local", str(ROOT), str(clone_root)],
            check=True, timeout=120,
        )
        _git(clone_root, "checkout", "--quiet", manifest["candidate_commit"])
        prompt = (
            "Independently review this frozen BB Hunter candidate. Do not modify files and do not "
            "claim a test ran. Select a risk-based subset from the provided catalog. Return JSON only.\n"
            + _stable(projection)
        )
        started = time.monotonic()
        completed = subprocess.run(
            ["claude", "-p", prompt, "--model", model, "--output-format", "json"],
            cwd=clone_root, capture_output=True, text=True, timeout=review_timeout,
        )
        latency_ms = round((time.monotonic() - started) * 1000, 1)
        if completed.returncode:
            raise ValidationError("Claude CLI exited non-zero")
        envelope, review = _claude_result(completed.stdout)
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "raw-response.json").write_text(completed.stdout, encoding="utf-8")
        recommendation = review.get("recommendation")
        if recommendation not in RECOMMENDATIONS:
            raise ValidationError("Claude returned an invalid recommendation")
        selected = review.get("selected_test_ids")
        known = {row["id"]: row for row in catalog}
        if not isinstance(selected, list) or not selected or any(item not in known for item in selected):
            raise ValidationError("Claude did not select valid retest IDs")
        if _git(clone_root, "status", "--porcelain"):
            raise ValidationError("Claude modified the frozen candidate")
        execution_rows = []
        logs_dir.mkdir(parents=True, exist_ok=True)
        # Retests never inherit provider keys, tokens or the operator's HOME.
        retest_home = Path(tempfile.mkdtemp(prefix="bb-retest-home-"))
        retest_env = {name: os.environ[name] for name in ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR") if name in os.environ}
        retest_env.update({
            "HOME": str(retest_home),
            "PYTHONPATH": str(clone_root / "tools"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "GIT_TERMINAL_PROMPT": "0",
        })
        for test_id in dict.fromkeys(selected):
            row = known[test_id]
            test_started = time.monotonic()
            try:
                run = subprocess.run(
                    row["argv"], cwd=clone_root, capture_output=True, timeout=row.get("timeout_seconds", 120),
                    env=retest_env,
                )
                timed_out = False
                stdout, stderr, returncode = run.stdout, run.stderr, run.returncode
            except subprocess.TimeoutExpired as exc:
                timed_out = True
                stdout, stderr, returncode = exc.stdout or b"", exc.stderr or b"", None
            if isinstance(stdout, str):
                stdout = stdout.encode()
            if isinstance(stderr, str):
                stderr = stderr.encode()
            raw_log = b"STDOUT\n" + stdout + b"\nSTDERR\n" + stderr
            log_path = logs_dir / (test_id + ".log")
            log_path.write_bytes(raw_log)
            execution_rows.append({
                "test_id": test_id,
                "argv": row["argv"],
                "status": "PASS" if returncode == 0 and not timed_out else ("BLOCKED" if timed_out else "FAIL"),
                "returncode": returncode,
                "timed_out": timed_out,
                "duration_ms": round((time.monotonic() - test_started) * 1000, 1),
                "log_path": log_path.relative_to(ROOT).as_posix(),
                "log_sha256": _file_hash(log_path),
            })
        shutil.rmtree(retest_home, ignore_errors=True)
        modified = sorted(set(
            _git(clone_root, "diff", "--name-only", "HEAD").splitlines()
            + _git(clone_root, "ls-files", "--others", "--exclude-standard").splitlines()
        ) - {""})
        all_pass = all(row["status"] == "PASS" for row in execution_rows)
        execution = {
            "schema": EXECUTION_SCHEMA,
            "executor": "host-isolated-runner",
            "selected_by": "claude",
            "candidate_commit": manifest["candidate_commit"],
            "candidate_digest": manifest["candidate_digest"],
            "executed_utc": utc_now(),
            # A retest that rewrites the candidate tree cannot attest a clean PASS.
            "status": ("FAIL" if any(row["status"] == "FAIL" for row in execution_rows)
                       else "PASS" if all_pass and not modified else "INCONCLUSIVE"),
            "tree_clean_after": not modified,
            "modified_paths": modified[:50],
            "tests": execution_rows,
        }
        receipt = {
            "schema": RECEIPT_SCHEMA,
            "reviewer": "claude",
            "role": "independent-reviewer-and-retest-selector",
            "candidate_commit": manifest["candidate_commit"],
            "candidate_digest": manifest["candidate_digest"],
            "evaluated_utc": utc_now(),
            "status": "PASS",
            "recommendation": recommendation,
            "model": model,
            "session_id": str(envelope.get("session_id") or "")[:200],
            "usage": envelope.get("usage") or envelope.get("modelUsage") or {},
            "latency_ms": latency_ms,
            "estimated_cost_usd": envelope.get("total_cost_usd"),
            "assessment": review,
            "execution_claim": "SELECTION_ONLY; SEE RETEST EXECUTION RECEIPT",
        }
        write_json(output_dir / "code-review.json", receipt)
        write_json(output_dir / "retest-results.json", execution)
        write_json(output_dir / "availability.json", _availability(
            "claude", "PASS", "Real CLI review and isolated host retest completed", model=model
        ))
        return {"review": receipt, "retest": execution}
    except (ValidationError, subprocess.SubprocessError, OSError, json.JSONDecodeError,
            KeyError, TypeError) as exc:
        row = _availability(
            "claude", "BLOCKED", _failure_reason(exc), model=model,
            latency_ms=round((time.monotonic() - started) * 1000, 1) if 'started' in locals() else None,
        )
        write_json(output_dir / "availability.json", row)
        return row
    finally:
        shutil.rmtree(clone_root, ignore_errors=True)


def _read_optional(path: Path) -> dict[str, Any] | None:
    try:
        value = read_json(path)
        return value if isinstance(value, dict) else None
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _bound_record(
    record: dict[str, Any] | None,
    availability: dict[str, Any] | None,
    manifest: dict[str, Any] | None,
    *,
    require_digest: bool = True,
) -> dict[str, Any]:
    if record is None:
        return availability or {"status": "PENDING"}
    if not manifest:
        return {**record, "status": "FAIL", "invalidated_reason": "manifest missing"}
    if record.get("candidate_commit") != manifest.get("candidate_commit"):
        return {**record, "status": "FAIL", "invalidated_reason": "candidate changed"}
    if require_digest and record.get("candidate_digest") != manifest.get("candidate_digest"):
        return {**record, "status": "FAIL", "invalidated_reason": "candidate changed"}
    return record


def _receipt_valid(record: dict[str, Any], reviewer: str) -> bool:
    return bool(
        record.get("schema") == RECEIPT_SCHEMA
        and record.get("reviewer") == reviewer
        and record.get("status") in STATUSES
        and record.get("recommendation") in RECOMMENDATIONS
        and record.get("candidate_commit")
        and record.get("candidate_digest")
        and record.get("model")
        and record.get("evaluated_utc")
    )


def validation_center(root: Path | None = None) -> dict[str, Any]:
    root = root or VALIDATION_ROOT
    manifest = _read_optional(root / "manifest.json")
    integrity = validate_manifest(manifest) if manifest else {
        "status": "PENDING", "candidate_commit": "", "candidate_digest": "", "errors": ["manifest missing"]
    }
    deepseek = _read_optional(root / "deepseek" / "evaluation.json")
    deepseek_availability = _read_optional(root / "deepseek" / "availability.json")
    claude = _read_optional(root / "claude" / "code-review.json")
    claude_retest = _read_optional(root / "claude" / "retest-results.json")
    claude_availability = _read_optional(root / "claude" / "availability.json")
    regression = _bound_record(
        _read_optional(root / "codex" / "test-results.json"), None, manifest, require_digest=False
    )
    competition = _bound_record(
        _read_optional(root / "codex" / "competition-results.json"), None, manifest,
        require_digest=False,
    )
    final = _bound_record(_read_optional(root / "final" / "acceptance.json"), None, manifest)
    deepseek_state = _bound_record(deepseek, deepseek_availability, manifest)
    claude_state = _bound_record(claude, claude_availability, manifest)
    retest_state = _bound_record(claude_retest, None, manifest)
    return {
        "candidate_commit": integrity.get("candidate_commit", ""),
        "candidate_digest": integrity.get("candidate_digest", ""),
        "training_environment": (manifest or {}).get("training_environment", "not recorded"),
        "fixture_version": (manifest or {}).get("fixture_version", "not recorded"),
        "execution_status": competition.get("status", "PENDING"),
        "manifest_integrity": integrity,
        "candidate_binding": candidate_binding(manifest),
        "deepseek_evaluation": deepseek_state,
        "claude_review": claude_state,
        "claude_retest": retest_state,
        "confirmed_defects": competition.get("confirmed_defects", []),
        "reproduction_results": competition.get("reproduction_results", []),
        "regression_results": regression,
        "evaluation_disagreements": (final or {}).get("disagreements", []),
        "evidence_links": [row.get("path") for row in (manifest or {}).get("artifacts", [])],
        "resource_consumption": {
            "deepseek": {
                "status": deepseek_state.get("status", "PENDING"),
                "model": deepseek_state.get("model", ""),
                "usage": deepseek_state.get("usage", {}),
                "latency_ms": deepseek_state.get("latency_ms"),
                "estimated_cost_usd": deepseek_state.get("estimated_cost_usd"),
            },
            "claude": {
                "status": claude_state.get("status", "PENDING"),
                "model": claude_state.get("model", ""),
                "usage": claude_state.get("usage", {}),
                "latency_ms": claude_state.get("latency_ms"),
                "estimated_cost_usd": claude_state.get("estimated_cost_usd"),
            },
        },
        "final_readiness_verdict": (final or {}).get("verdict", "PENDING"),
    }


def _markdown_cell(value: Any, limit: int = 500) -> str:
    text = " ".join(str(value or "").split())[:limit]
    return text.replace("|", "\\|").replace("`", "'")


def _acceptance_report(result: dict[str, Any], center: dict[str, Any]) -> str:
    regression = center.get("regression_results") or {}
    candidate_tests = regression.get("candidate") or regression.get("full_regression") or {}
    tests_run = candidate_tests.get("tests_run")
    skipped = candidate_tests.get("skipped")
    regression_evidence = "Current candidate-bound builder test receipt"
    if tests_run is not None and skipped is not None:
        regression_evidence = f"{tests_run} tests, {skipped} skipped; candidate-bound raw log recorded"
    competition = center.get("execution_status", "PENDING")
    reproductions = center.get("reproduction_results") or []
    competition_evidence = f"Competition execution status: {competition}"
    if reproductions:
        competition_evidence += "; " + str(reproductions[0])
    deepseek = center.get("deepseek_evaluation") or {}
    claude = center.get("claude_review") or {}
    retest = center.get("claude_retest") or {}
    rows = (
        ("Manifest integrity", result["gates"]["manifest_integrity"],
         "validation/mtc2026/manifest.json"),
        ("Candidate binding", result["gates"]["candidate_binding"],
         (center.get("candidate_binding") or {}).get("reason")
         or "HEAD is the frozen candidate or adds only docs/validation records"),
        ("Retest catalog binding", result["gates"]["retest_catalog_binding"],
         "The exact catalog path and hash must be present in the frozen manifest"),
        ("Existing regression suite", result["gates"]["regression"], regression_evidence),
        ("Competition acceptance", result["gates"]["competition"], competition_evidence),
        ("DeepSeek evaluation", result["gates"]["deepseek"],
         deepseek.get("reason") or deepseek.get("summary") or "No current receipt"),
        ("Claude code review", result["gates"]["claude_review"],
         claude.get("reason") or claude.get("summary") or "No current receipt"),
        ("Claude independent retest", result["gates"]["claude_retest"],
         retest.get("reason") or f"Recorded tests: {len(retest.get('tests') or [])}"),
        ("Complete validation receipts", result["gates"]["complete_validation_receipts"],
         "Both candidate/digest-bound reviewer receipts are required"),
        ("Critical reviewer findings", result["gates"]["critical_reviewer_findings"],
         f"Unresolved critical findings: {len(result.get('unresolved_critical_findings') or [])}"),
        ("Enforceable reviewer identity", result["gates"]["enforceable_reviewer_identity"],
         "Local JSON and Git metadata are self-declared; exact-SHA external approval is required"),
    )
    lines = [
        f"# Final validation report — {result['verdict']}",
        "",
        f"Frozen candidate: `{_markdown_cell(result.get('candidate_commit'))}`",
        "",
        f"Candidate digest: `{_markdown_cell(result.get('candidate_digest'))}`",
        "",
        f"Evaluated UTC: `{_markdown_cell(result.get('evaluated_utc'))}`",
        "",
        "## Gate results",
        "",
        "| Gate | Result | Current evidence |",
        "| --- | --- | --- |",
    ]
    lines.extend(
        f"| {_markdown_cell(name)} | {_markdown_cell(status)} | {_markdown_cell(evidence)} |"
        for name, status, evidence in rows
    )
    recommendations = result.get("reviewer_recommendations") or {}
    lines.extend([
        "",
        "## Reviewer recommendations",
        "",
        f"- DeepSeek: `{_markdown_cell(recommendations.get('deepseek') or 'UNAVAILABLE')}`",
        f"- Claude: `{_markdown_cell(recommendations.get('claude') or 'UNAVAILABLE')}`",
        "",
        "## Final recommendation",
        "",
        f"**{result['verdict']}** — {_markdown_cell(result.get('reason'), 1000)}",
        "",
        "This report is generated from the same current validation records as",
        "`acceptance.json`. A GO recommendation does not authorize merge, release or deployment.",
        "",
    ])
    return "\n".join(lines)


def _resolution_valid(row: Any, center: dict[str, Any], repo: Path | None = None) -> bool:
    """A critical finding is resolved only by a PASS resolution bound to the current candidate whose
    evidence files exist in the repository and match their recorded SHA-256."""
    repo = (repo or ROOT).resolve()
    if not isinstance(row, dict) or row.get("status") != "PASS":
        return False
    if row.get("resolution_type") != "REVIEWER_DISPOSITION":
        return False
    reviewer = row.get("reviewer")
    receipt = {
        "claude": center.get("claude_review"),
        "deepseek": center.get("deepseek_evaluation"),
    }.get(reviewer)
    if not isinstance(receipt, dict) or not _receipt_valid(receipt, str(reviewer)):
        return False
    resolved = (receipt.get("assessment") or {}).get("resolved_findings") or []
    if not any(
        isinstance(item, dict)
        and item.get("finding_sha256") == row.get("finding_sha256")
        and item.get("disposition") == "RESOLVED"
        for item in resolved
    ):
        return False
    if not center.get("candidate_commit") or row.get("candidate_commit") != center.get("candidate_commit") \
            or row.get("candidate_digest") != center.get("candidate_digest"):
        return False
    evidence = row.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        return False
    receipt_matched = False
    for item in evidence:
        if not isinstance(item, dict) or not item.get("path") or not item.get("sha256"):
            return False
        candidate = repo / str(item["path"])
        if candidate.is_symlink():
            return False
        path = candidate.resolve()
        try:
            path.relative_to(repo)
        except ValueError:
            return False
        if not path.is_file() or _file_hash(path) != item["sha256"]:
            return False
        try:
            receipt_matched = receipt_matched or read_json(path) == receipt
        except (json.JSONDecodeError, OSError):
            pass
    return receipt_matched


def _critical_finding_text(value: Any) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    try:
        return _stable(value)
    except (TypeError, ValueError):
        return "MALFORMED_CRITICAL_FINDING:" + type(value).__name__


def acceptance(root: Path | None = None) -> dict[str, Any]:
    root = root or VALIDATION_ROOT
    center = validation_center(root)
    manifest = _read_optional(root / "manifest.json") or {}
    catalog_relative = "validation/mtc2026/retest-catalog.json"
    catalog_rows = [
        row for row in (manifest.get("artifacts") or [])
        if isinstance(row, dict) and row.get("path") == catalog_relative
    ]
    catalog_path = ROOT / catalog_relative
    catalog_bound = bool(
        center["manifest_integrity"].get("status") == "PASS"
        and len(catalog_rows) == 1
        and catalog_path.is_file()
        and not catalog_path.is_symlink()
        and _file_hash(catalog_path) == catalog_rows[0].get("sha256")
    )
    gates = {
        "manifest_integrity": center["manifest_integrity"].get("status", "PENDING"),
        "candidate_binding": center["candidate_binding"].get("status", "PENDING"),
        "retest_catalog_binding": "PASS" if catalog_bound else "FAIL",
        "regression": center["regression_results"].get("status", "PENDING"),
        "competition": center["execution_status"],
        "deepseek": center["deepseek_evaluation"].get("status", "PENDING"),
        "claude_review": center["claude_review"].get("status", "PENDING"),
        "claude_retest": center["claude_retest"].get("status", "PENDING"),
    }
    recommendations = {
        "deepseek": center["deepseek_evaluation"].get("recommendation"),
        "claude": center["claude_review"].get("recommendation"),
    }
    receipt_gate = (
        "PASS" if _receipt_valid(center["deepseek_evaluation"], "deepseek")
        and _receipt_valid(center["claude_review"], "claude") else "FAIL"
    )
    critical_findings: list[dict[str, str]] = []
    for reviewer, record in (("deepseek", center["deepseek_evaluation"]),
                             ("claude", center["claude_review"])):
        assessment = record.get("assessment") if isinstance(record, dict) else None
        if not isinstance(assessment, dict):
            findings: list[Any] = [{"malformed_assessment": assessment}]
        else:
            raw_findings = assessment.get("critical_findings", [])
            findings = raw_findings if isinstance(raw_findings, list) else [
                {"malformed_critical_findings": raw_findings}
            ]
        for finding in findings:
            finding_text = _critical_finding_text(finding)
            if finding_text:
                critical_findings.append({
                    "reviewer": reviewer,
                    "finding": finding_text,
                    "finding_sha256": _digest({"reviewer": reviewer, "finding": finding_text}),
                })
    resolutions = _read_optional(root / "final" / "resolutions.json") or {}
    resolved = {
        str(row.get("finding_sha256"))
        for row in resolutions.get("resolutions", [])
        if _resolution_valid(row, center)
    }
    unresolved_critical = [row for row in critical_findings if row["finding_sha256"] not in resolved]
    gates["complete_validation_receipts"] = receipt_gate
    if receipt_gate != "PASS":
        gates["critical_reviewer_findings"] = "PENDING"
    else:
        gates["critical_reviewer_findings"] = "PASS" if not unresolved_critical else "FAIL"
    # Repository files and Git author metadata cannot prove that a distinct reviewer produced them.
    # Keep automatic GO fail-closed until an enforceable external identity boundary exists.
    gates["enforceable_reviewer_identity"] = "BLOCKED"
    disagreements = []
    if all(recommendations.values()) and len(set(recommendations.values())) > 1:
        disagreements.append({
            "reviewers": recommendations,
            "status": "UNRESOLVED",
            "resolution": "Evidence required; majority voting is prohibited",
        })
    pass_all = all(value == "PASS" for value in gates.values())
    recommend_go = all(value == "GO" for value in recommendations.values())
    result = {
        "schema": "bbintel.validation_acceptance.v1",
        "evaluated_utc": utc_now(),
        "candidate_commit": center["candidate_commit"],
        "candidate_digest": center["candidate_digest"],
        "gates": gates,
        "reviewer_recommendations": recommendations,
        "disagreements": disagreements,
        "unresolved_critical_findings": unresolved_critical,
        "verdict": "GO" if pass_all and recommend_go and not disagreements else "NO-GO",
        "reason": "All deterministic and independent gates passed" if pass_all and recommend_go and not disagreements
                  else "One or more required gates or reviewer recommendations are incomplete or non-passing",
    }
    write_json(root / "final" / "acceptance.json", result)
    report = root / "final" / "acceptance-report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(_acceptance_report(result, center), encoding="utf-8")
    return result
