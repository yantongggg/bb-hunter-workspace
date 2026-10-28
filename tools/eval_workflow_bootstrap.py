#!/usr/bin/env python3
"""Evaluate autonomous workflow bootstrap against a private loopback application."""
from __future__ import annotations

import argparse
import json
import os
import platform
import secrets
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import libbb
from bbintel import core
from bbintel.agent_runner import CodexResearchPlanner
from bbintel.deterministic_research import DeterministicResearchPlanner
from bbintel.scope import record_scope
from bbintel.surface import discover_live
from bbintel.web_research import run_web_research


def _auth_routes(base_url: str, target: str) -> tuple[str, str, int]:
    catalog, observations = discover_live(
        base_url, platform="lab", target=target, lab=True, entry_paths=["/"],
    )
    endpoints = catalog.endpoints()

    def route(suffix: str) -> str:
        matches = [row for row in endpoints
                   if row["path_template"].endswith(suffix) and "POST" in row["methods"] and
                   any(source["type"] == "javascript" for source in row["sources"])]
        if len(matches) != 1:
            raise RuntimeError("First-party authentication route discovery was ambiguous: " + suffix)
        return matches[0]["path_template"]

    return route("/api/auth/signup"), route("/api/auth/login"), len(observations)


def _private_identities(base_url: str, target: str, signup: str, login: str) -> tuple[dict[str, str], int]:
    credentials = []
    requests = 0
    for actor in ("A", "B"):
        marker = secrets.token_hex(8)
        email = f"phase31-{marker}@example.test"
        password = "P3!" + secrets.token_urlsafe(18)
        body = {"name": "Phase 31 " + actor, "email": email,
                "number": "+1555" + str(secrets.randbelow(9_000_000) + 1_000_000),
                "password": password}
        response = libbb.http_exchange(
            base_url, "POST", signup, {}, body, 15,
            platform="lab", target=target, lab=True,
        )
        requests += 1
        if response["status"] >= 400:
            raise RuntimeError(f"Private identity signup failed for {actor}: HTTP {response['status']}")
        credentials.append((actor, email, password))

    tokens: dict[str, str] = {}
    for actor, email, password in credentials:
        response = libbb.http_exchange(
            base_url, "POST", login, {}, {"email": email, "password": password}, 15,
            platform="lab", target=target, lab=True,
        )
        requests += 1
        try:
            body = json.loads(response["text"])
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"Private identity login returned non-JSON for {actor}") from exc
        token = body.get("token") if isinstance(body, dict) else None
        if response["status"] >= 400 or not isinstance(token, str) or not token:
            raise RuntimeError(f"Private identity login failed for {actor}: HTTP {response['status']}")
        tokens[actor] = token
    if tokens["A"] == tokens["B"]:
        raise RuntimeError("Private identities did not receive distinct sessions")
    return tokens, requests


