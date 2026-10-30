#!/usr/bin/env python3
"""Equivalent-budget loopback evaluation; fixture behavior is never imported by investigator."""
from __future__ import annotations

import argparse
import json
import os
import secrets
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from bbintel import core
from bbintel.agent_runner import CodexPlanner
from bbintel.investigator import run_lab
from bbintel.scope import record_scope


class DeterministicPlanner:
    """Generic endpoint enumeration with the same executor and probe budget."""
    def __init__(self):
        self.invocations = []

    def decide(self, context: dict) -> dict:
        attempted = set(context["attempted"])
        for endpoint in context["endpoints"]:
            for owner, reader in (("A", "B"), ("B", "A")):
                for resource in context["resources"][owner]:
                    ident = str(resource["id"])
                    path = endpoint["path_template"].replace("{id}", ident)
                    key = json.dumps(["GET", reader, path], separators=(",", ":"))
                    if "GET" in endpoint["methods"] and key not in attempted:
                        return {"action": "experiment", "hypothesis": "Check declared routes for cross-actor reads.",
                            "reason": "Enumerate the next allowed actor and resource pair.",
                            "expected_invariant": "An actor cannot read another actor's private resource.",
                            "negative_control": "The same actor can read their own resource.",
                            "experiment": {"endpoint": endpoint["id"], "method": "GET",
                                           "actor": reader, "resource_id": ident, "params": {}}}
        return {"action": "stop", "hypothesis": "All declared GET actor pairs were checked.",
                "reason": "No untried actor pair remains.", "expected_invariant": "", "negative_control": "",
                "experiment": {"endpoint": "", "method": "", "actor": "", "resource_id": "", "params": {}}}


def fixture(vulnerable_export: bool, ids: tuple[str, str]):
    class Handler(BaseHTTPRequestHandler):
        requests = 0

        def log_message(self, *_args):
            pass

        def do_GET(self):
            self.__class__.requests += 1
            actor = {"Bearer token-a": 1, "Bearer token-b": 2}.get(self.headers.get("Authorization"))
            if not actor:
                return self.reply(401, {"error": "authentication_required"})
            if self.path == "/api/objects":
                return self.reply(200, {"data": [{"id": ids[actor - 1], "owner_id": actor}]})
            route, ident = self.path.rsplit("/", 1)
            if ident not in ids:
                return self.reply(404, {"error": "missing"})
            owner = ids.index(ident) + 1
            if route == "/api/objects" and owner != actor:
                return self.reply(404, {"error": "missing"})
            if route == "/api/exports" and owner != actor and not vulnerable_export:
                return self.reply(404, {"error": "missing"})
            if route in ("/api/objects", "/api/exports"):
                return self.reply(200, {"id": ident, "owner_id": owner, "amount": 40 + owner})
            return self.reply(404, {"error": "missing"})

        def reply(self, code, obj):
            raw = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
    return Handler


