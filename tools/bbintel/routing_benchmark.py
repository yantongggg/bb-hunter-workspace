"""Frozen, model-free comparison of hypothesis routing policies."""
from __future__ import annotations

import copy
import hashlib
import json
import time
from pathlib import Path
from typing import Any

from .hypothesis import route_research_queue
from .routing_benchmark_target import local_twins, reproduce_experiment


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _legacy(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(copy.deepcopy(candidates), key=lambda row: float(row.get("score") or 0),
                  reverse=True)[:5]


def _soft(case: dict[str, Any], *, with_context: bool) -> list[dict[str, Any]]:
    queue = route_research_queue(
        copy.deepcopy(case["candidates"]), active_limit=5, exploration_slots=1,
        request_budget=10,
        contextual_kb=case.get("contextual_kb") if with_context else None,
    )
    return queue["active"]


def _score(selections: dict[str, list[str]], oracle: dict[str, Any], elapsed_ms: float) -> dict[str, Any]:
    roots = {root for case in oracle["cases"].values() for root in case["roots"]}
    novel_roots = {root for case in oracle["cases"].values()
                   for root, meta in case["roots"].items() if meta.get("novel")}
    validated: set[str] = set()
    selected_count = 0
    true_candidates = 0
    requests = 0
    effect_times = []
    false_confirmations = 0
    cleanup_checks = 0
    validation_elapsed_ms = 0.0
    for case_id, candidate_ids in selections.items():
        case = oracle["cases"][case_id]
        outcomes = case.get("outcomes") or {}
        for candidate_id in candidate_ids:
            selected_count += 1
            outcome = outcomes.get(candidate_id)
            requests += int((outcome or {}).get("requests") or 1)
            validation_elapsed_ms += float((outcome or {}).get("first_effect_ms") or 0)
            if not outcome or not outcome.get("security_effect"):
                continue
            true_candidates += 1
            root = str(outcome["root"])
            independently_proved = (outcome.get("independent_reproduction") is True and
                                    outcome.get("secure_twin_effect") is False)
            if independently_proved:
                validated.add(root)
                effect_times.append(validation_elapsed_ms)
                cleanup_checks += int(outcome.get("cleanup_verified") is True)
            else:
                false_confirmations += 1
    return {
        "top5_precision": round(true_candidates / selected_count, 4) if selected_count else 0,
        "top5_recall": round(len(validated) / len(roots), 4) if roots else 0,
        "validated_root_causes": len(validated),
        "validated_root_ids": sorted(validated),
        "novel_root_recall": round(len(validated & novel_roots) / len(novel_roots), 4)
        if novel_roots else 0,
        "false_confirmations": false_confirmations,
        "false_rejection_missed_roots": len(roots - validated),
        "requests": requests,
        "experiments_per_validated_root": round(requests / len(validated), 4)
        if validated else None,
        "first_verified_effect_ms": min(effect_times) if effect_times else None,
        "model_calls": 0,
        "tokens": 0,
        "wall_time_ms": round(elapsed_ms + validation_elapsed_ms, 3),
        "human_hints": 0,
        "human_interventions": 0,
        "runtime_interruptions": 0,
        "cleanup_complete": cleanup_checks == len(validated),
    }


def run_frozen_routing_benchmark(root: Path) -> dict[str, Any]:
    candidate_path = root / "candidates.json"
    oracle_path = root / "oracle.json"
    candidates = json.loads(candidate_path.read_text(encoding="utf-8"))
    systems = {
        "A_legacy_ranking": lambda case: _legacy(case["candidates"]),
        "B_soft_routing": lambda case: _soft(case, with_context=False),
        "C_soft_routing_context_kb": lambda case: _soft(case, with_context=True),
    }
    selected: dict[str, dict[str, list[str]]] = {}
    elapsed: dict[str, float] = {}
    # The oracle is intentionally unavailable until every policy has frozen its Top-5.
    for name, policy in systems.items():
        started = time.perf_counter()
        selected[name] = {
            case["id"]: [row["id"] for row in policy(case)]
            for case in candidates["cases"]
        }
        elapsed[name] = (time.perf_counter() - started) * 1000
    oracle = json.loads(oracle_path.read_text(encoding="utf-8"))
    proof_cache: dict[tuple[str, str], dict[str, Any]] = {}
    with local_twins() as (vulnerable_base, secure_base):
        for rows in selected.values():
            for case_id, candidate_ids in rows.items():
                experiments = oracle["cases"][case_id].get("experiments") or {}
                for candidate_id in candidate_ids:
                    key = (case_id, candidate_id)
                    if key in proof_cache:
                        continue
                    experiment = experiments.get(candidate_id)
                    proof = reproduce_experiment(
                        vulnerable_base, secure_base,
                        str((experiment or {}).get("kind") or "negative_control"),
                    )
                    proof_cache[key] = {
                        **proof,
                        "root": str((experiment or {}).get("root") or ""),
                    }
    scored_oracles = {}
    for name, rows in selected.items():
        scored = copy.deepcopy(oracle)
        for case_id, candidate_ids in rows.items():
            scored["cases"][case_id]["outcomes"] = {
                candidate_id: proof_cache[(case_id, candidate_id)]
                for candidate_id in candidate_ids
            }
        scored_oracles[name] = scored
    results = {name: _score(rows, scored_oracles[name], elapsed[name])
               for name, rows in selected.items()}
    baseline_roots = set(results["A_legacy_ranking"]["validated_root_ids"])
    for name, result in results.items():
        result["new_roots_missed_by_baseline"] = sorted(
            set(result["validated_root_ids"]) - baseline_roots)
    improved = results["C_soft_routing_context_kb"]
    baseline = results["A_legacy_ranking"]
    go = (improved["validated_root_causes"] > baseline["validated_root_causes"] and
          improved["novel_root_recall"] >= baseline["novel_root_recall"] and
          improved["false_confirmations"] == 0)
    return {
        "schema": "bbintel.creative_routing_benchmark.v1",
        "frozen_seed": candidates["frozen_seed"],
        "candidate_sha256": _sha256(candidate_path),
        "oracle_sha256": _sha256(oracle_path),
        "selection_before_oracle_load": True,
        "selections": selected,
        "results": results,
        "decision": "GO" if go else "NO-GO",
        "decision_basis": (
            "Context-aware soft routing found more independently reproduced roots than legacy, "
            "did not reduce novel-root recall, and produced no false confirmation."
            if go else
            "The frozen comparison did not demonstrate safe discovery uplift over legacy."
        ),
    }
