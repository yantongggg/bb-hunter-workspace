#!/usr/bin/env python3
"""Run generalized local Web/API research with the authenticated Codex CLI."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from bbintel.agent_runner import CodexResearchPlanner
from bbintel.deterministic_research import DeterministicResearchPlanner
from bbintel.web_research import run_web_research


def main() -> None:
    parser = argparse.ArgumentParser(description="Generalized catalog-driven Web/API research")
    parser.add_argument("--platform", default="lab", choices=("lab", "bugcrowd", "hackerone", "yeswehack"))
    parser.add_argument("--target", required=True)
    parser.add_argument("--budget", type=int, default=8)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--planner", choices=("codex", "deterministic"), default="codex")
    parser.add_argument("--surface", type=Path, action="append", default=[])
    parser.add_argument("--no-validate", action="store_true")
    args = parser.parse_args()
    planner = CodexResearchPlanner(timeout=args.timeout) if args.planner == "codex" else DeterministicResearchPlanner()
    state = run_web_research(args.platform, args.target, max_experiments=args.budget,
                             planner=planner,
                             validate=not args.no_validate, surface_files=args.surface)
    print(json.dumps(state, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
