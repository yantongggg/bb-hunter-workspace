"""Prompt-safe evidence gaps and catalog-bound information-gain opportunities."""
from __future__ import annotations

import re
from typing import Any


def _name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def _resource_matches_slot(resource: dict[str, Any], slot: str) -> bool:
    if _name(resource.get("field")) == _name(slot):
        return True
    return any(_name(hint.get("name")) == _name(slot)
               for hint in resource.get("binding_hints") or [])


def _attempted(context: dict[str, Any]) -> set[tuple[str, str, str, tuple[str, ...]]]:
    return {
        (str(row.get("endpoint") or ""), str(row.get("method") or "").upper(),
         str(row.get("actor") or ""),
         tuple(sorted(str(ref) for ref in row.get("resource_refs") or [])))
        for row in context.get("attempted_experiments") or []
    }


def build_evidence_gap_frontier(context: dict[str, Any], *, limit: int = 12) -> dict[str, Any]:
    """Rank safe untried observations without asserting which one is correct.

    Matching uses only catalog slots and observed resource metadata. Route vocabulary,
    fixture IDs and oracle answers are deliberately absent.
    """
    attempted = _attempted(context)
    resources = list((context.get("observation_graph") or {}).get("resources") or [])
    actors = [str(row.get("actor") or "") for row in context.get("identities") or []]
    opportunities: list[dict[str, Any]] = []
    for endpoint in context.get("endpoints") or []:
        endpoint_id = str(endpoint.get("id") or "")
        slots = [str(value) for value in endpoint.get("path_slots") or []]
        methods = [str(value).upper() for value in endpoint.get("methods") or []]
        safe_methods = [method for method in methods if method in {"GET", "HEAD"}]
        if not endpoint_id or not safe_methods:
            continue
        compatible = [row for row in resources
                      if not slots or any(_resource_matches_slot(row, slot) for slot in slots)]
        for resource in compatible or ([{}] if not slots else []):
            handle = str(resource.get("handle") or "")
            associated = [str(value) for value in resource.get("associated_actors") or []]
            for actor in actors:
                refs = (handle,) if handle else ()
                for method in safe_methods:
                    key = (endpoint_id, method, actor, refs)
                    if key in attempted:
                        continue
                    score = 1.0
                    score += 2.0 if handle and slots else 0.0
                    score += 1.0 if actor in associated else 0.0
                    score += 0.75 if associated and actor not in associated else 0.0
                    score += 0.5 if not endpoint.get("observations") else 0.0
                    opportunities.append({
                        "endpoint": endpoint_id, "method": method, "actor": actor,
                        "resource_refs": list(refs), "score": score,
                        "basis": [item for item in (
                            "catalog-bound read",
                            "slot matches an observed resource field" if handle and slots else None,
                            "same-actor control" if actor in associated else
                            "alternate-actor comparison" if associated else None,
                            "previously unobserved surface" if not endpoint.get("observations") else None,
                        ) if item],
                        "evidence_role": "candidate_observation_not_independent_proof",
                        "proof_requirements": [
                            "matched legitimate control",
                            "independent reproduction",
                            "authoritative state or non-status security effect",
                        ],
                    })
    opportunities.sort(key=lambda row: (-row["score"], row["endpoint"], row["method"],
                                        row["actor"], row["resource_refs"]))
    recent = list(context.get("recent_decisions") or [])
    response_only = any(row.get("action") == "experiment" and row.get("observation")
                        for row in recent)
    return {
        "schema": "bbintel.evidence_gap_frontier.v1",
        "active_questions": [
            "What exact invariant and actor/resource/state condition is being tested?",
            "Could the observed response be a projection, cache, stale state, or legitimate policy result?",
            "Which independent observation would show persisted state or a side effect?",
            "What matched positive and negative controls distinguish competing explanations?",
            "Which catalog-bound experiment most efficiently falsifies the active hypothesis?",
            "Are prerequisites, permissions, scope and cleanup obligations satisfied?",
        ],
        "proof_gaps": (["response_observed_but_independent_state_or_effect_not_yet_bound"]
                       if response_only else ["no_experimental_observation_yet"]),
        "ranked_catalog_opportunities": opportunities[:limit],
        "advisory_only": True,
        "selection_rule": "Prefer a discriminating opportunity when relevant; do not force one when unsafe, irrelevant, unsupported or outside scope.",
    }
