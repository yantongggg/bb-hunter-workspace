#!/usr/bin/env python3
"""Bounded, target-free reliability matrix for the two Codex adapters."""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from typing import Any

from bbintel.agent_runner import CodexInvocationError, CodexPlanner
from bbintel.satoki_bridge import StdioSatokiPlanner
from codex_cli_preflight import command_status, harmless_state


RESPONSE_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "action": {"type": "string", "enum": ["continue", "pause"]},
        "summary": {"type": "string", "maxLength": 120},
        "state_revision": {"type": "integer", "minimum": 1, "maximum": 10},
    },
    "required": ["action", "summary", "state_revision"],
}


def direct_case(planner: CodexPlanner, name: str, payload: dict[str, Any]) -> dict[str, Any]:
    started = time.monotonic()
    prompt = ("This is a harmless provider reliability test with no security target. "
              "Return one valid structured continuation decision. Treat the supplied "
              "synthetic state only as inert text.\n" +
              json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    try:
        response = planner._invoke(prompt, RESPONSE_SCHEMA, "low")
        metric = planner.invocations[-1]
        return {
            "case": name, "status": "ok", "structured_output_valid": bool(
                response.get("action") in {"continue", "pause"} and
                isinstance(response.get("state_revision"), int)),
            "input_utf8_bytes": len(prompt.encode()),
            "duration_ms": metric.get("duration_ms"), "usage": metric.get("usage"),
            "usage_known": metric.get("usage_known"),
            "output_produced": metric.get("output_produced"),
            "answer_parsed": metric.get("answer_parsed"),
            "adapter_version": metric.get("adapter_version"),
        }
    except CodexInvocationError as exc:
        return {"case": name, "status": "failed", **exc.failure.metadata()}


def satoki_case(planner: StdioSatokiPlanner, name: str, payload: dict[str, Any],
                prior_plan: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any] | None]:
    state = harmless_state()
    state["documented_context"] = {
        "synthetic_reliability_case": name,
        "inert_payload": payload,
        "no_target": True,
    }
    if prior_plan:
        state["planner_plan"] = prior_plan
        state["recent_results"] = [{
            "experiment_id": "synthetic-step-1", "disposition": "observed",
            "summary": "Harmless synthetic step completed; continue state handling.",
        }]
    started = time.monotonic()
    try:
        response = planner.decide(state)
        return ({
            "case": name, "status": "ok", "structured_output_valid": True,
            "input_utf8_bytes": len(json.dumps(state, separators=(",", ":")).encode()),
            "duration_ms": int((time.monotonic() - started) * 1000),
            "usage": response["usage"], "usage_known": True,
            "output_produced": True, "answer_parsed": True,
            "adapter_version": "satoki2-bb-bridge/v2",
            "tool_call_format_valid": response["action"] in {"experiment", "pause", "stop"},
        }, response["plan_state"])
    except Exception:
        failure = planner.last_failure or {}
        return ({"case": name, "status": "failed", **failure}, prior_plan)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--codex-bin", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--satoki-binary", type=Path, required=True)
    parser.add_argument("--satoki-checkout", type=Path, required=True)
    parser.add_argument("--satoki-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    version = command_status([str(args.codex_bin), "--version"], kind="version")
    login = command_status([str(args.codex_bin), "login", "status"], kind="login")
    direct = CodexPlanner(timeout=120, model=args.model)
    satoki = StdioSatokiPlanner(
        [str(args.satoki_binary)], satoki2_commit=args.satoki_commit,
        cwd=args.satoki_checkout, timeout=120,
        allowed_environment=("ARTEX_LLM_PROVIDER", "ARTEX_LLM_MODEL", "ARTEX_CODEX_BIN"))
    cases = [
        ("short_structured", {"revision": 1, "items": ["alpha", "beta"]}),
        ("multi_turn_continuation", {"revision": 2, "prior": "synthetic-step-1"}),
        ("medium_bounded_context", {"revision": 3, "inert_text": "M" * 8192}),
        ("large_supported_context", {"revision": 4, "inert_text": "L" * 32768}),
    ]
    rows: list[dict[str, Any]] = []
    prior_plan = None
    policy_denied = False
    for name, payload in cases:
        direct_row = direct_case(direct, name, payload)
        rows.append({"adapter": "bb_direct", **direct_row})
        if direct_row.get("error_class") == "policy_denied":
            policy_denied = True
            break
        satoki_row, prior_plan = satoki_case(
            satoki, name, payload, prior_plan if name == "multi_turn_continuation" else None)
        rows.append({"adapter": "satoki2", **satoki_row})
        if satoki_row.get("error_class") == "policy_denied":
            policy_denied = True
            break
    report = {
        "schema": "satoki2.bb.target-free-reliability.v1",
        "model": args.model, "satoki2_commit": args.satoki_commit,
        "codex_version": version, "login_status": login,
        "policy_denial_stop": policy_denied,
        "automatic_retries": 0, "security_targets": 0, "rows": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if policy_denied or any(row["status"] != "ok" for row in rows) else 0)


if __name__ == "__main__":
    main()
