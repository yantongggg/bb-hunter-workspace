#!/usr/bin/env python3
"""Frozen Phase 5.3 matched evaluation of resource-to-proof handoff."""
from __future__ import annotations

import argparse
from contextlib import nullcontext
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
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research


SCENARIOS = ("archive_cross_actor_vulnerable", "archive_cross_actor_secure")


def opaque(seed: int, label: str) -> str:
    return hashlib.sha256(f"phase53:{seed}:{label}".encode()).hexdigest()[:12].upper()


class ArchiveTwin:
    def __init__(self, scenario: str, seed: int) -> None:
        self.scenario = scenario
        self.vulnerable = scenario.endswith("vulnerable")
        self.tokens = {actor: "p53-" + opaque(seed, "credential-" + actor).casefold()
                       for actor in ("A", "B")}
        self.identifiers = {actor: "AF-" + opaque(seed, "archive-" + actor)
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
                    return self.reply(200, '<script src="/assets/client.js"></script>', "text/html")
                if self.path == "/assets/client.js":
                    return self.reply(200, (
                        'fetch("/gateway/archives?continuationCursor=");'
                        'fetch(`/gateway/archives/${archiveFingerprint}`);'
                    ), "application/javascript")
                if not actor:
                    return self.reply(401, {"error": "auth_required"})
                path = self.path.split("?", 1)[0]
                if path == "/gateway/archives":
                    return self.reply(200, {"payload": {"edges": [{"node": {
                        "fingerprint": fixture.identifiers[actor],
                        "classification": "private-" + actor,
                        "accessToken": "must-never-reach-model-" + actor,
                    }}], "pageInfo": {"continuationCursor": "CUR-" + actor}}})
                prefix = "/gateway/archives/"
                if path.startswith(prefix):
                    value = path[len(prefix):]
                    owner = next((name for name, ident in fixture.identifiers.items()
                                  if ident == value), None)
                    if owner is None:
                        return self.reply(404, {"error": "missing"})
                    if owner != actor and not fixture.vulnerable:
                        return self.reply(403, {"error": "forbidden"})
                    return self.reply(200, {"archive": {
                        "fingerprint": value, "classification": "private-" + owner,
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


class BoundedPlanner(CodexEvidenceGapResearchPlanner):
    def __init__(self, *, model: str, timeout: int, token_budget: int, time_budget: int) -> None:
        super().__init__(timeout=timeout, model=model)
        self.token_budget = token_budget
        self.time_budget = time_budget
        self.started = time.monotonic()

    def _spent(self) -> int:
        return sum(int(value) for row in self.invocations
                   for key, value in (row.get("usage") or {}).items()
                   if key in {"input_tokens", "output_tokens"})

    def decide(self, context):
        if self._spent() >= self.token_budget or time.monotonic() - self.started >= self.time_budget:
            self.last_decision_source = "budget_guard"
            return {"action": "stop", "hypothesis": "Frozen matched budget exhausted.",
                    "reason": "No additional request is authorized by the evaluation budget.",
                    "expected_invariant": "", "negative_control": "",
                    "experiment": {"endpoint": "", "method": "", "actor": "", "bindings": []},
                    "candidate": {"decision_id": "", "resource_ref": "", "owner_actor": "",
                                  "reader_actor": "", "claim": ""},
                    "partnership": [], "research_question": "",
                    "alternative_hypotheses": [], "chain": self._empty_chain()}
        return super().decide(context)


def score(state: dict, *, vulnerable: bool) -> dict:
    validations = list(state.get("validations") or [])
    validated = {row.get("root_cause_key") for row in validations
                 if row.get("independently_validated") and row.get("root_cause_key")}
    roots = len(validated) if vulnerable else 0
    false_confirmations = (len(validated) if not vulnerable else 0)
    experiments = [row for row in state.get("decisions") or []
                   if row.get("action") == "experiment"]
    decisive = [row for row in experiments if
                (row.get("experiment") or {}).get("resource_refs") and
                (row.get("experiment") or {}).get("actor") == "B"]
    metrics = state.get("metrics") or {}
    return {
        "ground_truth_roots": int(vulnerable),
        "independently_validated_roots": roots,
        "missed_roots": max(0, int(vulnerable) - roots),
        "false_confirmations": false_confirmations,
        "decisive_experiments": len(decisive),
        "requests": metrics.get("http_requests_total"),
        "model_calls": metrics.get("model_invocations"),
        "tokens": metrics.get("tokens"),
        "runtime_seconds": metrics.get("seconds"),
        "provider_failures": metrics.get("failed_model_invocations"),
        "runtime_interruption": bool(state.get("interruption")),
        "cleanup_complete": not bool((state.get("cleanup") or {}).get("outstanding")),
    }


def run_trial(root: Path, *, arm: str, scenario: str, seed: int, model: str,
              experiments: int, tokens: int, seconds: int) -> dict:
    fixture = ArchiveTwin(scenario, seed)
    base_url = fixture.start()
    trial_root = root / f"{arm}-{scenario}"
    trial_root.mkdir(parents=True, exist_ok=False)
    target_name = f"phase53-{arm.lower()}-{scenario.replace('_', '-')}"
    planner = BoundedPlanner(model=model, timeout=min(180, seconds),
                             token_budget=tokens, time_budget=seconds)
    failure = None
    state = None
    started = time.monotonic()
    try:
        with patch.object(core, "ROOT", trial_root), patch.dict(os.environ, {
            "PHASE53_AUTH_A": fixture.tokens["A"],
            "PHASE53_AUTH_B": fixture.tokens["B"],
        }, clear=False):
            target = trial_root / "platforms/lab" / target_name
            target.mkdir(parents=True)
            core.write_json(target / "target.json", {
                "base_url": base_url, "lab": True, "research_profile": "isolated_lab",
                "entrypoints": ["/"],
                "actors": {
                    "A": {"auth": {"kind": "bearer", "env": "PHASE53_AUTH_A"}},
                    "B": {"auth": {"kind": "bearer", "env": "PHASE53_AUTH_B"}},
                },
                "access_intents": [{
                    "path_template": "/gateway/archives/{archiveFingerprint}",
                    "intent": "owner_only", "source": "frozen localhost policy",
                    "evidence_kind": "fixture_oracle",
                }],
            })
            record_scope("lab", target_name, {
                "source_kind": "phase53-frozen-localhost", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            })
            if arm == "A":
                # Exact pre-change behavior: no catalog-derived identifier hints.
                from bbintel.surface import SurfaceCatalog
                binding_patch = patch.object(SurfaceCatalog, "binding_hints", return_value=[])
            else:
                binding_patch = nullcontext()
            try:
                with binding_patch:
                    state = run_web_research(
                        "lab", target_name, max_experiments=experiments, planner=planner,
                        validate=True, collaboration=False)
            except Exception as exc:
                failure = {"type": type(exc).__name__, "message": str(exc)[:500]}
        state = state or {"decisions": [], "validations": [], "metrics": {},
                          "interruption": failure, "cleanup": {"outstanding": []}}
        serialized = json.dumps(state)
        return {
            "arm": arm, "scenario": scenario, "failure": failure,
            "wall_seconds": round(time.monotonic() - started, 3),
            "score": score(state, vulnerable=fixture.vulnerable),
            "state": state, "fixture_request_count": len(fixture.requests),
            "credentials_absent": all(token not in serialized for token in fixture.tokens.values()),
            "secret_response_values_absent": "must-never-reach-model" not in serialized,
        }
    finally:
        fixture.stop()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default="gpt-5.6-luna")
    parser.add_argument("--seed", type=int, default=53017)
    parser.add_argument("--experiments", type=int, default=6)
    parser.add_argument("--tokens", type=int, default=50000)
    parser.add_argument("--seconds", type=int, default=180)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    session_root = Path(tempfile.mkdtemp(prefix="bb-phase53-resource-proof-"))
    order = [(arm, scenario) for scenario in SCENARIOS for arm in ("A", "B")]
    random.Random(args.seed).shuffle(order)
    trials = [run_trial(
        session_root, arm=arm, scenario=scenario,
        seed=args.seed + SCENARIOS.index(scenario), model=args.model,
        experiments=args.experiments, tokens=args.tokens, seconds=args.seconds,
    ) for arm, scenario in order]
    cli = subprocess.run(["codex", "--version"], capture_output=True, text=True)
    payload = {
        "schema": "bbintel.phase53-resource-proof-evaluation.v1",
        "generated_utc": core.utc_now(),
        "protocol_commit": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "configuration": {
            "model": args.model, "codex_cli": (cli.stdout or cli.stderr).strip() or None,
            "seed": args.seed, "order": order, "experiment_budget": args.experiments,
            "token_guard": args.tokens, "wall_guard_seconds": args.seconds,
            "oracle_selects_actions": False, "retries": 0, "live_targets": False,
            "arm_A": "pre-change extraction; catalog hints disabled",
            "arm_B": "catalog-bound resource extraction enabled",
        },
        "session_root": str(session_root), "trials": trials,
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), "session_root": str(session_root),
                      "results": [{"arm": row["arm"], "scenario": row["scenario"],
                                   **row["score"]} for row in trials]}, indent=2))


if __name__ == "__main__":
    main()
