#!/usr/bin/env python3
"""Target-free Codex CLI readiness gate for matched bridge benchmarks."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from bbintel.agent_runner import CodexPlanner, classify_codex_failure
from bbintel.satoki_bridge import StdioSatokiPlanner


def command_status(command: list[str], *, kind: str) -> dict:
    completed = subprocess.run(command, text=True, capture_output=True,
                               timeout=20, check=False)
    value = {
        "exit_code": completed.returncode,
        "stdout_bytes": len(completed.stdout.encode()),
        "stderr_bytes": len(completed.stderr.encode()),
    }
    if completed.returncode:
        value.update(classify_codex_failure(
            completed.stdout, completed.stderr).metadata())
        value["exit_code"] = completed.returncode
    elif kind == "version":
        match = re.search(r"\bcodex-cli\s+([0-9][0-9A-Za-z._-]*)", completed.stdout)
        value["version"] = match.group(1) if match else "unknown"
    elif kind == "login":
        value["authenticated"] = True
    return value


def harmless_state() -> dict:
    return {
        "mission": {"id": "PREFLIGHT-NO-TARGET",
                    "target": {"platform": "none", "name": "provider-readiness"},
                    "scope_ref": "sha256:no-target-preflight"},
        "pins": {},
        "remaining_budget": {"requests": 0, "time_seconds": 120, "tokens": 100000,
                             "max_planner_call_tokens": 100000},
        "surface_catalog": [], "actors": [],
        "observation_graph": {"resources": [], "decisions": [], "state_epoch": 0},
        "recent_results": [], "cleanup_outstanding": [], "incomplete_validation": [],
        "request_journal_unresolved": [], "planner_plan": {},
        "documented_context": {}, "context_kb": {},
        "rules": {"planner_cannot_execute": True, "planner_cannot_confirm": True,
                  "provenance_labels": ["UNKNOWN"],
                  "confirmation_owner": "BB Hunter canonical evidence gate"},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--codex-bin", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--satoki-binary", type=Path, required=True)
    parser.add_argument("--satoki-checkout", type=Path, required=True)
    parser.add_argument("--satoki-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.attempts < 1 or args.attempts > 5:
        parser.error("--attempts must be between 1 and 5")

    started = time.monotonic()
    resolved_codex = shutil.which("codex")
    if resolved_codex is None or Path(resolved_codex).resolve() != args.codex_bin.resolve():
        parser.error("--codex-bin must match the codex executable resolved by PATH")
    report = {
        "schema": "satoki2.bb.codex-preflight.v1", "model": args.model,
        "satoki2_commit": args.satoki_commit, "attempts_required": args.attempts,
        "codex_version": command_status([str(args.codex_bin), "--version"], kind="version"),
        "login_status": command_status(
            [str(args.codex_bin), "login", "status"], kind="login"),
        "direct": [], "satoki2": [], "ready": False,
    }
    try:
        for _ in range(args.attempts):
            planner = CodexPlanner(timeout=120, model=args.model)
            planner.choose([{"owner": "A", "reader": "B"}], [])
            report["direct"].append(planner.invocations[-1])
        satoki = StdioSatokiPlanner(
            [str(args.satoki_binary)], satoki2_commit=args.satoki_commit,
            cwd=args.satoki_checkout, timeout=120,
            allowed_environment=("ARTEX_LLM_PROVIDER", "ARTEX_LLM_MODEL", "ARTEX_CODEX_BIN"))
        for _ in range(args.attempts):
            response = satoki.decide(harmless_state())
            report["satoki2"].append({
                "status": "ok", "action": response["action"], "usage": response["usage"]})
        report["ready"] = (
            report["codex_version"]["exit_code"] == 0 and
            report["login_status"]["exit_code"] == 0 and
            len(report["direct"]) == args.attempts and
            len(report["satoki2"]) == args.attempts)
    except Exception as exc:  # fail closed and retain completed samples
        report["failure"] = {"type": type(exc).__name__, "message": str(exc)[:300]}
    report["runtime_seconds"] = round(time.monotonic() - started, 3)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["ready"] else 1)


if __name__ == "__main__":
    main()
