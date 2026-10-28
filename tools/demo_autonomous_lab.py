#!/usr/bin/env python3
"""Reproducible observed-request demo; no vulnerability-specific cases supplied."""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from bbintel import core, lab
from bbintel.agent_runner import CodexPlanner
from bbintel.investigator import run_lab
from bbintel.scope import record_scope


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--planner", choices=("deterministic", "codex"), default="deterministic")
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix="bb-observed-lab-"))
    server = lab.LabServer("127.0.0.1", 0)
    server.start()
    try:
        with patch.object(core, "ROOT", root), patch.dict(os.environ, {
            "BB_LAB_ACTOR_A": "token-a", "BB_LAB_ACTOR_B": "token-b"}):
            target = root / "platforms/lab/observed-shop"
            target.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({
                "base_url": server.base_url, "lab": True,
                "discovery_path": "/api/orders", "detail_path_template": "/api/orders/{id}",
                "research_endpoints": [{"id": "detail", "path_template": "/api/orders/{id}",
                                        "methods": ["GET"], "access_intent": "owner_only"}],
                "actors": {"A": {"token_env": "BB_LAB_ACTOR_A"},
                           "B": {"token_env": "BB_LAB_ACTOR_B"}}}))
            record_scope("lab", "observed-shop", {"source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            planner = CodexPlanner() if args.planner == "codex" else None
            first = run_lab("lab", "observed-shop", max_probes=3, planner=planner)
            second = run_lab("lab", "observed-shop", max_probes=8, planner=planner, validate=args.validate)
            third = run_lab("lab", "observed-shop", max_probes=8, planner=planner)
            print(json.dumps({"artifact": str(target / "research/investigator.json"),
                "first_phase": first["phase"], "first_probes": first["probes_this_invocation"],
                "second_phase": second["phase"], "second_probes": second["probes_this_invocation"],
                "resume_probes": third["probes_this_invocation"], "candidates": len(third["candidates"]),
                "dead_ends": len(third["dead_ends"]),
                "confirmed_findings": sum(bool(r["confirmed"]) for r in third.get("validation_results", {}).values()),
                "planner_invocations": third.get("planner_invocations", [])}, indent=2))
    finally:
        server.stop()


if __name__ == "__main__":
    main()