def trial(*, mode: str, base_url: str, budget: int, cleanup_budget: int,
          model_timeout: int, model: str | None = None) -> dict:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="bb-workflow-bootstrap-") as tmp, patch.object(core, "ROOT", Path(tmp)):
        target_name = "crapi-workflow-" + mode
        target = Path(tmp) / "platforms/lab" / target_name
        target.mkdir(parents=True)
        config = {
            "base_url": base_url, "lab": True, "research_mode": "generalized",
            "entrypoints": ["/"], "autonomous_workflow_bootstrap": True,
            "allow_self_owned_writes": True, "allow_bounded_literals": True,
            "workflow_cleanup_budget": cleanup_budget,
            "actors": {"A": {"token_env": "PHASE31_AUTH_A"},
                       "B": {"token_env": "PHASE31_AUTH_B"}},
        }
        (target / "target.json").write_text(json.dumps(config))
        record_scope("lab", target_name, {"source_kind": "private-local-lab",
            "retrieval_status": "recorded", "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
        signup, login, auth_surface_requests = _auth_routes(base_url, target_name)
        tokens, identity_requests = _private_identities(base_url, target_name, signup, login)
        planner = CodexResearchPlanner(timeout=model_timeout, model=model) \
            if mode == "codex" else DeterministicResearchPlanner()
        with patch.dict(os.environ, {"PHASE31_AUTH_A": tokens["A"],
                                     "PHASE31_AUTH_B": tokens["B"]}, clear=False):
            try:
                state = run_web_research(
                    "lab", target_name, max_experiments=budget, planner=planner, validate=True,
                )
                failure = ("Interrupted: " + str(state["interruption"])
                           if state.get("interruption") else None)
            except (RuntimeError, ValueError) as exc:
                state = None
                failure = f"{type(exc).__name__}: {exc}"
        serialized = json.dumps(state, ensure_ascii=False)
        if any(secret in serialized for secret in (*tokens.values(),)):
            raise RuntimeError("Credential material reached the benchmark result")
        metrics = (state or {}).get("metrics", {})
        return {
            "mode": mode, "budget": budget, "cleanup_budget": cleanup_budget,
            "target": "private_loopback_crapi", "failure": failure,
            "identity_setup": {
                "source": "first_party_signup_and_login_routes",
                "private_identities_created": 2, "manual_human_steps": 0,
                "http_requests": identity_requests,
                "surface_requests": auth_surface_requests,
                "credentials_in_model_context": False,
                "account_deletion_workflow_observed": False,
            },
            "metrics": metrics,
            "total_http_requests_including_private_identity_setup": (
                metrics.get("http_requests_total", 0) + identity_requests + auth_surface_requests
            ),
            "runtime_seconds": round(time.monotonic() - started, 3),
            "completion": bool(state and not failure and
                               any(row.get("action") == "stop"
                                   for row in state.get("decisions", []))),
            "state": state,
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("deterministic", "codex", "both"), default="deterministic")
    parser.add_argument("--budget", type=int, default=16)
    parser.add_argument("--cleanup-budget", type=int, default=4)
    parser.add_argument("--model-timeout", type=int, default=120)
    parser.add_argument("--model", help="Exact Codex model name; required for model benchmarks")
    parser.add_argument("--base-url", default="http://127.0.0.1:8888")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    libbb.require_base(args.base_url, lab=True)
    modes = ("deterministic", "codex") if args.mode == "both" else (args.mode,)
    if "codex" in modes and not args.model:
        parser.error("--model is required for exact model benchmark provenance")
    rows = [trial(mode=mode, base_url=args.base_url.rstrip("/"), budget=args.budget,
                  cleanup_budget=args.cleanup_budget, model_timeout=args.model_timeout,
                  model=args.model)
            for mode in modes]
    repo = Path(__file__).resolve().parents[1]

    def command_output(command):
        try:
            result = subprocess.run(command, cwd=repo, capture_output=True, text=True,
                                    timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    report = {
        "schema": "bbintel.workflow_bootstrap_benchmark.v1",
        "target": "private_loopback_crapi", "budget": args.budget,
        "cleanup_budget": args.cleanup_budget, "rows": rows,
        "provenance": {
            "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "command": [sys.executable, *sys.argv],
            "commit_sha": command_output(["git", "rev-parse", "HEAD"]),
            "tree_sha": command_output(["git", "rev-parse", "HEAD^{tree}"]),
            "worktree_dirty": bool(command_output(["git", "status", "--porcelain"])),
            "python_version": platform.python_version(),
            "codex_version": command_output(["codex", "--version"]),
            "model": args.model,
        },
        "integrity": {
            "first_party_surface_only": True,
            "operator_route_manifest": False,
            "challenge_solutions_in_model_context": False,
            "hidden_vulnerability_locations_in_model_context": False,
            "model_claim_can_confirm_directly": False,
            "equivalent_target_and_budgets": True,
        },
    }
    output = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n")
    print(output)
    if any(row["failure"] for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
