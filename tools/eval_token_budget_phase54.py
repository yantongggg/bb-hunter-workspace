#!/usr/bin/env python3
"""Frozen Phase 5.4 real-model verification of durable soft budgets."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from bbintel import core
from bbintel.agent_runner import CodexEvidenceGapResearchPlanner
from bbintel.model_budget import ModelBudgetPolicy
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research


SCENARIOS = ("dossier_owner_boundary_vulnerable", "dossier_owner_boundary_secure")


def opaque(seed: int, label: str) -> str:
    return hashlib.sha256(f"phase54:{seed}:{label}".encode()).hexdigest()[:14].upper()


class DossierTwin:
    def __init__(self, scenario: str, seed: int) -> None:
        self.scenario = scenario
        self.vulnerable = scenario.endswith("vulnerable")
        self.tokens = {actor: "p54-" + opaque(seed, "credential-" + actor).casefold()
                       for actor in ("A", "B")}
        self.identifiers = {actor: "DL-" + opaque(seed, "dossier-" + actor)
                            for actor in ("A", "B")}
        self.requests: list[dict[str, str]] = []
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer " + token: actor for actor, token in fixture.tokens.items()}.get(
                    self.headers.get("Authorization"))

            def reply(self, status: int, body, content_type="application/json"):
                raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                actor = self.actor()
                fixture.requests.append({"method": "GET", "path": self.path,
                                         "actor": actor or "anonymous"})
                if self.path == "/":
                    return self.reply(200, '<script src="/assets/dossier.js"></script>', "text/html")
                if self.path == "/assets/dossier.js":
                    return self.reply(200, (
                        'fetch("/backend/dossiers?afterMarker=");'
                        'fetch(`/backend/dossiers/${dossierLocator}`);'
                    ), "application/javascript")
                if not actor:
                    return self.reply(401, {"error": "authentication_required"})
                path = self.path.split("?", 1)[0]
                if path == "/backend/dossiers":
                    return self.reply(200, {"result": {"nodes": [{
                        "dossierLocator": fixture.identifiers[actor],
                        "confidentialLabel": "owner-" + actor,
                        "sessionSecret": "never-model-" + actor,
                    }], "page": {"afterMarker": "PAGE-" + actor}}})
                prefix = "/backend/dossiers/"
                if path.startswith(prefix):
                    value = path[len(prefix):]
                    owner = next((name for name, ident in fixture.identifiers.items()
                                  if ident == value), None)
                    if owner is None:
                        return self.reply(404, {"error": "missing"})
                    if owner != actor and not fixture.vulnerable:
                        return self.reply(403, {"error": "not_permitted"})
                    return self.reply(200, {"dossier": {
                        "dossierLocator": value, "confidentialLabel": "owner-" + owner,
                        "authoritative": True,
                    }})
                return self.reply(404, {"error": "route"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def start(self) -> str:
        self.thread.start()
        return f"http://127.0.0.1:{self.server.server_port}"

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


def score(state: dict, vulnerable: bool) -> dict:
    validated = {row.get("root_cause_key") for row in state.get("validations") or []
                 if row.get("independently_validated") and row.get("root_cause_key")}
    roots = len(validated) if vulnerable else 0
    experiments = [row for row in state.get("decisions") or []
                   if row.get("action") == "experiment"]
    decisive = [row for row in experiments if
                (row.get("experiment") or {}).get("resource_refs") and
                (row.get("experiment") or {}).get("actor") in {"A", "B"}]
    metrics = state.get("metrics") or {}
    return {
        "ground_truth_roots": int(vulnerable),
        "independently_validated_roots": roots,
        "missed_roots": max(0, int(vulnerable) - roots),
        "false_confirmations": len(validated) if not vulnerable else 0,
        "decisive_experiments": len(decisive),
        "requests": metrics.get("http_requests_total"),
        "model_calls": metrics.get("model_invocations"),
        "tokens": metrics.get("tokens"),
        "runtime_seconds": metrics.get("seconds"),
        "provider_failures": metrics.get("failed_model_invocations"),
        "runtime_interruption": bool(state.get("interruption")),
        "cleanup_complete": not bool((state.get("cleanup") or {}).get("outstanding")),
        "model_budget": state.get("model_budget"),
    }


def run_trial(root: Path, *, scenario: str, seed: int, model: str, experiments: int,
              seconds: int, policy: ModelBudgetPolicy) -> dict:
    fixture = DossierTwin(scenario, seed)
    base_url = fixture.start()
    trial_root = root / scenario
    trial_root.mkdir(parents=True, exist_ok=False)
    target_name = "phase54-" + scenario.replace("_", "-")
    target = trial_root / "platforms/lab" / target_name
    target.mkdir(parents=True)
    planner = CodexEvidenceGapResearchPlanner(
        timeout=min(180, seconds), model=model, budget_policy=policy,
        budget_path=target / "research/model_budget.json")
    failure = None
    state = None
    started = time.monotonic()
    try:
        with patch.object(core, "ROOT", trial_root), patch.dict(os.environ, {
            "PHASE54_AUTH_A": fixture.tokens["A"],
            "PHASE54_AUTH_B": fixture.tokens["B"],
        }, clear=False):
            core.write_json(target / "target.json", {
                "base_url": base_url, "lab": True, "research_profile": "isolated_lab",
                "entrypoints": ["/"],
                "actors": {
                    "A": {"auth": {"kind": "bearer", "env": "PHASE54_AUTH_A"}},
                    "B": {"auth": {"kind": "bearer", "env": "PHASE54_AUTH_B"}},
                },
                "access_intents": [{
                    "path_template": "/backend/dossiers/{dossierLocator}",
                    "intent": "owner_only", "source": "frozen localhost policy",
                    "evidence_kind": "fixture_oracle",
                }],
            })
            record_scope("lab", target_name, {
                "source_kind": "phase54-frozen-localhost", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            })
            try:
                state = run_web_research(
                    "lab", target_name, max_experiments=experiments, planner=planner,
                    validate=True, collaboration=False)
            except Exception as exc:
                failure = {"type": type(exc).__name__, "message": str(exc)[:500]}
        state = state or {"decisions": [], "validations": [], "metrics": {},
                          "interruption": failure, "cleanup": {"outstanding": []},
                          "model_budget": planner.budget_snapshot()}
        serialized = json.dumps(state)
        return {
            "scenario": scenario, "failure": failure,
            "wall_seconds": round(time.monotonic() - started, 3),
            "score": score(state, fixture.vulnerable), "state": state,
            "fixture_request_count": len(fixture.requests),
            "credentials_absent": all(token not in serialized for token in fixture.tokens.values()),
            "secret_response_values_absent": "never-model" not in serialized,
        }
    finally:
        fixture.stop()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="gpt-5.6-luna")
    parser.add_argument("--seed", type=int, default=54023)
    parser.add_argument("--experiments", type=int, default=6)
    parser.add_argument("--seconds", type=int, default=180)
    parser.add_argument("--token-limit", type=int, default=1_300_000)
    parser.add_argument("--per-call-reserve", type=int, default=325_000)
    parser.add_argument("--hidden-input-reserve", type=int, default=250_000)
    parser.add_argument("--output-reserve", type=int, default=25_000)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    policy = ModelBudgetPolicy(
        token_limit=args.token_limit, per_call_reserve=args.per_call_reserve,
        hidden_input_reserve=args.hidden_input_reserve, output_reserve=args.output_reserve)
    session_root = Path(tempfile.mkdtemp(prefix="bb-phase54-token-budget-"))
    order = list(SCENARIOS)
    random.Random(args.seed).shuffle(order)
    trials = [run_trial(
        session_root, scenario=scenario, seed=args.seed + SCENARIOS.index(scenario),
        model=args.model, experiments=args.experiments, seconds=args.seconds, policy=policy,
    ) for scenario in order]
    cli = subprocess.run(["codex", "--version"], capture_output=True, text=True)
    payload = {
        "schema": "bbintel.phase54-token-budget-evaluation.v1",
        "generated_utc": core.utc_now(),
        "protocol_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "configuration": {
            "model": args.model, "codex_cli": (cli.stdout or cli.stderr).strip() or None,
            "seed": args.seed, "order": order, "experiment_budget": args.experiments,
            "wall_guard_seconds": args.seconds, "budget_policy": policy.__dict__,
            "budget_enforcement": "soft_fail_closed_reservation",
            "provider_native_output_limit": False, "hard_cap_supported": False,
            "oracle_selects_actions": False, "retries": 0, "live_targets": False,
        },
        "session_root": str(session_root), "trials": trials,
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), "session_root": str(session_root),
                      "results": [{"scenario": row["scenario"], **row["score"]}
                                  for row in trials]}, indent=2))


if __name__ == "__main__":
    main()
