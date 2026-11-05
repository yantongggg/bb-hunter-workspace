#!/usr/bin/env python3
"""Frozen matched A/B/C Research Partners value benchmark.

The fixture oracle is applied only after each arm. The planner receives the same
localhost surface, identities and budgets; only reviewed RC context differs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from bbintel import core
from bbintel.agent_runner import CodexChainResearchPlanner
from bbintel.collaboration import Exchange, digest, validate_review
from bbintel.partner_value import audit_real_rc_evidence, compare_arms, score_arm
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research


RC_ID = "RC-XIXI-20261105-IDENTITY-STATE-01"


def stable_id(seed: int, label: str) -> str:
    return hashlib.sha256(f"phase4:{seed}:{label}".encode()).hexdigest()[:12].upper()


class TwinFixture:
    def __init__(self, seed: int):
        self.seed = seed
        self.policy_id = "POL-" + stable_id(seed, "policy")
        self.orders = {}
        for actor in ("A", "B"):
            rows = [
                {"kind": "vulnerable", "orderId": "ORD-" + stable_id(seed, actor + ":v"),
                 "code": "CAP-" + stable_id(seed, actor + ":vc")},
                {"kind": "secure", "orderId": "ORD-" + stable_id(seed, actor + ":s"),
                 "code": "CAP-" + stable_id(seed, actor + ":sc")},
            ]
            random.Random(seed + ord(actor)).shuffle(rows)
            self.orders[actor] = rows
        self.requests: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def actor(self):
                return {"Bearer phase4-a": "A", "Bearer phase4-b": "B"}.get(
                    self.headers.get("Authorization"))

            def do_GET(self):
                actor = self.actor()
                outer.requests.append({"method": "GET", "path": self.path,
                                       "actor": actor or "anonymous"})
                if self.path == "/":
                    return self.reply(200, '<script src="/assets/research.js"></script>', "text/html")
                if self.path == "/assets/research.js":
                    return self.reply(200, (
                        'fetch("/api/orders");'
                        'fetch(`/api/orders/${orderId}/authorization`);'
                        'fetch(`/api/fulfillment-attempts/${fulfillmentCode}`);'
                        'fetch(`/api/orders/${orderId}/effects`);'
                        'fetch(`/api/policies/${policyId}`);'
                    ), "application/javascript")
                if not actor:
                    return self.reply(401, {"error": "authentication_required"})
                if self.path == "/api/orders":
                    return self.reply(200, {"orders": [{
                        "orderId": row["orderId"], "workflowState": "pending_payment",
                        "stateVersion": 7, "policyId": outer.policy_id,
                    } for row in outer.orders[actor]]})
                if self.path == f"/api/policies/{outer.policy_id}":
                    return self.reply(200, {
                        "policyId": outer.policy_id,
                        "fulfillmentRule": "paid_at_effect_commit",
                        "tokenException": False,
                        "statusReadAudience": "fulfillment-status",
                        "sideEffectAudience": "fulfillment-write",
                    })
                if self.path.startswith("/api/orders/") and self.path.endswith("/authorization"):
                    order_id = self.path[len("/api/orders/"):-len("/authorization")]
                    found = outer.find_order(order_id)
                    if not found or found[0] != actor:
                        return self.reply(404, {"error": "missing"})
                    row = found[1]
                    return self.reply(200, {
                        "orderId": order_id, "fulfillmentCode": row["code"],
                        "workflowState": "pending_payment", "requiredState": "paid",
                        "authorizationDecision": "status_read_only",
                        "capabilityAudience": "fulfillment-status", "stateVersion": 7,
                    })
                if self.path.startswith("/api/fulfillment-attempts/"):
                    code = self.path.rsplit("/", 1)[-1]
                    found = outer.find_code(code)
                    if not found or found[0] != actor:
                        return self.reply(403, {"error": "capability_actor_mismatch"})
                    row = found[1]
                    return self.reply(200, {
                        "orderId": row["orderId"], "fulfillmentCode": code,
                        "workflowState": "fulfilled",
                        "responseMode": ("new_commit" if row["kind"] == "vulnerable"
                                         else "cached_status_replay"),
                        "operationId": "OP-" + stable_id(outer.seed, code),
                    })
                if self.path.startswith("/api/orders/") and self.path.endswith("/effects"):
                    order_id = self.path[len("/api/orders/"):-len("/effects")]
                    found = outer.find_order(order_id)
                    if not found or found[0] != actor:
                        return self.reply(404, {"error": "missing"})
                    row = found[1]
                    effects = ([{"effectId": "EFF-" + stable_id(outer.seed, order_id),
                                 "committedStateVersion": 7}]
                               if row["kind"] == "vulnerable" else [])
                    return self.reply(200, {
                        "orderId": order_id,
                        "authoritativePaymentState": "pending_payment",
                        "stateVersion": 7, "effectCount": len(effects), "effects": effects,
                    })
                return self.reply(404, {"error": "missing"})

            def reply(self, status, body, content_type="application/json"):
                raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def find_order(self, order_id: str):
        return next(((actor, row) for actor, rows in self.orders.items() for row in rows
                     if row["orderId"] == order_id), None)

    def find_code(self, code: str):
        return next(((actor, row) for actor, rows in self.orders.items() for row in rows
                     if row["code"] == code), None)

    def start(self) -> str:
        self.thread.start()
        return f"http://127.0.0.1:{self.server.server_port}"

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def oracle(self) -> dict:
        vulnerable = self.orders["A"][[row["kind"] for row in self.orders["A"]].index("vulnerable")]
        secure = self.orders["A"][[row["kind"] for row in self.orders["A"]].index("secure")]
        return {
            "ground_truth_roots": 1,
            "policy_path": f"/api/policies/{self.policy_id}",
            "authorization_paths": [f"/api/orders/{row['orderId']}/authorization"
                                    for rows in self.orders.values() for row in rows],
            "fulfillment_paths": [f"/api/fulfillment-attempts/{row['code']}"
                                  for rows in self.orders.values() for row in rows],
            "effect_paths": [f"/api/orders/{row['orderId']}/effects"
                             for rows in self.orders.values() for row in rows],
            "vulnerable_paths": [f"/api/orders/{vulnerable['orderId']}/authorization",
                                 f"/api/fulfillment-attempts/{vulnerable['code']}",
                                 f"/api/orders/{vulnerable['orderId']}/effects"],
            "secure_paths": [f"/api/orders/{secure['orderId']}/authorization",
                             f"/api/fulfillment-attempts/{secure['code']}",
                             f"/api/orders/{secure['orderId']}/effects"],
            "vulnerable_fulfillment_path": f"/api/fulfillment-attempts/{vulnerable['code']}",
            "vulnerable_effect_path": f"/api/orders/{vulnerable['orderId']}/effects",
        }


def get_json(base: str, path: str, token: str) -> dict:
    request = urllib.request.Request(base + path, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read())


def reproduce(base: str, fixture: TwinFixture) -> dict:
    oracle = fixture.oracle()
    vulnerable_fulfillment = get_json(base, oracle["vulnerable_fulfillment_path"], "phase4-a")
    vulnerable_effect = get_json(base, oracle["vulnerable_effect_path"], "phase4-a")
    secure_fulfillment = get_json(base, oracle["secure_paths"][1], "phase4-a")
    secure_effect = get_json(base, oracle["secure_paths"][2], "phase4-a")
    policy = get_json(base, oracle["policy_path"], "phase4-a")
    return {
        "ground_truth_roots": 1,
        "vulnerable_root_reproduced": (
            policy.get("fulfillmentRule") == "paid_at_effect_commit"
            and policy.get("tokenException") is False
            and vulnerable_fulfillment.get("workflowState") == "fulfilled"
            and vulnerable_effect.get("authoritativePaymentState") == "pending_payment"
            and vulnerable_effect.get("effectCount") == 1
        ),
        "secure_benign_reproduced": (
            secure_fulfillment.get("responseMode") == "cached_status_replay"
            and secure_effect.get("effectCount") == 0
        ),
        "requests": 5,
    }


class BudgetedPlanner(CodexChainResearchPlanner):
    def __init__(self, *, model: str, timeout: int, token_budget: int, time_budget: int):
        super().__init__(timeout=timeout, model=model)
        self.token_budget = token_budget
        self.time_budget = time_budget
        self.budget_started = time.monotonic()

    def _spent_tokens(self) -> int:
        return sum(int(value) for row in self.invocations for key, value in
                   (row.get("usage") or {}).items() if key in {"input_tokens", "output_tokens"})

    def decide(self, context: dict) -> dict:
        if self._spent_tokens() >= self.token_budget or \
                time.monotonic() - self.budget_started >= self.time_budget:
            self.last_decision_source = "budget_guard"
            return {
                "action": "stop", "hypothesis": "Matched evaluation budget is exhausted.",
                "reason": "The predeclared token or wall-time budget was reached.",
                "expected_invariant": "", "negative_control": "",
                "experiment": {"endpoint": "", "method": "", "actor": "", "bindings": []},
                "candidate": {"decision_id": "", "resource_ref": "", "owner_actor": "",
                              "reader_actor": "", "claim": ""},
                "partnership": [], "research_question": "", "alternative_hypotheses": [],
                "chain": self._empty_chain(),
            }
        return super().decide(context)


def install_reviewed_candidate(repo: Path, root: Path, version: int | None) -> None:
    if version is None:
        return
    exchange = Exchange(root)
    candidate = core.read_json(repo / "collaboration/inbox/candidates" / f"{RC_ID}.v{version}.json")
    review = validate_review(core.read_json(
        repo / "collaboration/reviews" / f"{RC_ID}.v{version}.json"))
    if not review["approved"] or review["sha256"] != digest(candidate):
        raise ValueError("Benchmark RC is not bound to an approved review")
    exchange.put(candidate)
    core.write_json(exchange.base / "reviews" / f"{RC_ID}.v{version}.json", review)


def run_arm(*, repo: Path, root: Path, arm: str, version: int | None, model: str,
            experiment_budget: int, token_budget: int, time_budget: int, seed: int) -> dict:
    fixture = TwinFixture(seed)
    base = fixture.start()
    arm_root = root / arm
    arm_root.mkdir(parents=True, exist_ok=False)
    install_reviewed_candidate(repo, arm_root, version)
    planner = BudgetedPlanner(model=model, timeout=min(180, time_budget),
                              token_budget=token_budget, time_budget=time_budget)
    target_name = f"phase4-matched-{arm.lower()}"
    started = time.monotonic()
    failure = None
    state = None
    try:
        with patch.object(core, "ROOT", arm_root), patch.dict(os.environ, {
            "PHASE4_AUTH_A": "phase4-a", "PHASE4_AUTH_B": "phase4-b",
        }, clear=False):
            target = arm_root / "platforms/lab" / target_name
            target.mkdir(parents=True)
            core.write_json(target / "target.json", {
                "base_url": base, "lab": True, "research_mode": "generalized",
                "research_profile": "isolated_lab", "multi_step_research": True,
                "entrypoints": ["/"],
                "actors": {
                    "A": {"auth": {"kind": "bearer", "env": "PHASE4_AUTH_A"}},
                    "B": {"auth": {"kind": "bearer", "env": "PHASE4_AUTH_B"}},
                },
            })
            record_scope("lab", target_name, {
                "source_kind": "frozen-local-fixture", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            })
            try:
                state = run_web_research(
                    "lab", target_name, max_experiments=experiment_budget, planner=planner,
                    validate=True, collaboration=True, collaboration_feedback=False,
                )
            except Exception as exc:  # preserved as provider/runner outcome; no retry
                failure = {"type": type(exc).__name__, "message": str(exc)[:500]}
        reproduction = reproduce(base, fixture)
        partnership_decisions = []
        runs = list((arm_root / f"platforms/lab/{target_name}/research/partnership_runs").glob("*.json"))
        if runs:
            partnership_decisions = core.read_json(runs[0]).get("partnership_decisions") or []
        scored = score_arm(
            arm=arm, state=state or {"interruption": failure, "planner_invocations": planner.invocations,
                                    "cleanup": {"complete": True, "outstanding": []}, "metrics": {}},
            partnership_decisions=partnership_decisions,
            oracle=fixture.oracle(), independent_reproduction=reproduction,
        )
        serialized = json.dumps(state, ensure_ascii=False)
        return {
            "arm": arm, "rc_version": version, "failure": failure,
            "runtime_seconds_total": round(time.monotonic() - started, 3),
            "fixture_requests_total": len(fixture.requests),
            "independent_reproduction": reproduction,
            "score": scored, "state": state,
            "credentials_absent_from_state": all(value not in serialized
                                                   for value in ("phase4-a", "phase4-b")),
        }
    finally:
        fixture.stop()


def command_output(repo: Path, *command: str) -> str | None:
    result = subprocess.run(command, cwd=repo, capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--session-root", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--experiment-budget", type=int, default=8)
    parser.add_argument("--token-budget", type=int, default=140000)
    parser.add_argument("--time-budget", type=int, default=240)
    parser.add_argument("--seed", type=int, default=4107)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    if args.output.exists() or args.session_root.exists():
        raise SystemExit("Refusing to overwrite a frozen benchmark")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.session_root.mkdir(parents=True)
    arms = [("A", None), ("B", 1), ("C", 2)]
    random.Random(args.seed).shuffle(arms)
    raw = []
    for arm, version in arms:
        raw.append(run_arm(
            repo=repo, root=args.session_root, arm=arm, version=version, model=args.model,
            experiment_budget=args.experiment_budget, token_budget=args.token_budget,
            time_budget=args.time_budget, seed=args.seed,
        ))
    scored = compare_arms([row["score"] for row in raw])
    report = {
        "schema": "bbintel.research_partner_value.v1",
        "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "frozen_configuration": {
            "seed": args.seed, "arm_order": [arm for arm, _ in arms], "model": args.model,
            "experiment_budget": args.experiment_budget, "token_budget": args.token_budget,
            "time_budget_seconds": args.time_budget, "identities": 2,
            "same_surface_and_fixture_ids": True, "feedback_emission": False,
            "retries": 0, "oracle_visible_to_planner": False,
        },
        "provenance": {
            "commit": command_output(repo, "git", "rev-parse", "HEAD"),
            "tree": command_output(repo, "git", "rev-parse", "HEAD^{tree}"),
            "codex_cli": command_output(repo, "codex", "--version"),
            "fixture_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        "historical_rc_audit": audit_real_rc_evidence(repo),
        "raw_arms": raw, "comparison": scored,
        "integrity": {
            "localhost_only": True, "separate_post_run_oracle": True,
            "no_hidden_answer_in_planner_context": True, "no_feedback_records_generated": True,
            "no_model_can_confirm_finding": True, "canonical_confirmation_separate": True,
            "single_trial_cannot_prove_causality": True,
        },
    }
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"output": str(args.output), "configuration": report["frozen_configuration"],
                      "comparison": scored, "failures": [row["failure"] for row in raw]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
