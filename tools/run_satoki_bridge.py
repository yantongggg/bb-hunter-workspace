#!/usr/bin/env python3
"""Explicit, default-off entrypoint for the SATOKI2 planning bridge."""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from bbintel.auth_context import AuthContextStore
from bbintel.experiment import ExperimentExecutor
from bbintel.generic_validation import IndependentComparisonValidator
from bbintel.observations import ObservationGraph
from bbintel.satoki_bridge import BridgeBudget, ResearchBridge, StdioSatokiPlanner
from bbintel.scope import load_scope
from bbintel.surface import SurfaceCatalog


def _checkout_commit(path: Path) -> str:
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=path, text=True, capture_output=True,
        timeout=10, check=False,
    )
    if completed.returncode != 0:
        raise ValueError("SATOKI2 checkout is not a readable Git checkout")
    return completed.stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the bounded SATOKI2 ↔ BB Hunter bridge")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--satoki-checkout", type=Path, required=True)
    parser.add_argument("--planner-command-json", required=True,
                        help="JSON argv array; invoked without a shell")
    parser.add_argument("--enable", action="store_true",
                        help="required explicit opt-in; the bridge is disabled by default")
    parser.add_argument("--max-steps", type=int, default=20)
    parser.add_argument("--resume", action="store_true",
                        help="resume a previously paused, pin-matched session")
    args = parser.parse_args()
    if not args.enable:
        raise SystemExit("Bridge is disabled by default; pass --enable after reviewing the config")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    if config.get("schema") != "bbintel.satoki_bridge_config.v1" or config.get("enabled") is not True:
        raise SystemExit("Config must explicitly set enabled=true and use the v1 schema")
    command = json.loads(args.planner_command_json)
    if not isinstance(command, list):
        raise SystemExit("--planner-command-json must be a JSON argv array")
    satoki_commit = str(config["pins"]["satoki2"])
    if _checkout_commit(args.satoki_checkout) != satoki_commit:
        raise SystemExit("SATOKI2 checkout does not match the pinned commit")
    platform, target = str(config["platform"]), str(config["target"])
    scope = load_scope(platform, target)
    if not scope:
        raise SystemExit("No recorded scope exists for the target")
    scope_ref = "sha256:" + str(scope.get("source_hash") or "")
    if scope_ref != config["scope_ref"]:
        raise SystemExit("Recorded scope does not match the bridge config")
    auth = AuthContextStore.from_config({"actors": config["actors"]})
    catalog = SurfaceCatalog()
    rows: dict[str, dict] = {}
    for endpoint in config["surface"]:
        row = catalog.add(
            endpoint["path_template"], methods=endpoint["methods"],
            source="satoki-bridge-config", source_type="reviewed-config",
            confidence=endpoint.get("confidence", "inferred"),
            query_params=endpoint.get("query_slots", []),
            body_fields=endpoint.get("body_slots", []),
        )
        if row:
            rows[endpoint.get("name", row["id"])] = row
    for classification in config.get("access_intents", []):
        catalog.classify_access_intent(
            classification["path_template"], intent=classification["intent"],
            source=classification["source"], evidence_kind=classification["evidence_kind"],
            lab=platform == "lab",
        )
    graph = ObservationGraph(expose_semantic_states=True)
    executor = ExperimentExecutor(
        base_url=config["base_url"], platform=platform, target=target,
        lab=platform == "lab", catalog=catalog, graph=graph, auth=auth,
        allow_writes=bool(config.get("allow_writes", False)),
    )
    planner = StdioSatokiPlanner(
        command, satoki2_commit=satoki_commit, cwd=args.satoki_checkout,
        allowed_environment=tuple(config.get("planner_environment", [])),
        blocked_environment=auth.credential_environment_names(),
        blocked_values=auth.credential_values(),
    )
    budget = BridgeBudget(**config["budgets"])
    state_path = args.config.parent / str(config.get("state_path", "satoki-bridge-session.json"))
    bridge = ResearchBridge(
        planner=planner, executor=executor,
        validator=IndependentComparisonValidator(
            executor, graph, allow_inferred_policy=bool(config.get("allow_inferred_policy", False))),
        mission_id=config["mission_id"], platform=platform, target=target,
        scope_ref=scope_ref, satoki2_commit=satoki_commit,
        bb_hunter_commit=config["pins"]["bb_hunter"], state_path=state_path,
        budget=budget,
    )
    state = bridge.run(max_steps=args.max_steps, resume=args.resume)
    print(json.dumps({
        "status": state["status"], "stop_reason": state["stop_reason"],
        "planner_calls": state["planner_calls"], "request_count": state["request_count"],
        "token_count": state["token_count"], "experiments": len(state["experiments"]),
        "state_path": str(state_path),
    }, indent=2))


if __name__ == "__main__":
    main()
