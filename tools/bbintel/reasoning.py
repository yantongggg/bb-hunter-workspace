"""Adaptive reasoning-effort profiles. No vendor-specific knobs."""
from __future__ import annotations

from typing import Any

from . import SCHEMA_REASONING
from .core import EFFORT_LEVELS, utc_now

TASK_BASE_EFFORT = {
    "file_org": "low",
    "dashboard": "low",
    "run_replay": "low",
    "recon": "moderate",
    "ingest_surface": "moderate",
    "scope_record": "moderate",
    "scope_resolution": "high",
    "target_modeling": "high",
    "authz_matrix": "high",
    "hypothesis_expansion": "high",
    "authorization_analysis": "high",
    "business_logic": "very_high",
    "state_machine": "very_high",
    "race_analysis": "very_high",
    "chaining": "maximum",
    "final_validation": "maximum",
    "contradiction_analysis": "maximum",
    "root_cause": "maximum",
    "variant_discovery": "very_high",
    "reporting": "high",
}

BUMP = {
    "low": "moderate",
    "moderate": "high",
    "high": "very_high",
    "very_high": "maximum",
    "maximum": "maximum",
}

SIGNAL_BUMPS = {
    "money": 1,
    "identity": 1,
    "multi_tenant": 1,
    "conflicting_observations": 2,
    "chain_candidate": 2,
    "state_machine": 1,
    "cross_feature": 1,
    "ambiguous_scope": 1,
}


def recommend(task: str, signals: list[str] | None = None, profile: str | None = None) -> dict[str, Any]:
    """Return an effort recommendation any agent can apply.

    Profiles are named depths (low..maximum), not Codex/Grok product settings.
    Agents should use deeper reasoning on high/very_high/maximum tasks and keep
    routine recon and file organization at moderate or below.
    """
    task_key = task.strip().lower().replace("-", "_").replace(" ", "_")
    base = TASK_BASE_EFFORT.get(task_key, "high")
    signals = [s.strip().lower().replace("-", "_") for s in (signals or []) if s.strip()]
    bump_count = sum(SIGNAL_BUMPS.get(signal, 0) for signal in signals)
    effort = base
    for _ in range(min(bump_count, 3)):
        effort = BUMP[effort]
    if profile:
        if profile not in EFFORT_LEVELS:
            raise ValueError("Unknown reasoning profile: " + profile)
        if EFFORT_LEVELS.index(profile) > EFFORT_LEVELS.index(effort):
            effort = profile
    return {
        "schema": SCHEMA_REASONING,
        "task": task_key,
        "effort": effort,
        "base_effort": base,
        "signals": signals,
        "rationale": _rationale(task_key, effort, signals),
        "apply": _apply_text(effort),
        "evaluate_whether_deeper_helped": effort in {"very_high", "maximum"},
        "vendor_agnostic": True,
        "utc": utc_now(),
    }


def _rationale(task: str, effort: str, signals: list[str]) -> str:
    bits = [f"Task `{task}` maps to {effort} effort."]
    if signals:
        bits.append("Raised because of: " + ", ".join(signals) + ".")
    bits.append("Optimize for research accuracy, not token use, analysis length, or hypothesis count.")
    return " ".join(bits)


def _apply_text(effort: str) -> str:
    return {
        "low": "Use tools and short notes. Do not expand hypotheses.",
        "moderate": "Inventory and organize. Record observations. Do not confirm findings.",
        "high": "Build the model and ranked hypotheses. Challenge obvious assumptions.",
        "very_high": "Work the state machine, money invariants, or race with explicit expected vs actual state.",
        "maximum": "Independent validation, contradiction search, and chain analysis. Do not mark confirmed without the evidence gate.",
    }[effort]


def record_effectiveness(previous: dict[str, Any], outcome: str, deeper_helped: bool | None) -> dict[str, Any]:
    row = dict(previous)
    row["outcome"] = outcome
    row["deeper_reasoning_helped"] = deeper_helped
    row["evaluated_utc"] = utc_now()
    return row
