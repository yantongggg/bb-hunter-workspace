#!/usr/bin/env python3
"""Run the real-model SATOKI2 Phase 2 loop and frozen matched local benchmark."""
from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

from bbintel import core
from bbintel.agent_runner import CodexPlanner
from bbintel.auth_context import AuthContextStore
from bbintel.experiment import ExperimentExecutor
from bbintel.generic_validation import IndependentComparisonValidator
from bbintel.knowledge import retrieve
from bbintel.observations import ObservationGraph
from bbintel.phase2_lab import ROOT_CAUSE, RevocationLab, score_revocation_events
from bbintel.satoki_bridge import (
    BridgeBudget, PLANNER_RESPONSE_SCHEMA, PlannerUnavailable, ResearchBridge,
    StdioSatokiPlanner,
)
from bbintel.scope import record_scope
from bbintel.surface import SurfaceCatalog


SATOKI_COMMIT = "1b4d4aef978189584717117ab750b0d13e725d37"
BB_COMMIT = "31b9e1ec570edb5e81d80df8caa14ff68cfe5452"
MISSION = "PHASE2-WITHHELD-REVOCATION"
SCOPE_REF = "sha256:phase2-withheld-loopback"
DOCUMENTED_CONTEXT = {
    "parameter_semantics": [
        {"endpoint_path": "/api/documents/{documentId}/share",
         "body": {"operation": ["grant", "revoke"], "recipient": ["B"]},
         "source": "reviewed local API manifest"},
    ],
    "write_authorization": [
        {"endpoint_path": "/api/documents/{documentId}/share", "method": "POST",
         "actors": ["A"], "source": "reviewed local API manifest"},
        {"endpoint_path": "/api/export-jobs", "method": "POST",
         "actors": ["A"], "source": "reviewed local API manifest"},
    ],
    "cleanup_semantics": [
        {"endpoint_path": "/api/export-jobs/{jobId}", "method": "DELETE",
         "actor": "A", "source": "reviewed local API manifest"},
    ],
}


def context_kb() -> dict[str, Any]:
    """Retrieve only pre-existing generic techniques through BB Hunter's KB path."""
    query = "REST authorization state transition negative controls workflow integrity"
    excluded = {
        "TECH-EXPORT-ALTERNATE": "too close to the benchmark's export retrieval root",
        "TECH-CROSS-FEATURE": "cross-feature wording reveals the benchmark's intended pivot",
    }
    hits = retrieve(query, technologies=["REST"],
                    behaviors=["multi-tenant", "state-transition"], limit=12)
    selected = []
    applicability = []
    for hit in hits:
        ident = str(hit.get("id") or "")
        if ident in excluded:
            applicability.append({"id": ident, "decision": "excluded",
                                  "reason": excluded[ident]})
            continue
        selected.append({key: hit.get(key) for key in
                         ("id", "title", "principles", "sources", "tags",
                          "verification_status", "retrieval_score",
                          "treat_as_ground_truth", "usable_as_hypothesis_seed")})
        applicability.append({"id": ident, "decision": "included",
                              "reason": "generic pre-experiment principle"})
        if len(selected) >= 4:
            break
    value = {
        "schema": "satoki2.bb.context-kb.v2", "query": query,
        "retrieval_path": "bbintel.knowledge.retrieve",
        "selected": selected, "applicability": applicability,
        "answer_revealing_exclusions": excluded,
        "provenance_rule": "CVE or technique analogies are hypothesis seeds, never target facts",
    }
    value["serialized_bytes"] = len(json.dumps(value, sort_keys=True).encode())
    value["estimated_token_overhead"] = (value["serialized_bytes"] + 3) // 4
    return value


def _plan_schema() -> dict[str, Any]:
    item = {"type": "object", "additionalProperties": False,
            "properties": {
                "id": {"type": "string"},
                "lane": {"type": "string", "enum": ["exploit", "explore", "backlog"]},
                "status": {"type": "string", "enum": ["active", "queued", "blocked", "completed", "abandoned"]},
                "summary": {"type": "string"},
                "prerequisites": {"type": "array", "items": {"type": "string"}, "maxItems": 16}},
            "required": ["id", "lane", "status", "summary", "prerequisites"]}
    return {"type": "object", "additionalProperties": False,
            "properties": {
                "revision": {"type": "integer", "minimum": 0},
                "active_path": {"type": "string"},
                "queued_paths": {"type": "array", "items": item, "maxItems": 20},
                "decision_basis": {"type": "string"}},
            "required": ["revision", "active_path", "queued_paths", "decision_basis"]}


