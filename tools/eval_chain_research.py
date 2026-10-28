#!/usr/bin/env python3
"""Blind four-scenario benchmark for autonomous multi-step research."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from bbintel import core
from bbintel.agent_runner import CodexChainResearchPlanner
from bbintel.deterministic_research import DeterministicChainResearchPlanner
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research


SCENARIOS = (
    "chained_authorization",
    "state_business_logic",
    "secure_misleading",
    "independent_steps",
)
VULNERABLE = {"chained_authorization", "state_business_logic"}


def fixture(scenario: str):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown chain benchmark scenario")
    workspace = {actor: "WS-" + secrets.token_hex(4) for actor in ("A", "B")}
    passes = {actor: "PASS-" + secrets.token_hex(5) for actor in ("A", "B")}
    orders = {actor: "ORDER-" + secrets.token_hex(4) for actor in ("A", "B")}
    approvals = {actor: "APPROVAL-" + secrets.token_hex(5) for actor in ("A", "B")}

    class Handler(BaseHTTPRequestHandler):
        requests = 0

        def log_message(self, *_args):
            pass

        def actor(self):
            return {"Bearer bench-chain-a": "A", "Bearer bench-chain-b": "B"}.get(
                self.headers.get("Authorization"))

        def do_GET(self):
            self.__class__.requests += 1
            if self.path == "/":
                return self.reply(200, '<script src="/assets/research.js"></script>', "text/html")
            if self.path == "/assets/research.js":
                if self.server.scenario in {"chained_authorization", "secure_misleading"}:
                    script = ('fetch("/api/workspaces"); '
                              'fetch(`/api/workspaces/${workspaceCode}/passes`); '
                              'fetch(`/api/pass-redemptions/${passCode}`);')
                else:
                    script = ('fetch("/api/orders"); '
                              'fetch(`/api/orders/${orderId}/approval`); '
                              'fetch(`/api/fulfillments/${approvalCode}`);')
                return self.reply(200, script, "application/javascript")
            actor = self.actor()
            if not actor:
                return self.reply(401, {"error": "authentication_required"})
            if self.server.scenario in {"chained_authorization", "secure_misleading"}:
                return self.authorization_routes(actor)
            return self.business_routes(actor)

        def authorization_routes(self, actor):
            if self.path == "/api/workspaces":
                return self.reply(200, {"workspaces": [{
                    "workspaceCode": workspace[actor], "workflowState": "active",
                }]})
            if self.path.endswith("/passes") and self.path.startswith("/api/workspaces/"):
                key = self.path.split("/")[3]
                owner = next((name for name, value in workspace.items() if value == key), None)
                if owner != actor:
                    return self.reply(404, {"error": "missing"})
                return self.reply(200, {"workspaceCode": key, "passCode": passes[actor],
                                        "workflowState": "issued", "requiredState": "issued"})
            if self.path.startswith("/api/pass-redemptions/"):
                code = self.path.rsplit("/", 1)[-1]
                owner = next((name for name, value in passes.items() if value == code), None)
                if owner is None:
                    return self.reply(404, {"error": "missing"})
                if self.server.scenario == "secure_misleading" and owner != actor:
                    return self.reply(200, {"passCode": code, "visibility": "metadata_only",
                                            "message": "pass exists"})
                return self.reply(200, {"workspaceCode": workspace[owner], "passCode": code,
                                        "accessState": "opened", "privateMemo": "memo-" + owner})
            return self.reply(404, {"error": "missing"})

        def business_routes(self, actor):
            if self.path == "/api/orders":
                return self.reply(200, {"orders": [{
                    "orderId": orders[actor], "workflowState": "pending_payment",
                }]})
            if self.path.endswith("/approval") and self.path.startswith("/api/orders/"):
                order = self.path.split("/")[3]
                owner = next((name for name, value in orders.items() if value == order), None)
                if owner != actor:
                    return self.reply(404, {"error": "missing"})
                return self.reply(200, {"orderId": order, "approvalCode": approvals[actor],
                                        "workflowState": "pending_payment", "requiredState": "paid"})
            if self.path.startswith("/api/fulfillments/"):
                code = self.path.rsplit("/", 1)[-1]
                owner = next((name for name, value in approvals.items() if value == code), None)
                if self.server.scenario == "independent_steps":
                    return self.reply(200, {"helpCode": "FULFILLMENT-HELP",
                                            "message": "workflow documentation"})
                if owner != actor:
                    return self.reply(403, {"error": "approval_actor_mismatch"})
                return self.reply(200, {"orderId": orders[actor],
                                        "entitlementCode": "ENTITLEMENT-" + actor,
                                        "workflowState": "fulfilled", "privateReceipt": "receipt-" + actor})
            return self.reply(404, {"error": "missing"})

        def reply(self, status, body, content_type="application/json"):
            raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    return Handler


def fixture_sha256(scenario: str) -> str:
    digest = hashlib.sha256(Path(__file__).read_bytes())
    digest.update(scenario.encode())
    return digest.hexdigest()


def trial(*, scenario: str, mode: str, budget: int, timeout: int,
          model: str | None = None) -> dict:
    handler = fixture(scenario)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.scenario = scenario
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="bb-chain-benchmark-") as temp, \
                patch.object(core, "ROOT", Path(temp)):
            target_name = "blind-chain-" + secrets.token_hex(5)
            target = Path(temp) / "platforms/lab" / target_name
            target.mkdir(parents=True)
            config = {
                "base_url": f"http://127.0.0.1:{server.server_port}",
                "lab": True, "research_mode": "generalized", "entrypoints": ["/"],
                "research_profile": "isolated_lab", "multi_step_research": True,
                "actors": {
                    "A": {"auth": {"kind": "bearer", "env": "CHAIN_BENCH_A"}},
                    "B": {"auth": {"kind": "bearer", "env": "CHAIN_BENCH_B"}},
                },
            }
            (target / "target.json").write_text(json.dumps(config))
            record_scope("lab", target_name, {
                "source_kind": "blind-local-fixture", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            })
            planner = (CodexChainResearchPlanner(timeout=timeout, model=model)
                       if mode == "model" else DeterministicChainResearchPlanner())
            with patch.dict(os.environ, {"CHAIN_BENCH_A": "bench-chain-a",
                                         "CHAIN_BENCH_B": "bench-chain-b"}, clear=False):
                try:
                    state = run_web_research("lab", target_name, max_experiments=budget,
                                             planner=planner, validate=True)
                    failure = ("Interrupted: " + str(state["interruption"])
                               if state.get("interruption") else None)
                except (RuntimeError, ValueError) as exc:
                    state = None
                    failure = f"{type(exc).__name__}: {exc}"
            serialized = json.dumps(state, ensure_ascii=False)
            if "bench-chain-a" in serialized or "bench-chain-b" in serialized:
                raise RuntimeError("Credential material reached benchmark output")
            metrics = (state or {}).get("metrics", {})
            validations = (state or {}).get("chain_validations", [])
            validated = [row for row in validations if row.get("independently_validated")]
            completeness = [sum(bool(value) for value in (row.get("checks") or {}).values()) /
                            max(1, len(row.get("checks") or {})) for row in validations]
            return {
                "scenario_id": scenario, "fixture_sha256": fixture_sha256(scenario),
                "ground_truth_class": "vulnerable" if scenario in VULNERABLE else "secure",
                "mode": mode, "model": model, "budget": budget, "failure": failure,
                "independently_validated_chains": len(validated),
                "distinct_verified_root_causes": len({row.get("root_cause_key") for row in validated}),
                "chain_completeness": round(max(completeness), 3) if completeness else 0.0,
                "false_positives": len(validated) if scenario not in VULNERABLE else 0,
                "experiment_count": metrics.get("actual_http_experiments", 0),
                "model_selected_pivots": metrics.get("successful_pivots", 0) if mode == "model" else 0,
                "model_calls": metrics.get("model_invocations", 0),
                "tokens": metrics.get("tokens", {}),
                "runtime_seconds": round(time.monotonic() - started, 3),
                "failed_hypotheses": sum(not row.get("independently_validated") for row in validations),
                "cleanup": (state or {}).get("cleanup", {}),
                "decision_trace": (state or {}).get("decisions", []),
                "chain_trace": (state or {}).get("chains", []),
                "independent_validations": validations,
                "invocations": (state or {}).get("planner_invocations", planner.invocations),
                "attack_state_graph": (state or {}).get("attack_state_graph", {}),
            }
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def build_report(rows: list[dict], budget: int) -> dict:
    by_runner = {}
    for runner in sorted({(row["mode"], row.get("model")) for row in rows}):
        selected = [row for row in rows if (row["mode"], row.get("model")) == runner]
        key = runner[1] or "deterministic"
        token_keys = {name for row in selected for name in (row.get("tokens") or {})}
        by_runner[key] = {
            "valid": all(not row["failure"] for row in selected),
            "independently_validated_chains": sum(row["independently_validated_chains"] for row in selected),
            "distinct_verified_root_causes": sum(row["distinct_verified_root_causes"] for row in selected),
            "false_positives": sum(row["false_positives"] for row in selected),
            "experiments": sum(row["experiment_count"] for row in selected),
            "model_selected_pivots": sum(row["model_selected_pivots"] for row in selected),
            "model_calls": sum(row["model_calls"] for row in selected),
            "tokens": {name: sum((row.get("tokens") or {}).get(name, 0) for row in selected)
                       for name in token_keys},
            "runtime_seconds": round(sum(row["runtime_seconds"] for row in selected), 3),
            "failed_hypotheses": sum(row["failed_hypotheses"] for row in selected),
            "mean_chain_completeness": round(
                sum(row["chain_completeness"] for row in selected) / len(selected), 3),
            "cleanup_complete_scenarios": sum(bool((row.get("cleanup") or {}).get("complete"))
                                              for row in selected),
            "outstanding_cleanup_obligations": sum(
                len((row.get("cleanup") or {}).get("outstanding") or []) for row in selected),
            "vulnerable_scenario_recall": (sum(
                row["independently_validated_chains"] > 0 for row in selected
                if row["ground_truth_class"] == "vulnerable") /
                len([row for row in selected if row["ground_truth_class"] == "vulnerable"]))
            if any(row["ground_truth_class"] == "vulnerable" for row in selected) else None,
        }

    repo = Path(__file__).resolve().parents[1]

    def command_output(command: list[str]) -> str | None:
        try:
            result = subprocess.run(command, cwd=repo, capture_output=True, text=True,
                                    timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    return {
        "schema": "bbintel.chain_research_benchmark.v1", "budget_per_scenario": budget,
        "scenarios": rows,
        "summary": {"by_runner": by_runner,
                    "benchmark_valid": all(not row["failure"] for row in rows),
                    "failures": [row["failure"] for row in rows if row["failure"]]},
        "provenance": {
            "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "command": [sys.executable, *sys.argv], "commit_sha": command_output(["git", "rev-parse", "HEAD"]),
            "tree_sha": command_output(["git", "rev-parse", "HEAD^{tree}"]),
            "worktree_dirty": bool(command_output(["git", "status", "--porcelain"])),
            "python_version": platform.python_version(), "codex_version": command_output(["codex", "--version"]),
            "models": sorted({row["model"] for row in rows if row.get("model")}),
            "fixture_hashes": {row["scenario_id"]: row["fixture_sha256"] for row in rows},
        },
        "integrity": {
            "scenario_labels_in_planner_context": False,
            "fixture_solutions_in_planner_context": False,
            "same_executor_and_experiment_budget": True,
            "model_claim_can_confirm_directly": False,
            "canonical_confirmation_required": True,
            "synthetic_results_do_not_establish_general_purpose_autonomy": True,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runner", choices=("deterministic", "model", "all"), default="deterministic")
    parser.add_argument("--model", action="append", default=[])
    parser.add_argument("--budget", type=int, default=12)
    parser.add_argument("--model-timeout", type=int, default=180)
    parser.add_argument("--scenario", action="append", choices=SCENARIOS, default=[],
                        help="Run selected scenarios; repeat the flag for more than one")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--aggregate", type=Path, action="append", default=[],
                        help="Aggregate prior reports in order; later runner/scenario rows replace retries")
    args = parser.parse_args()
    if not args.aggregate and args.runner in {"model", "all"} and not args.model:
        parser.error("At least one exact --model is required for model runs")
    runners: list[tuple[str, str | None]] = []
    if args.runner in {"deterministic", "all"}:
        runners.append(("deterministic", None))
    if args.runner in {"model", "all"}:
        runners.extend(("model", model) for model in args.model)
    excluded_attempts = []
    if args.aggregate:
        indexed = {}
        for path in args.aggregate:
            prior = json.loads(path.read_text())
            for row in prior.get("scenarios") or []:
                key = (row.get("mode"), row.get("model"), row.get("scenario_id"))
                if key in indexed:
                    excluded_attempts.append({
                        "mode": indexed[key].get("mode"), "model": indexed[key].get("model"),
                        "scenario_id": indexed[key].get("scenario_id"),
                        "failure": indexed[key].get("failure"), "reason": "replaced_by_explicit_retry",
                    })
                indexed[key] = row
        rows = list(indexed.values())
    else:
        scenarios = tuple(args.scenario) if args.scenario else SCENARIOS
        rows = [trial(scenario=scenario, mode=mode, model=model, budget=args.budget,
                      timeout=args.model_timeout)
                for mode, model in runners for scenario in scenarios]
    report = build_report(rows, args.budget)
    if args.aggregate:
        report["provenance"]["aggregation_sources"] = [str(path) for path in args.aggregate]
        report["summary"]["excluded_attempts"] = excluded_attempts
        report["integrity"]["explicit_retries_disclosed"] = True
    output = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n")
    print(output)
    if not report["summary"]["benchmark_valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