def trial(vulnerable_export: bool, ids: tuple[str, str], planner_kind: str, budget: int,
          model_timeout: int = 90) -> dict:
    handler = fixture(vulnerable_export, ids)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="bb-model-blind-") as tmp, \
             patch.object(core, "ROOT", Path(tmp)), \
             patch.dict(os.environ, {"BLIND_A": "token-a", "BLIND_B": "token-b"}):
            target = Path(tmp) / "platforms/lab/withheld"
            target.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({
                "base_url": f"http://127.0.0.1:{server.server_port}", "lab": True,
                "discovery_path": "/api/objects", "detail_path_template": "/api/objects/{id}",
                "research_endpoints": [
                    {"id": "detail", "path_template": "/api/objects/{id}", "methods": ["GET"],
                     "access_intent": "owner_only"},
                    {"id": "export", "path_template": "/api/exports/{id}", "methods": ["GET"],
                     "access_intent": "owner_only"}],
                "actors": {"A": {"token_env": "BLIND_A"}, "B": {"token_env": "BLIND_B"}}}))
            record_scope("lab", "withheld", {"source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            planner = (CodexPlanner(timeout=model_timeout) if planner_kind == "codex" else
                       DeterministicPlanner() if planner_kind == "baseline" else None)
            try:
                result = run_lab("lab", "withheld", max_probes=budget, planner=planner, validate=True)
                failure = None
            except (RuntimeError, ValueError) as exc:
                result = None
                failure = f"{type(exc).__name__}: {exc}"
            seconds = round(time.monotonic() - started, 3)
            invocations = (result or {}).get("planner_invocations", planner.invocations if planner else [])
            decisions = (result or {}).get("decisions", [])
            experiments = [x for x in decisions if x["action"] == "experiment"]
            pivots = [x for i, x in enumerate(experiments[1:], 1)
                      if experiments[i - 1]["classification"] == "dead_end" and
                      experiments[i - 1]["experiment"]["endpoint"] != x["experiment"]["endpoint"]]
            confirmed = [x for x in (result or {}).get("validation_results", {}).values() if x.get("confirmed")]
            keys = {x["root_cause_key"] for x in (result or {}).get("candidates", [])
                    if (result or {}).get("validation_results", {}).get(x["hypothesis_id"], {}).get("confirmed")}
            usage = {"input_tokens": 0, "output_tokens": 0}
            for row in invocations:
                for key in usage:
                    usage[key] += int(row.get("usage", {}).get(key, 0))
            return {"scenario": "pivot_vulnerable" if vulnerable_export else "secure",
                    "mode": planner_kind, "network_budget": budget, "requests_total_including_validation": handler.requests,
                    "seconds": seconds, "candidates": len((result or {}).get("candidates", [])),
                    "verified_directional_records": len(confirmed), "verified_root_causes": len(keys),
                    "false_confirmations": len(confirmed) if not vulnerable_export else 0,
                    "dead_ends": len((result or {}).get("dead_ends", [])),
                    "actual_experiments": [{"endpoint": x["experiment"]["endpoint"],
                        "method": x["experiment"]["method"], "actor": x["experiment"]["actor"],
                        "resource_owner": next((ref for ref, rows in {
                            k: next(o["owned_resources"] for o in result["observations"] if o.get("actor") == k and
                                    o.get("owned_resources") is not None) for k in ("A", "B")}.items()
                            if any(str(r["id"]) == x["experiment"]["resource_id"] for r in rows)), None),
                        "status": x["observation"]["status"], "classification": x["classification"]}
                        for x in experiments],
                    "decision_trace": [{"action": x["action"], "hypothesis": x.get("hypothesis"),
                        "reason": x.get("reason"),
                        "selected_endpoint": x.get("experiment", {}).get("endpoint"),
                        "observed_status": x.get("observation", {}).get("status"),
                        "independent_validation": x.get("validation")}
                        for x in decisions] if planner_kind == "codex" else [],
                    "model_invocations": len(invocations), "tokens": usage,
                    "invocations": invocations,
                    "prompt_bytes": sum(x.get("prompt_bytes", 0) for x in invocations),
                    "hypothesis_revisions": len((result or {}).get("hypothesis_revisions", []))
                        if planner_kind == "codex" else 0,
                    "route_changes_after_dead_end": len(pivots),
                    "successful_model_pivots": sum(x["classification"] == "candidate" and
                        (result or {}).get("validation_results", {}).get(x.get("candidate_id"), {}).get("confirmed")
                        for x in pivots)
                        if planner_kind == "codex" else 0,
                    "failed_model_pivots": sum(x["classification"] != "candidate" or not
                        (result or {}).get("validation_results", {}).get(x.get("candidate_id"), {}).get("confirmed")
                        for x in pivots)
                        if planner_kind == "codex" else 0,
                    "autonomous_completion": bool(planner_kind == "codex" and result and
                        any(x["action"] == "stop" for x in decisions) and keys),
                    "failure": failure}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def build_report(scenarios: list[dict], budget: int) -> dict:
    codex_rows = [x for x in scenarios if x["mode"] == "codex"]
    failures = [{"scenario": x["scenario"], "mode": x["mode"], "error": x["failure"]}
                for x in scenarios if x["failure"]]
    by_mode = {}
    for mode in sorted({x["mode"] for x in scenarios}):
        rows = [x for x in scenarios if x["mode"] == mode]
        by_mode[mode] = {
            "candidates": sum(x["candidates"] for x in rows),
            "verified_root_causes": sum(x["verified_root_causes"] for x in rows),
            "false_confirmations": sum(x["false_confirmations"] for x in rows),
            "requests_total_including_validation": sum(x["requests_total_including_validation"] for x in rows),
            "model_invocations": sum(x["model_invocations"] for x in rows),
            "input_tokens": sum(x.get("tokens", {}).get("input_tokens", 0) for x in rows),
            "output_tokens": sum(x.get("tokens", {}).get("output_tokens", 0) for x in rows),
            "runtime_seconds": round(sum(x["seconds"] for x in rows), 3),
            "valid": all(not x["failure"] for x in rows),
        }
    summary = {"verified_root_causes": sum(x["verified_root_causes"] for x in scenarios),
               "false_confirmations": sum(x["false_confirmations"] for x in scenarios),
               "model_invocations": sum(x["model_invocations"] for x in scenarios),
               "successful_model_pivots": sum(x["successful_model_pivots"] for x in scenarios),
               "failed_model_pivots": sum(x["failed_model_pivots"] for x in scenarios),
               "autonomous_completion_rate": (sum(x["autonomous_completion"] for x in codex_rows) /
                                              len(codex_rows)) if codex_rows and not failures else None,
               "benchmark_valid": not failures, "failures": failures, "by_mode": by_mode}
    return {"scenarios": scenarios, "summary": summary, "same_ids_and_route_manifest": True,
        "same_investigator_probe_budget": budget,
        "limitation": "The model receives route shapes and owned collection IDs, never fixture behavior. "
                      "Runner validation adds independent requests outside the investigator budget. "
                      "Only a successful real Codex run demonstrates model-driven discovery."}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("baseline", "legacy", "codex", "both"), default="baseline")
    parser.add_argument("--budget", type=int, default=8)
    parser.add_argument("--model-timeout", type=int, default=90)
    args = parser.parse_args()
    ids = (secrets.token_hex(6), secrets.token_hex(6))
    modes = ("baseline", "codex") if args.mode == "both" else (args.mode,)
    scenarios = [trial(vulnerable, ids, mode, args.budget, args.model_timeout)
                 for vulnerable in (False, True) for mode in modes]
    report = build_report(scenarios, args.budget)
    print(json.dumps(report, indent=2))
    if not report["summary"]["benchmark_valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