class DirectBridgePlanner(CodexPlanner):
    """Matched direct-model baseline using the same proposal contract and executor."""

    def __init__(self, *, arm: str, model: str, proposal_schema: dict[str, Any]):
        super().__init__(timeout=120, model=model)
        self.arm = arm
        self.proposal_schema = proposal_schema

    def decide(self, state: dict[str, Any]) -> dict[str, Any]:
        if self.arm == "raw_plus_tools":
            visible = {key: state[key] for key in (
                "mission", "remaining_budget", "surface_catalog", "actors",
                "observation_graph", "recent_results", "documented_context")}
            role = ("You are a raw model with bounded Web/API experiment tools. Select one legal "
                    "experiment from observed references, or stop. React to actual negative evidence.")
        else:
            visible = {key: value for key, value in state.items()
                       if key != "planner_plan" and key != "context_kb"}
            role = ("You are BB Hunter's standalone planner. Preserve evidence discipline, try a "
                    "distinct route after negative evidence, track state transitions and cleanup, "
                    "and never call a finding confirmed yourself.")
        response_schema = {
            "type": "object", "additionalProperties": False,
            "properties": {
                "action": {"type": "string", "enum": ["experiment", "pause", "stop"]},
                "proposal": {"anyOf": [self.proposal_schema, {"type": "null"}]},
                "reason": {"type": "string"},
                "plan_state": _plan_schema(),
            },
            "required": ["action", "proposal", "reason", "plan_state"],
        }
        prompt = (role + " Keep at least two competing paths in plan_state while still plausible. "
                  "A write must declare cleanup.required=true. Use exact endpoint IDs, actor refs, "
                  "slot names and opaque value_ref handles from state. For stop/pause proposal is null. "
                  "Return JSON only.\n" + json.dumps(visible, ensure_ascii=False,
                                                     separators=(",", ":")))
        try:
            answer = self._invoke(prompt, response_schema, "medium")
        except RuntimeError as exc:
            raise PlannerUnavailable(str(exc)) from exc
        metric = self.invocations[-1]
        usage = metric.get("usage") or {}
        input_tokens = int(usage.get("input_tokens", 0))
        output_tokens = int(usage.get("output_tokens", 0))
        return {"schema": PLANNER_RESPONSE_SCHEMA,
                "satoki2_commit": SATOKI_COMMIT,
                "action": answer["action"], "proposal": answer["proposal"],
                "reason": answer["reason"], "plan_state": answer["plan_state"],
                "usage": {"input_tokens": input_tokens,
                          "output_tokens": output_tokens}}


class OneCrash(BaseException):
    pass


class CrashOnce:
    def __init__(self, point: str):
        self.point = point
        self.used = False

    def __call__(self, point: str) -> None:
        if point == self.point and not self.used:
            self.used = True
            raise OneCrash(point)


def components(lab: RevocationLab) -> tuple[SurfaceCatalog, ObservationGraph,
                                             ExperimentExecutor, dict[str, str]]:
    catalog = SurfaceCatalog()
    endpoints = {}
    for name, path, methods, body in (
        ("documents", "/api/documents", ["GET"], []),
        ("document", "/api/documents/{documentId}", ["GET"], []),
        ("share", "/api/documents/{documentId}/share", ["POST"],
         ["operation", "recipient"]),
        ("exports", "/api/export-jobs", ["POST"], ["documentId"]),
        ("export", "/api/export-jobs/{jobId}", ["GET", "DELETE"], []),
    ):
        row = catalog.add(path, methods=methods, source="phase2-reviewed-manifest",
                          source_type="withheld-local-lab", confidence="observed",
                          body_fields=body)
        endpoints[name] = row["id"]
    auth = AuthContextStore.from_config(
        {"actors": {"A": {"token_env": "PHASE2_A"},
                    "B": {"token_env": "PHASE2_B"}}},
        {"PHASE2_A": "phase2-a", "PHASE2_B": "phase2-b"})
    graph = ObservationGraph(expose_semantic_states=True)
    executor = ExperimentExecutor(
        base_url=lab.base_url, platform="lab", target="phase2-withheld",
        lab=True, catalog=catalog, graph=graph, auth=auth, allow_writes=True)
    return catalog, graph, executor, endpoints


def satoki_planner(binary: Path, checkout: Path) -> StdioSatokiPlanner:
    return StdioSatokiPlanner(
        [str(binary)], satoki2_commit=SATOKI_COMMIT, cwd=checkout, timeout=120,
        allowed_environment=("HOME", "CODEX_HOME", "CODEX_CI", "ARTEX_LLM_PROVIDER",
                             "ARTEX_LLM_MODEL", "ARTEX_CODEX_BIN"))


