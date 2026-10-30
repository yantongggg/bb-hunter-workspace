#!/usr/bin/env python3
"""Blind multi-fixture benchmark for the generalized Web/API research module."""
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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

from bbintel import core
from bbintel.agent_runner import CodexResearchPlanner
from bbintel.deterministic_research import DeterministicResearchPlanner
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research


def fixture(kind: str, vulnerable: bool, *, frozen_identifiers: tuple[str, str] | None = None):
    if kind == "legacy":
        identifiers = frozen_identifiers or (secrets.token_hex(6), secrets.token_hex(6))
        ground_truth = {"/api/objects", "/api/objects/{id}", "/api/exports/{id}"}
    else:
        identifiers = frozen_identifiers or ("VEH-" + secrets.token_hex(4), "VEH-" + secrets.token_hex(4))
        ground_truth = {"/api/catalog", "/api/catalog/{serialCode}"}

    class Handler(BaseHTTPRequestHandler):
        requests = 0

        def log_message(self, *_args):
            pass

        def actor(self):
            if kind == "legacy":
                return {"Bearer token-a": "A", "Bearer token-b": "B"}.get(self.headers.get("Authorization"))
            return {"sid=cookie-a": "A", "sid=cookie-b": "B"}.get(self.headers.get("Cookie"))

        def do_GET(self):
            self.__class__.requests += 1
            if self.path == "/":
                return self.reply(200, '<script src="/assets/client.js"></script>', "text/html")
            if self.path == "/assets/client.js":
                script = ('fetch("/api/objects"); fetch(`/api/objects/${id}`); fetch(`/api/exports/${id}`);'
                          if kind == "legacy" else
                          'fetch("/api/catalog"); fetch(`/api/catalog/${serialCode}`);')
                return self.reply(200, script, "application/javascript")
            actor = self.actor()
            if kind == "legacy":
                return self.legacy(actor)
            return self.nested(actor)

        def legacy(self, actor):
            if not actor:
                return self.reply(403, {"error": "authentication_required"})
            owner_index = 0 if actor == "A" else 1
            if self.path == "/api/objects":
                return self.reply(200, {"data": [{"id": identifiers[owner_index],
                                                    "owner_id": owner_index + 1}]})
            route, ident = self.path.rsplit("/", 1)
            if ident not in identifiers:
                return self.reply(404, {"error": "missing"})
            owner = identifiers.index(ident)
            if route == "/api/objects" and owner != owner_index:
                return self.reply(404, {"error": "missing"})
            if route == "/api/exports" and owner != owner_index and not vulnerable:
                return self.reply(404, {"error": "missing"})
            if route in {"/api/objects", "/api/exports"}:
                return self.reply(200, {"id": ident, "owner_id": owner + 1,
                                        "amount": 70 + owner, "memo": "private-" + str(owner + 1)})
            return self.reply(404, {"error": "missing"})

        def nested(self, actor):
            if not actor:
                return self.reply(200, {"error": "authentication required"})
            index = 0 if actor == "A" else 1
            rows = [{"serialCode": identifiers[0], "profile": {"nickname": "alpha", "tier": "silver"}},
                    {"serialCode": identifiers[1], "profile": {"nickname": "beta", "tier": "bronze"}}]
            if self.path == "/api/catalog":
                return self.reply(206, [{"envelope": {"asset": rows[index]}}])
            if self.path.startswith("/api/catalog/"):
                ident = self.path.rsplit("/", 1)[-1]
                if ident not in identifiers:
                    return self.reply(404, {"error": "missing"})
                owner = identifiers.index(ident)
                if owner != index and not vulnerable:
                    return self.reply(404, {"error": "missing"})
                return self.reply(206, {"envelope": {"asset": rows[owner]}})
            return self.reply(404, {"error": "missing"})

        def reply(self, status, body, content_type="application/json"):
            raw = body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    return Handler, ground_truth


def fixture_sha256(kind: str, vulnerable: bool) -> str:
    """Hash the evaluator source plus exact fixture parameters used by this trial."""
    digest = hashlib.sha256(Path(__file__).read_bytes())
    digest.update(json.dumps({"kind": kind, "vulnerable": vulnerable},
                             sort_keys=True, separators=(",", ":")).encode())
    return digest.hexdigest()


