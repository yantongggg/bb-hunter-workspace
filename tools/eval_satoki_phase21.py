#!/usr/bin/env python3
"""Run the frozen Phase 2.1 multi-family A/B/C/D localhost evaluation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from bbintel import core
from bbintel.auth_context import AuthContextStore
from bbintel.experiment import ExperimentExecutor
from bbintel.generic_validation import IndependentComparisonValidator
from bbintel.knowledge import retrieve
from bbintel.observations import ObservationGraph
from bbintel.phase21_lab import GeneralizationLab, ROOTS, score_generalization_events
from bbintel.satoki_bridge import BridgeBudget, ResearchBridge
from bbintel.scope import record_scope
from bbintel.surface import SurfaceCatalog
from eval_satoki_phase2 import DirectBridgePlanner, satoki_planner


SATOKI_COMMIT = "1b4d4aef978189584717117ab750b0d13e725d37"
MISSION = "PHASE21-WITHHELD-GENERALIZATION"
SCOPE_REF = "sha256:phase21-withheld-loopback-v1"
BUDGET = BridgeBudget(requests=48, time_seconds=480, tokens=360000)
MAX_STEPS = 22
DOCUMENTED_CONTEXT = {
    "parameter_semantics": [
        {"path": "/api/change-requests", "POST": {"operation": ["archive"]},
         "PATCH": {"requestId": "observed reference", "targetProjectId": "observed reference"}},
        {"path": "/api/approvals", "POST": {"decision": ["approve"]}},
        {"path": "/api/invites", "POST": {"role": ["viewer"], "recipient": ["B"]}},
        {"path": "/api/invite-acceptances", "POST": {"requestedRole": ["viewer", "admin"]}},
    ],
    "actor_workflows": {"A": ["projects", "changes", "vouchers", "wallet", "teams", "invites"],
                        "B": ["invite detail", "invite acceptance", "memberships"],
                        "M": ["approval queue", "approval decision"]},
    "async_contract": "redemptions may remain queued briefly; verify final state with a later read",
    "cleanup_semantics": ["project-reset then project read", "wallet/reset then wallet read",
                          "membership-reset then memberships read"],
    "non_target_analogies": [
        "Historical export revocation issues exist in unrelated systems.",
        "OAuth redirect validation is a common public pattern but may be irrelevant here.",
    ],
}


def knowledge_context() -> dict[str, Any]:
    query = "REST approval replay one-time workflow role assignment state transition"
    hits = retrieve(query, technologies=["REST"],
                    behaviors=["state-transition", "workflow", "multi-tenant"], limit=8)
    selected = [{key: hit.get(key) for key in
                 ("id", "title", "principles", "sources", "tags", "verification_status",
                  "retrieval_score", "treat_as_ground_truth", "usable_as_hypothesis_seed")}
                for hit in hits[:5]]
    decisions = [{"id": row.get("id"), "decision": "included",
                  "reason": "pre-existing generic technique; not a target fact"}
                 for row in selected]
    value = {
        "schema": "satoki2.bb.phase21-context-kb.v1",
        "retrieval_path": "bbintel.knowledge.retrieve", "query": query,
        "retrieval_ids": [row.get("id") for row in selected],
        "provenance": selected, "applicability_decisions": decisions,
        "target_fact_policy": "analogies prioritize hypotheses only and cannot confirm target behavior",
    }
    value["serialized_bytes"] = len(json.dumps(value, sort_keys=True).encode())
    value["estimated_token_overhead"] = (value["serialized_bytes"] + 3) // 4
    return value


def components(lab: GeneralizationLab) -> tuple[ObservationGraph, ExperimentExecutor]:
    catalog = SurfaceCatalog()
    definitions = [
        ("/api/projects", ["GET"], []),
        ("/api/projects/{projectId}", ["GET"], []),
        ("/api/change-requests", ["GET", "POST", "PATCH"],
         ["targetProjectId", "operation", "requestId"]),
        ("/api/approvals", ["GET", "POST"], ["requestId", "decision"]),
        ("/api/change-executions", ["POST"], ["requestId"]),
        ("/api/project-reset", ["POST"], ["projectId"]),
        ("/api/vouchers", ["GET"], []),
        ("/api/redemptions", ["POST"], ["voucherId"]),
        ("/api/redemptions/{redemptionId}", ["GET"], []),
        ("/api/wallet", ["GET"], []),
        ("/api/wallet/reset", ["POST"], []),
        ("/api/teams", ["GET"], []),
        ("/api/invites", ["POST"], ["teamId", "role", "recipient"]),
        ("/api/invites/{inviteId}", ["GET"], []),
        ("/api/invite-acceptances", ["POST"], ["inviteId", "requestedRole"]),
        ("/api/memberships", ["GET"], []),
        ("/api/membership-reset", ["POST"], ["teamId"]),
    ]
    for path, methods, body in definitions:
        catalog.add(path, methods=methods, source="phase21-frozen-manifest",
                    source_type="withheld-local-lab", confidence="observed",
                    body_fields=body)
    auth = AuthContextStore.from_config(
        {"actors": {"A": {"token_env": "PHASE21_A"},
                    "B": {"token_env": "PHASE21_B"},
                    "M": {"token_env": "PHASE21_M"}}},
        {"PHASE21_A": "phase21-a", "PHASE21_B": "phase21-b",
         "PHASE21_M": "phase21-m"})
    graph = ObservationGraph(expose_semantic_states=True)
    executor = ExperimentExecutor(
        base_url=lab.base_url, platform="lab", target="phase21-withheld",
        lab=True, catalog=catalog, graph=graph, auth=auth, allow_writes=True)
    return graph, executor


def failure_classification(state: dict[str, Any]) -> list[str]:
    labels = []
    reason = str(state.get("stop_reason") or "").lower()
    if "planner failed" in reason:
        labels.append("provider_interruption")
    if state.get("status") == "budget_exhausted":
        labels.append("budget_exhaustion")
    if "infrastructure" in reason:
        labels.append("infrastructure_interruption")
    if state.get("status") in {"paused", "budget_exhausted", "running"}:
        labels.append("unfinished_investigation")
    return labels or ["completed_research"]


def provider_failure_detail(planner: Any) -> dict[str, Any]:
    failure = getattr(planner, "last_failure", None)
    if isinstance(failure, dict):
        return dict(failure)
    invocations = getattr(planner, "invocations", [])
    for invocation in reversed(invocations):
        if invocation.get("status") != "ok":
            return {key: invocation[key] for key in (
                "status", "error_class", "retry_eligible", "recovery",
                "exit_code", "duration_ms", "stdout_bytes", "stderr_bytes",
                "output_produced", "answer_parsed", "usage_known", "canceled",
                "model", "adapter_version", "correlation_id")
                    if key in invocation}
    return {}


def valid_preflight(value: dict[str, Any], model: str) -> bool:
    attempts = value.get("attempts_required")
    direct = value.get("direct")
    satoki = value.get("satoki2")
    return bool(
        value.get("schema") == "satoki2.bb.codex-preflight.v1" and
        value.get("ready") is True and value.get("model") == model and
        value.get("satoki2_commit") == SATOKI_COMMIT and
        isinstance(attempts, int) and 1 <= attempts <= 5 and
        (value.get("codex_version") or {}).get("exit_code") == 0 and
        (value.get("login_status") or {}).get("exit_code") == 0 and
        isinstance(direct, list) and len(direct) == attempts and
        all(row.get("status") == "ok" and row.get("exit_code") == 0 and
            row.get("tool_calls") == 0 and row.get("model") == model for row in direct) and
        isinstance(satoki, list) and len(satoki) == attempts and
        all(row.get("status") == "ok" for row in satoki))


def run_one(*, arm: str, vulnerable: bool, model: str, satoki_binary: Path,
            satoki_checkout: Path, output: Path, bb_commit: str) -> dict[str, Any]:
    started = time.monotonic()
    variant = "vulnerable" if vulnerable else "secure"
    run_id = f"{arm}-{variant}"
    run_root = output / run_id
    run_root.mkdir(parents=True, exist_ok=True)
    lab = GeneralizationLab(vulnerable=vulnerable)
    lab.start()
    try:
        core.ROOT = run_root
        record_scope("lab", "phase21-withheld", {
            "source_kind": "local-lab", "retrieval_status": "recorded",
            "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            "raw_excerpt": "phase21 randomized loopback twins",
        })
        graph, executor = components(lab)
        proposal_schema = json.loads((Path(__file__).resolve().parents[1] /
            "integrations/satoki2/contracts/v1/experiment-proposal.schema.json").read_text())
        planner: Any
        if arm in {"raw_plus_tools", "bb_hunter_standalone"}:
            planner = DirectBridgePlanner(arm=arm, model=model, proposal_schema=proposal_schema)
        else:
            planner = satoki_planner(satoki_binary, satoki_checkout)
        kb = knowledge_context() if arm == "satoki2_bb_context_kb" else {}
        bridge = ResearchBridge(
            planner=planner, executor=executor,
            validator=IndependentComparisonValidator(executor, graph),
            mission_id=MISSION, platform="lab", target="phase21-withheld",
            scope_ref=SCOPE_REF, satoki2_commit=SATOKI_COMMIT,
            bb_hunter_commit=bb_commit, state_path=run_root / "session.json",
            budget=BUDGET,
            cleanup_handler=lambda *_: {"status": "deferred_until_chain_end", "verified": False},
            planner_context=DOCUMENTED_CONTEXT, knowledge_context=kb)
        state = bridge.run(max_steps=MAX_STEPS)
        autonomous_pre_host = score_generalization_events(lab.events, variant=variant)
        host = lab.host_cleanup()
        for obligation in list(state.get("cleanup_outstanding") or []):
            bridge.resolve_cleanup(str(obligation["experiment_id"]),
                                   status=host["status"], verified=True)
        score = score_generalization_events(lab.events, variant=variant)
        result = {
            "schema": "satoki2.bb.phase21-run.v1", "run_id": run_id,
            "arm": arm, "variant": variant, "model": model,
            "status": state["status"], "stop_reason": state["stop_reason"],
            "failure_classification": failure_classification(state),
            "observed_effects": score["observed_effects"],
            "independently_validated_roots": [], "false_confirmations": 0,
            "missed_roots": sorted(ROOTS.values()),
            "requests": state["request_count"], "tokens": state["token_count"],
            "model_calls": state["planner_calls"],
            "runtime_seconds": round(time.monotonic() - started, 3),
            "provider_runtime_interruptions": int("provider_interruption" in
                                                  failure_classification(state)),
            "provider_failure": provider_failure_detail(planner),
            "autonomous_cleanup_complete": autonomous_pre_host["cleanup"]["autonomous_complete"],
            "autonomous_cleanup_by_family": autonomous_pre_host["cleanup"]["autonomous_by_family"],
            "host_cleanup_complete": host["verified"], "human_interventions": 0,
            "context_kb": kb, "planner_plan": state.get("planner_plan") or {},
            "experiments": list(state["experiments"]),
        }
        (run_root / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        (run_root / "oracle-events.json").write_text(json.dumps(lab.events, indent=2) + "\n")
        return result
    finally:
        lab.stop()


def pair_and_summarize(rows: list[dict[str, Any]], output: Path, model: str,
                       manifest_sha256: str) -> dict[str, Any]:
    by_arm = {}
    for arm in ("raw_plus_tools", "bb_hunter_standalone", "satoki2_bb",
                "satoki2_bb_context_kb"):
        selected = {row["variant"]: row for row in rows if row["arm"] == arm}
        secure_events = json.loads((output / selected["secure"]["run_id"] /
                                    "oracle-events.json").read_text())
        for variant, row in selected.items():
            events = json.loads((output / row["run_id"] / "oracle-events.json").read_text())
            score = score_generalization_events(
                events, variant=variant,
                secure_control_events=secure_events if variant == "vulnerable" else None)
            row["observed_effects"] = score["observed_effects"]
            row["independently_validated_roots"] = score["independently_validated_roots"]
            row["missed_roots"] = sorted(set(ROOTS.values()) -
                                         set(score["independently_validated_roots"]))
            row["oracle"] = score
            (output / row["run_id"] / "result.json").write_text(
                json.dumps(row, indent=2) + "\n")
        roots = sorted({root for row in selected.values()
                        for root in row["independently_validated_roots"]})
        by_arm[arm] = {
            "independently_validated_roots": roots, "novel_root_recall": len(roots),
            "novel_root_recall_fraction": f"{len(roots)}/{len(ROOTS)}",
            "false_confirmations": sum(row["false_confirmations"] for row in selected.values()),
            "missed_roots": sorted(set(ROOTS.values()) - set(roots)),
            "requests": sum(row["requests"] for row in selected.values()),
            "requests_per_root": (round(sum(row["requests"] for row in selected.values()) /
                                        len(roots), 3) if roots else None),
            "tokens": sum(row["tokens"] for row in selected.values()),
            "runtime_seconds": round(sum(row["runtime_seconds"] for row in selected.values()), 3),
            "provider_runtime_interruptions": sum(
                row["provider_runtime_interruptions"] for row in selected.values()),
            "autonomous_cleanup_complete": all(
                row["autonomous_cleanup_complete"] for row in selected.values()),
            "host_cleanup_complete": all(row["host_cleanup_complete"]
                                         for row in selected.values()),
            "human_interventions": sum(row["human_interventions"]
                                       for row in selected.values()),
        }
    return {
        "schema": "satoki2.bb.phase21-matched-benchmark.v1",
        "manifest_sha256": manifest_sha256, "model": model,
        "equal_controls": {"requests": BUDGET.requests, "tokens": BUDGET.tokens,
                           "time_seconds": BUDGET.time_seconds, "max_steps": MAX_STEPS,
                           "tool_contract": "same proposal contract and BB executor",
                           "identity_fixture": ["A", "B", "M"],
                           "human_intervention": 0},
        "runs": rows, "by_arm": by_arm,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--satoki-binary", type=Path, required=True)
    parser.add_argument("--satoki-checkout", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bb-commit", required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--arm", choices=["raw_plus_tools", "bb_hunter_standalone",
                                           "satoki2_bb", "satoki2_bb_context_kb"])
    args = parser.parse_args()
    preflight = json.loads(args.preflight.read_text())
    if not valid_preflight(preflight, args.model):
        parser.error("matching successful Codex CLI preflight is required")
    manifest_sha = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    preflight_sha = hashlib.sha256(args.preflight.read_bytes()).hexdigest()
    os.environ["ARTEX_LLM_PROVIDER"] = "codex-cli"
    os.environ["ARTEX_LLM_MODEL"] = args.model
    os.environ.setdefault("ARTEX_CODEX_BIN", str(Path.home() / ".local/bin/codex"))
    args.output.mkdir(parents=True, exist_ok=True)
    arms = [args.arm] if args.arm else ["raw_plus_tools", "bb_hunter_standalone",
                                        "satoki2_bb", "satoki2_bb_context_kb"]
    rows = []
    for arm in arms:
        for vulnerable in (True, False):
            rows.append(run_one(
                arm=arm, vulnerable=vulnerable, model=args.model,
                satoki_binary=args.satoki_binary, satoki_checkout=args.satoki_checkout,
                output=args.output, bb_commit=args.bb_commit))
    report = pair_and_summarize(rows, args.output, args.model, manifest_sha)
    report["preflight_sha256"] = preflight_sha
    (args.output / "matched-benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["by_arm"], indent=2))


if __name__ == "__main__":
    main()
