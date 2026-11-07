#!/usr/bin/env python3
"""Run BB Hunter's minimal GPT/Codex RAW CTF solver."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bbintel.raw_solver import CodexRawSolver, MacOSSandboxExecutor, shell_preflight


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("challenge_dir", type=Path)
    parser.add_argument("--statement")
    parser.add_argument("--preflight-only", action="store_true",
                        help="Only check that the sandboxed shell can run `true` here; no model call.")
    parser.add_argument("--model", default="gpt-6-chat-thinking")
    parser.add_argument("--reasoning-effort", default="high",
                        choices=("low", "medium", "high", "xhigh", "max"))
    parser.add_argument("--expected-sha256")
    parser.add_argument("--max-tools", type=int, default=20)
    parser.add_argument("--timeout", type=float, default=1200)
    parser.add_argument("--command-timeout", type=float, default=60)
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--approve-cloud-transfer", action="store_true",
                        help="Acknowledge that challenge prompts and tool observations are sent to OpenAI.")
    args = parser.parse_args()
    if args.preflight_only:
        report = shell_preflight(MacOSSandboxExecutor(timeout=10),
                                 args.challenge_dir.resolve(strict=True))
        print(json.dumps(report, indent=2))
        return 0 if report["ready"] else 2
    if not args.statement:
        parser.error("--statement is required")
    if not args.approve_cloud_transfer:
        parser.error("--approve-cloud-transfer is required for GPT/Codex inference")
    solver = CodexRawSolver(
        args.challenge_dir, statement=args.statement, model=args.model,
        reasoning_effort=args.reasoning_effort, expected_sha256=args.expected_sha256,
        max_tools=args.max_tools, timeout=args.timeout,
        command_timeout=args.command_timeout, run_dir=args.run_dir,
    )
    receipt = solver.run()
    print(json.dumps(receipt, indent=2))
    return 0 if receipt["status"] == "verified" else 2


if __name__ == "__main__":
    raise SystemExit(main())