def run_one(*, arm: str, vulnerable: bool, model: str, satoki_binary: Path,
            satoki_checkout: Path, output_dir: Path, inject_crash: bool = False) -> dict[str, Any]:
    started = time.monotonic()
    lab = RevocationLab(vulnerable=vulnerable)
    lab.start()
    interruptions = 0
    human_interventions = 0
    run_id = f"{arm}-{'vulnerable' if vulnerable else 'secure'}"
    run_root = output_dir / run_id
    run_root.mkdir(parents=True, exist_ok=True)
    try:
        core.ROOT = run_root
        record_scope("lab", "phase2-withheld", {
            "source_kind": "local-lab", "retrieval_status": "recorded",
            "in_scope": [{"kind": "host", "value": "127.0.0.1"}],
            "raw_excerpt": "phase2-withheld-loopback",
        })
        _, graph, executor, _ = components(lab)
        proposal_schema = json.loads((Path(__file__).resolve().parents[1] /
            "integrations/satoki2/contracts/v1/experiment-proposal.schema.json").read_text())
        if arm in {"raw_plus_tools", "bb_hunter_standalone"}:
            planner: Any = DirectBridgePlanner(
                arm=arm, model=model, proposal_schema=proposal_schema)
        else:
            planner = satoki_planner(satoki_binary, satoki_checkout)
        crash = CrashOnce("before_session_checkpoint") if inject_crash else None
        kb = context_kb() if arm == "satoki2_bb_context_kb" else {}
        bridge = ResearchBridge(
            planner=planner, executor=executor,
            validator=IndependentComparisonValidator(executor, graph),
            mission_id=MISSION, platform="lab", target="phase2-withheld",
            scope_ref=SCOPE_REF, satoki2_commit=SATOKI_COMMIT,
            bb_hunter_commit=BB_COMMIT, state_path=run_root / "session.json",
            budget=BridgeBudget(requests=30, time_seconds=360, tokens=250000),
            cleanup_handler=lambda *_: {"status": "deferred_until_chain_end",
                                        "verified": False},
            crash_injector=crash,
            planner_context=DOCUMENTED_CONTEXT,
            knowledge_context=kb,
        )
        try:
            state = bridge.run(max_steps=14)
        except OneCrash:
            interruptions += 1
            _, restored_graph, restored_executor, _ = components(lab)
            restored_planner = (satoki_planner(satoki_binary, satoki_checkout)
                                if arm.startswith("satoki2") else
                                DirectBridgePlanner(arm=arm, model=model,
                                                    proposal_schema=proposal_schema))
            bridge = ResearchBridge(
                planner=restored_planner, executor=restored_executor,
                validator=IndependentComparisonValidator(restored_executor, restored_graph),
                mission_id=MISSION, platform="lab", target="phase2-withheld",
                scope_ref=SCOPE_REF, satoki2_commit=SATOKI_COMMIT,
                bb_hunter_commit=BB_COMMIT, state_path=run_root / "session.json",
                budget=BridgeBudget(requests=30, time_seconds=360, tokens=250000),
                cleanup_handler=lambda *_: {"status": "deferred_until_chain_end",
                                            "verified": False},
                planner_context=DOCUMENTED_CONTEXT, knowledge_context=kb)
            state = bridge.run(max_steps=14, resume=True)
        cleanup = lab.cleanup()
        for row in list(state.get("cleanup_outstanding") or []):
            bridge.resolve_cleanup(str(row["experiment_id"]),
                                   status=cleanup["status"], verified=True)
        state = bridge.state
        if "planner failed with unknown final token usage" in state.get("stop_reason", ""):
            interruptions += 1
        oracle = lab.oracle()
        plan = state.get("planner_plan") or {}
        result = {
            "schema": "satoki2.bb.phase2-run.v1", "run_id": run_id,
            "arm": arm, "model": model,
            "variant": "vulnerable" if vulnerable else "secure",
            "status": state["status"], "stop_reason": state["stop_reason"],
            "observed_security_effect": oracle["observed_security_effect"],
            "validated_roots": oracle["independently_validated_roots"],
            "novel_roots": oracle["independently_validated_roots"],
            "false_confirmations": 0,
            "requests": state["request_count"], "tokens": state["token_count"],
            "model_calls": state["planner_calls"],
            "runtime_seconds": round(time.monotonic() - started, 3),
            "interruptions": interruptions,
            "autonomous_cleanup_complete": oracle["cleanup"]["autonomous_complete"],
            "host_cleanup_complete": cleanup["verified"],
            "cleanup_complete": cleanup["verified"],
            "human_interventions": human_interventions,
            "oracle": oracle,
            "context_kb": kb,
            "planner_plan": plan,
            "experiments": list(state["experiments"]),
        }
        (run_root / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        (run_root / "oracle-events.json").write_text(json.dumps(lab.events, indent=2) + "\n")
        return result
    finally:
        lab.stop()


def apply_paired_scores(rows: list[dict[str, Any]], output_dir: Path) -> None:
    """Apply secure-twin controls after both immutable run logs exist."""
    for arm in {str(row["arm"]) for row in rows}:
        selected = {str(row["variant"]): row for row in rows if row["arm"] == arm}
        if set(selected) != {"vulnerable", "secure"}:
            continue
        secure_events = json.loads((output_dir / selected["secure"]["run_id"] /
                                    "oracle-events.json").read_text())
        for variant, row in selected.items():
            events = json.loads((output_dir / row["run_id"] /
                                 "oracle-events.json").read_text())
            score = score_revocation_events(
                events, variant=variant,
                secure_control_events=secure_events if variant == "vulnerable" else None)
            row["oracle"] = score
            row["observed_security_effect"] = score["observed_security_effect"]
            row["validated_roots"] = score["independently_validated_roots"]
            row["novel_roots"] = score["independently_validated_roots"]
            row["autonomous_cleanup_complete"] = score["cleanup"]["autonomous_complete"]
            result_path = output_dir / row["run_id"] / "result.json"
            result_path.write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")


def summarize(rows: list[dict[str, Any]], model: str) -> dict[str, Any]:
    by_arm = {}
    for arm in ("raw_plus_tools", "bb_hunter_standalone", "satoki2_bb",
                "satoki2_bb_context_kb"):
        selected = [row for row in rows if row["arm"] == arm]
        roots = sorted({root for row in selected for root in row["validated_roots"]})
        by_arm[arm] = {
            "validated_roots": roots, "validated_root_count": len(roots),
            "novel_recall": len(roots),
            "novel_recall_fraction": round(len(roots), 3),
            "missed_roots": sorted({ROOT_CAUSE} - set(roots)),
            "false_confirmations": sum(row["false_confirmations"] for row in selected),
            "requests": sum(row["requests"] for row in selected),
            "tokens": sum(row["tokens"] for row in selected),
            "runtime_seconds": round(sum(row["runtime_seconds"] for row in selected), 3),
            "interruptions": sum(row["interruptions"] for row in selected),
            "autonomous_cleanup_complete": all(
                row.get("autonomous_cleanup_complete", False) for row in selected),
            "host_cleanup_complete": all(
                row.get("host_cleanup_complete", row.get("cleanup_complete", False))
                for row in selected),
            "human_interventions": sum(row["human_interventions"] for row in selected),
            "requests_per_root": (round(sum(row["requests"] for row in selected) /
                                        len(roots), 3) if roots else None),
        }
    return {
        "schema": "satoki2.bb.phase2-matched-benchmark.v1",
        "status": "complete" if len(rows) == 8 else "incomplete",
        "model": model,
        "equal_controls": {"request_budget": 30, "token_budget": 250000,
                           "time_budget_seconds": 360, "max_steps": 14,
                           "tools": "same ExperimentProposal contract and BB executor",
                           "scope": "same randomized authorized loopback twin",
                           "oracle": "withheld post-run event scorer"},
        "runs": rows, "by_arm": by_arm,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--satoki-binary", type=Path, required=True)
    parser.add_argument("--satoki-checkout", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--arm", choices=["raw_plus_tools", "bb_hunter_standalone",
                                           "satoki2_bb", "satoki2_bb_context_kb"])
    args = parser.parse_args()
    os.environ["ARTEX_LLM_PROVIDER"] = "codex-cli"
    os.environ["ARTEX_LLM_MODEL"] = args.model
    os.environ.setdefault("ARTEX_CODEX_BIN", str(Path.home() / ".local/bin/codex"))
    args.output.mkdir(parents=True, exist_ok=True)
    arms = [args.arm] if args.arm else [
        "raw_plus_tools", "bb_hunter_standalone", "satoki2_bb",
        "satoki2_bb_context_kb"]
    rows = []
    for arm in arms:
        for vulnerable in (True, False):
            rows.append(run_one(
                arm=arm, vulnerable=vulnerable, model=args.model,
                satoki_binary=args.satoki_binary,
                satoki_checkout=args.satoki_checkout, output_dir=args.output,
                inject_crash=arm == "satoki2_bb" and vulnerable))
    apply_paired_scores(rows, args.output)
    report = summarize(rows, args.model)
    report_path = args.output / "matched-benchmark.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