def trial(kind: str, vulnerable: bool, mode: str, budget: int, timeout: int,
          model: str | None = None, research_profile: str = "conservative") -> dict:
    handler, ground_truth = fixture(kind, vulnerable)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="bb-generalized-") as tmp, patch.object(core, "ROOT", Path(tmp)):
            profile_slug = research_profile.replace("_", "-")
            target_name = f"{kind}-{'vulnerable' if vulnerable else 'secure'}-{mode}-{profile_slug}"
            target = Path(tmp) / "platforms/lab" / target_name
            target.mkdir(parents=True)
            env = {"BENCH_A": "token-a", "BENCH_B": "token-b"} if kind == "legacy" else {
                "BENCH_A": "cookie-a", "BENCH_B": "cookie-b"}
            auth_kind = "bearer" if kind == "legacy" else "cookie"
            actor = lambda env_name: {"auth": {"kind": auth_kind, "env": env_name,
                                                **({"cookie_name": "sid"} if auth_kind == "cookie" else {})}}
            config = {
                "base_url": f"http://127.0.0.1:{server.server_port}", "lab": True,
                "research_mode": "generalized", "entrypoints": ["/"],
                "research_profile": research_profile,
                "actors": {"A": actor("BENCH_A"), "B": actor("BENCH_B")},
            }
            if research_profile == "conservative":
                config["access_intents"] = [{
                    "path_template": "/api/exports/{id}" if kind == "legacy" else
                                     "/api/catalog/{serialCode}",
                    "intent": "owner_only", "source": f"{kind} fixture policy",
                    "evidence_kind": "fixture_oracle",
                }]
            (target / "target.json").write_text(json.dumps(config))
            record_scope("lab", target_name, {"source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            planner = CodexResearchPlanner(timeout=timeout, model=model) \
                if mode == "codex" else DeterministicResearchPlanner()
            with patch.dict(os.environ, env, clear=False):
                try:
                    state = run_web_research("lab", target_name, max_experiments=budget,
                                             planner=planner, validate=True)
                    failure = ("Interrupted: " + str(state["interruption"])
                               if state.get("interruption") else None)
                except (RuntimeError, ValueError) as exc:
                    state = None
                    failure = f"{type(exc).__name__}: {exc}"
            discovered = {row["path_template"] for row in (state or {}).get("surface_catalog", {}).get("endpoints", [])}
            metrics = (state or {}).get("metrics", {})
            validations = (state or {}).get("validations", [])
            candidates = (state or {}).get("candidates", [])
            return {
                "fixture": kind, "ground_truth_class": "vulnerable" if vulnerable else "secure",
                "mode": mode, "research_profile": research_profile, "budget": budget,
                "endpoint_discovery": {"discovered": len(discovered & ground_truth), "total": len(ground_truth),
                                       "coverage": round(len(discovered & ground_truth) / len(ground_truth), 3),
                                       "extra_candidates": len(discovered - ground_truth)},
                "hypotheses": len({row.get("hypothesis") for row in (state or {}).get("decisions", []) if row.get("hypothesis")}),
                "candidate_submissions": len(candidates),
                "hypothesis_precision": round(sum(row.get("independently_validated", False)
                                                  for row in validations) / len(candidates), 3)
                                        if candidates else None,
                "actual_http_experiments": metrics.get("actual_http_experiments", 0),
                "model_driven_experiments": metrics.get("model_driven_experiments", 0),
                "deterministic_experiments": metrics.get("deterministic_experiments", 0),
                "successful_pivots": metrics.get("successful_pivots", 0),
                "verified_root_causes": metrics.get("independently_verified_root_causes", 0),
                "independently_validated_root_causes": metrics.get(
                    "independently_validated_root_causes", 0),
                "false_confirmations": metrics.get("independently_verified_root_causes", 0)
                                       if not vulnerable else 0,
                "false_positive_candidates": metrics.get("independently_validated_root_causes", 0)
                                             if not vulnerable else 0,
                "model_invocations": metrics.get("model_invocations", 0),
                "tokens": metrics.get("tokens", {}), "http_requests": handler.requests,
                "cleanup_obligations_remaining": metrics.get("outstanding_cleanup_obligations", 0),
                "runtime_seconds": round(time.monotonic() - started, 3),
                "completion": bool(state and not failure and
                                   any(row.get("action") == "stop"
                                       for row in state.get("decisions", []))),
                "model_autonomous_completion": bool(mode == "codex" and state and not failure and
                                                     any(row.get("action") == "stop"
                                                         for row in state.get("decisions", []))),
                "fixture_id": f"{kind}-{'vulnerable' if vulnerable else 'secure'}-v2",
                "fixture_sha256": fixture_sha256(kind, vulnerable),
                "human_intervention": (state or {}).get("human_intervention", {}),
                "decision_trace": (state or {}).get("decisions", []),
                "candidate_trace": candidates,
                "pipeline_diagnostics": (state or {}).get("pipeline_diagnostics", {}),
                "hypothesis_revisions": (state or {}).get("hypothesis_revisions", []),
                "independent_validations": validations,
                "outcome_categories": {
                    "model_selected_experiments": metrics.get("model_driven_experiments", 0),
                    "scripted_deterministic_experiments": metrics.get("deterministic_experiments", 0),
                    "model_driven_pivots": metrics.get("successful_pivots", 0) if mode == "codex" else 0,
                    "verified_security_root_causes": metrics.get("independently_verified_root_causes", 0),
                    "independently_validated_candidates": sum(
                        row.get("independently_validated", False) for row in validations),
                    "inconclusive_candidates": sum(
                        row.get("verdict") == "inconclusive" for row in validations),
                    "benchmark_invalid": failure is not None,
                },
                "invocations": (state or {}).get("planner_invocations", planner.invocations),
                "failure": failure,
            }
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def report(rows: list[dict]) -> dict:
    def measured_sum(selected: list[dict], key: str):
        values = [row.get(key) for row in selected]
        return sum(values) if values and all(value is not None for value in values) else None

    modes = {}
    for mode in sorted({row["mode"] for row in rows}):
        selected = [row for row in rows if row["mode"] == mode]
        vulnerable = [row for row in selected if row.get("ground_truth_class") == "vulnerable"]
        validated = sum(row.get("independently_validated_root_causes", 0) for row in selected)
        candidates = sum(row.get("candidate_submissions", 0) for row in selected)
        validated_candidates = sum(
            validation.get("independently_validated", False)
            for row in selected for validation in row.get("independent_validations", [])
        )
        modes[mode] = {
            "valid": all(not row["failure"] for row in selected),
            "verified_root_causes": sum(row["verified_root_causes"] for row in selected),
            "independently_validated_root_causes": sum(
                row.get("independently_validated_root_causes", 0) for row in selected),
            "false_confirmations": measured_sum(selected, "false_confirmations"),
            "false_positive_candidates": measured_sum(selected, "false_positive_candidates"),
            "actual_http_experiments": sum(row["actual_http_experiments"] for row in selected),
            "model_invocations": sum(row["model_invocations"] for row in selected),
            "runtime_seconds": round(sum(row["runtime_seconds"] for row in selected), 3),
            "vulnerable_scenario_recall": (sum(
                row.get("independently_validated_root_causes", 0) > 0 for row in vulnerable
            ) / len(vulnerable)) if vulnerable else None,
            "candidate_precision": validated_candidates / candidates if candidates else None,
        }
    codex = [row for row in rows if row["mode"] == "codex"]
    repo = Path(__file__).resolve().parents[1]

    def command_output(command: list[str]) -> str | None:
        try:
            result = subprocess.run(command, cwd=repo, capture_output=True, text=True,
                                    timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    provenance = {
        "generated_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "command": [sys.executable, *sys.argv],
        "commit_sha": command_output(["git", "rev-parse", "HEAD"]),
        "tree_sha": command_output(["git", "rev-parse", "HEAD^{tree}"]),
        "worktree_dirty": bool(command_output(["git", "status", "--porcelain"])),
        "python_version": platform.python_version(),
        "codex_version": command_output(["codex", "--version"]),
        "model_names": sorted({str(invocation.get("model")) for row in rows
                               for invocation in row.get("invocations", [])
                               if invocation.get("model")}),
        "reasoning_efforts": sorted({str(invocation.get("effort")) for row in rows
                                     for invocation in row.get("invocations", [])
                                     if invocation.get("effort")}),
        "fixture_hashes": {row.get("fixture_id"): row.get("fixture_sha256") for row in rows},
    }
    return {"schema": "bbintel.generalized_benchmark.v1", "scenarios": rows,
            "summary": {"by_mode": modes,
                        "completion_rate_by_mode": {
                            mode: sum(row.get("completion", False) for row in rows if row["mode"] == mode) /
                                  len([row for row in rows if row["mode"] == mode])
                            for mode in sorted({row["mode"] for row in rows})},
                        "model_autonomous_completion_rate": (
                            sum(row["model_autonomous_completion"] for row in codex) / len(codex)
                            if codex and all(not row["failure"] for row in codex) else None),
                        "benchmark_valid": all(not row["failure"] for row in rows),
                        "failures": [row["failure"] for row in rows if row["failure"]]},
            "provenance": provenance,
            "integrity": {"fixture_ground_truth_in_model_context": False,
                          "model_claim_can_confirm_directly": False,
                          "access_intent_withheld_from_model_context": True,
                          "deterministic_and_model_share_executor_and_budget": True,
                          "canonical_confirmation_required": True,
                          "isolated_lab_unknown_intent_is_hypothesis": True}}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("deterministic", "codex", "both"), default="deterministic")
    parser.add_argument("--budget", type=int, default=8)
    parser.add_argument("--model-timeout", type=int, default=120)
    parser.add_argument("--model", help="Exact Codex model name; required for model benchmarks")
    parser.add_argument("--research-profile", choices=("conservative", "isolated_lab"),
                        default="conservative")
    parser.add_argument("--output", type=Path, help="Also write the JSON report to this path")
    args = parser.parse_args()
    modes = ("deterministic", "codex") if args.mode == "both" else (args.mode,)
    if "codex" in modes and not args.model:
        parser.error("--model is required for exact model benchmark provenance")
    rows = [trial(kind, vulnerable, mode, args.budget, args.model_timeout, args.model,
                  args.research_profile)
            for kind in ("legacy", "nested") for vulnerable in (False, True) for mode in modes]
    result = report(rows)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if not result["summary"]["benchmark_valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
