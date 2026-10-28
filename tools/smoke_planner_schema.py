#!/usr/bin/env python3
"""Real Codex CLI smoke test using the investigator's exact strict schema."""
from __future__ import annotations

import argparse
import json

from bbintel.agent_runner import CodexPlanner


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    planner = CodexPlanner(timeout=args.timeout)
    context = {
        "objective": "Choose one self-owned lab access-control experiment from observed resources.",
        "endpoints": [{"id": "detail", "path_template": "/api/items/{id}",
                       "methods": ["GET"], "parameters": [], "access_intent": "owner_only"}],
        "resources": {"A": [{"id": "own-a", "owner_id": 1}],
                      "B": [{"id": "own-b", "owner_id": 2}]},
        "recent_experiments": [], "attempted": [], "candidate_count": 0, "probes_remaining": 4,
    }
    try:
        decision = planner.decide(context)
        status, error = "ok", None
    except (RuntimeError, ValueError) as exc:
        decision, status, error = None, "failed", f"{type(exc).__name__}: {exc}"
    print(json.dumps({"status": status, "decision": decision,
                      "invocations": planner.invocations, "error": error}, indent=2))
    if error:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
