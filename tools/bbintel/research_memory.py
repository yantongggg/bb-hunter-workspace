"""Durable, prompt-safe memory for bounded autonomous research.

The memory stores sanitized references and evidence summaries only.  It is not an
executor checkpoint: credentials and resolved resource values remain private to
the runtime graph.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .core import utc_now, write_json


SCHEMA = "bbintel.research_memory.v1"


def experiment_fingerprint(experiment: dict[str, Any]) -> str:
    """Return a stable signature without resolving opaque references."""
    bindings = []
    for row in experiment.get("bindings") or []:
        if not isinstance(row, dict):
            continue
        bindings.append({key: str(row.get(key) or "") for key in (
            "location", "name", "value_ref", "literal", "value_type")})
    if not bindings and experiment.get("resource_refs"):
        bindings = [{"location": "", "name": "", "value_ref": str(value),
                     "literal": "", "value_type": "reference"}
                    for value in experiment.get("resource_refs") or []]
    normalized = {
        "endpoint": str(experiment.get("endpoint") or ""),
        "method": str(experiment.get("method") or "").upper(),
        "actor": str(experiment.get("actor") or ""),
        "bindings": sorted(bindings, key=lambda row: tuple(row.values())),
    }
    return hashlib.sha256(json.dumps(
        normalized, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:20]


class ResearchMemory:
    """Persist evidence and expose a compact, epistemically labelled frontier."""

    def __init__(self, path: Path, *, platform: str, target: str):
        self.path = Path(path)
        self.platform = platform
        self.target = target
        self.data: dict[str, Any] = {
            "schema": SCHEMA, "platform": platform, "target": target,
            "evidence": [], "inferences": [], "dependencies": [],
            "experiment_fingerprints": [], "counts": {}, "updated_utc": utc_now(),
        }

    def checkpoint(self, *, decisions: list[dict[str, Any]], leads: list[dict[str, Any]],
                   chain_opportunities: list[dict[str, Any]],
                   state_transition_frontier: list[dict[str, Any]] | None = None) -> None:
        evidence: list[dict[str, Any]] = []
        inference_index: dict[tuple[str, str], dict[str, Any]] = {}
        fingerprints: list[str] = []
        experiments = 0
        negative = 0
        for row in decisions:
            if row.get("action") == "experiment":
                experiments += 1
                experiment = row.get("experiment") or {}
                observation = row.get("observation") or {}
                fingerprint = experiment_fingerprint(experiment)
                fingerprints.append(fingerprint)
                evidence.append({
                    "decision_id": row.get("id"), "epistemic_status": "observed",
                    "experiment_fingerprint": fingerprint,
                    "endpoint": experiment.get("endpoint"), "method": experiment.get("method"),
                    "actor": experiment.get("actor"),
                    "resource_refs": list(experiment.get("resource_refs") or []),
                    "status": observation.get("status"),
                    "observed_resources": list(observation.get("resource_handles") or []),
                    "semantic_states": list(observation.get("semantic_states") or []),
                    "negative_evidence": bool(row.get("negative_evidence")),
                })
                negative += bool(row.get("negative_evidence"))
            hypothesis = row.get("hypothesis")
            if isinstance(hypothesis, str) and hypothesis:
                inference_index[(hypothesis, "model_generated_unverified")] = {
                    "epistemic_status": "inferred", "summary": hypothesis,
                    "uncertainty": "model_generated_unverified",
                }
            for alternative in row.get("alternative_hypotheses") or []:
                if isinstance(alternative, str) and alternative:
                    inference_index[(alternative, "model_generated_alternative_unverified")] = {
                        "epistemic_status": "inferred", "summary": alternative,
                        "uncertainty": "model_generated_alternative_unverified",
                    }
        dependencies = [{
            "epistemic_status": "inferred", "uncertainty": "dependency_requires_validation",
            **{key: row.get(key) for key in (
                "from_decision_id", "to_decision_id", "resource_ref", "invariant_kind",
                "owner_actor", "reader_actor", "candidate_status")},
        } for row in chain_opportunities]
        transition_plans = list(state_transition_frontier or [])
        self.data = {
            "schema": SCHEMA, "platform": self.platform, "target": self.target,
            "evidence": evidence, "inferences": list(inference_index.values()),
            "dependencies": dependencies,
            "state_transition_frontier": transition_plans,
            "experiment_fingerprints": list(dict.fromkeys(fingerprints)),
            "counts": {
                "decisions": len(decisions), "experiments": experiments,
                "negative_experiments": negative, "research_leads": len(leads),
                "dependency_candidates": len(chain_opportunities),
                "open_state_transition_plans": sum(
                    row.get("status") in {"open", "preserved_open"}
                    for row in transition_plans),
            },
            "updated_utc": utc_now(),
        }
        write_json(self.path, self.data)

    def prompt_view(self, *, recent: int = 5) -> dict[str, Any]:
        """Return bounded recent evidence plus lossless indexes into older evidence."""
        evidence = self.data.get("evidence") or []
        inferences = self.data.get("inferences") or []
        dependencies = self.data.get("dependencies") or []
        transition_plans = self.data.get("state_transition_frontier") or []
        return {
            "schema": SCHEMA,
            "counts": dict(self.data.get("counts") or {}),
            "experiment_fingerprints": list(self.data.get("experiment_fingerprints") or []),
            "recent_evidence": evidence[-recent:],
            "active_inferences": inferences[-8:],
            "dependency_frontier": dependencies[-8:],
            "state_transition_frontier": transition_plans[-8:],
            "older_evidence": {
                "count": max(0, len(evidence) - recent),
                "decision_ids": [row.get("decision_id") for row in evidence[:-recent]],
                "status_histogram": self._histogram(row.get("status") for row in evidence[:-recent]),
                "resource_refs": sorted({str(ref) for row in evidence[:-recent]
                                         for ref in row.get("observed_resources") or []}),
            },
        }

    @staticmethod
    def _histogram(values) -> dict[str, int]:
        result: dict[str, int] = {}
        for value in values:
            key = str(value)
            result[key] = result.get(key, 0) + 1
        return result
