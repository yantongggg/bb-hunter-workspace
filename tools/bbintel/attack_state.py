"""Persistent epistemic graph for autonomous multi-step research."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .core import utc_now, write_json


def _ident(prefix: str, *parts: Any) -> str:
    raw = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return prefix + "-" + hashlib.sha256(raw.encode()).hexdigest()[:16]


class AttackStateGraph:
    """Record facts and model inferences without persisting target values or credentials."""

    SCHEMA = "bbintel.attack_state_graph.v1"

    def __init__(self) -> None:
        self.nodes: dict[str, dict[str, Any]] = {}
        self.edges: dict[str, dict[str, Any]] = {}

    def add_node(self, ident: str, *, kind: str, epistemic_status: str,
                 attributes: dict[str, Any], uncertainty: str = "") -> str:
        if epistemic_status not in {"observed", "inferred"}:
            raise ValueError("Attack-state knowledge must be observed or inferred")
        self.nodes[ident] = {
            "id": ident, "kind": kind, "epistemic_status": epistemic_status,
            "uncertainty": uncertainty, "attributes": attributes,
        }
        return ident

    def add_edge(self, source: str, target: str, *, kind: str,
                 epistemic_status: str, evidence: list[str] | None = None,
                 uncertainty: str = "") -> str:
        if source not in self.nodes or target not in self.nodes:
            raise ValueError("Attack-state edges require existing nodes")
        ident = _ident("edge", source, target, kind)
        self.edges[ident] = {
            "id": ident, "source": source, "target": target, "kind": kind,
            "epistemic_status": epistemic_status, "evidence": sorted(set(evidence or [])),
            "uncertainty": uncertainty,
        }
        return ident

    @classmethod
    def from_research(cls, *, platform: str, target: str, state: dict[str, Any],
                      catalog: Any, observation_graph: Any,
                      actors: list[dict[str, Any]]) -> "AttackStateGraph":
        graph = cls()
        for actor in actors:
            name = str(actor.get("actor") or "")
            graph.add_node(
                "identity:" + name, kind="identity", epistemic_status="observed",
                attributes={"actor": name, "kind": actor.get("kind")},
            )
        for endpoint in catalog.endpoints():
            for method in endpoint.get("methods") or []:
                graph.add_node(
                    f"operation:{endpoint['id']}:{method}", kind="operation",
                    epistemic_status="observed", attributes={
                        "endpoint": endpoint["id"], "method": method,
                        "path_template": endpoint["path_template"],
                    },
                )
        for resource in observation_graph.prompt_view(max_resources=1000, max_facts=0)["resources"]:
            graph.add_node(
                "resource:" + resource["handle"], kind="resource",
                epistemic_status="inferred", uncertainty="identifier_association_not_ownership",
                attributes={key: resource.get(key) for key in (
                    "handle", "field", "value_type", "source_endpoint", "source_pointer",
                    "associated_actors", "seen_by", "ownership", "created_by",
                    "workflow_dependencies", "cleanup",
                )},
            )

        first_observed: dict[str, str] = {}
        previous_state: dict[tuple[str, str], str] = {}
        for row in state.get("decisions", []):
            decision_id = str(row.get("id") or "")
            if not decision_id:
                continue
            hypothesis = str(row.get("hypothesis") or "")
            if hypothesis:
                hypothesis_id = _ident("hypothesis", hypothesis)
                graph.add_node(
                    hypothesis_id, kind="hypothesis", epistemic_status="inferred",
                    uncertainty="model_generated_unverified",
                    attributes={"summary": hypothesis[:600]},
                )
            else:
                hypothesis_id = ""
            alternative_ids = []
            for alternative in row.get("alternative_hypotheses") or []:
                alternative_id = _ident("hypothesis", alternative)
                graph.add_node(
                    alternative_id, kind="hypothesis", epistemic_status="inferred",
                    uncertainty="model_generated_alternative_unverified",
                    attributes={"summary": str(alternative)[:600], "alternative": True},
                )
                alternative_ids.append(alternative_id)
            if row.get("action") != "experiment":
                continue
            experiment = row.get("experiment") or {}
            observation = row.get("observation") or {}
            experiment_id = "experiment:" + decision_id
            graph.add_node(
                experiment_id, kind="experiment", epistemic_status="observed",
                attributes={
                    "decision_id": decision_id, "phase": row.get("phase"),
                    "actor": experiment.get("actor"), "endpoint": experiment.get("endpoint"),
                    "method": experiment.get("method"),
                    "resource_refs": list(experiment.get("resource_refs") or []),
                    "negative_evidence": bool(row.get("negative_evidence")),
                },
            )
            actor_id = "identity:" + str(experiment.get("actor") or "")
            operation_id = f"operation:{experiment.get('endpoint')}:{experiment.get('method')}"
            if actor_id in graph.nodes:
                graph.add_edge(experiment_id, actor_id, kind="performed_by",
                               epistemic_status="observed")
            if operation_id in graph.nodes:
                graph.add_edge(experiment_id, operation_id, kind="invokes",
                               epistemic_status="observed")
            if hypothesis_id:
                graph.add_edge(experiment_id, hypothesis_id, kind="tests",
                               epistemic_status="inferred",
                               uncertainty="model_experiment_rationale")
            for alternative_id in alternative_ids:
                graph.add_edge(experiment_id, alternative_id, kind="distinguishes_from",
                               epistemic_status="inferred",
                               uncertainty="model_competing_explanation")
            evidence_id = "evidence:" + decision_id
            graph.add_node(
                evidence_id, kind="evidence", epistemic_status="observed",
                attributes={key: observation.get(key) for key in (
                    "status", "response_sha256", "json_kind", "field_count",
                    "response_bytes_capped", "resource_handles", "shape_paths",
                    "semantic_states",
                )},
            )
            graph.add_edge(experiment_id, evidence_id, kind="produces",
                           epistemic_status="observed", evidence=[decision_id])
            state_id = "state:" + decision_id
            graph.add_node(
                state_id, kind="application_state", epistemic_status="observed",
                attributes={
                    "actor": experiment.get("actor"), "endpoint": experiment.get("endpoint"),
                    "status": observation.get("status"),
                    "response_sha256": observation.get("response_sha256"),
                },
            )
            graph.add_edge(evidence_id, state_id, kind="describes_state",
                           epistemic_status="observed", evidence=[decision_id])
            state_key = (str(experiment.get("actor") or ""), str(experiment.get("endpoint") or ""))
            if state_key in previous_state:
                graph.add_edge(
                    previous_state[state_key], state_id, kind="state_transition",
                    epistemic_status="observed", evidence=[decision_id],
                    uncertainty="response_state_transition_not_necessarily_persisted_state",
                )
            previous_state[state_key] = state_id
            for resource_ref in experiment.get("resource_refs") or []:
                resource_id = "resource:" + str(resource_ref)
                if resource_id not in graph.nodes:
                    continue
                graph.add_edge(experiment_id, resource_id, kind="targets",
                               epistemic_status="observed", evidence=[decision_id])
                source_decision = first_observed.get(str(resource_ref))
                if source_decision and source_decision != decision_id:
                    source_evidence = "evidence:" + source_decision
                    graph.add_edge(
                        experiment_id, source_evidence, kind="depends_on",
                        epistemic_status="inferred", evidence=[source_decision, decision_id],
                        uncertainty="reference_flow_dependency",
                    )
            for resource_ref in observation.get("resource_handles") or []:
                resource_id = "resource:" + str(resource_ref)
                if resource_id in graph.nodes:
                    graph.add_edge(evidence_id, resource_id, kind="observes",
                                   epistemic_status="observed", evidence=[decision_id])
                    first_observed.setdefault(str(resource_ref), decision_id)

        validations = {str(row.get("chain_id") or ""): row
                       for row in state.get("chain_validations", [])}
        for chain in state.get("chains", []):
            chain_name = str(chain.get("id") or "")
            if not chain_name:
                continue
            chain_id = "chain:" + chain_name
            validation = validations.get(chain_name, {})
            graph.add_node(
                chain_id, kind="security_hypothesis", epistemic_status="inferred",
                uncertainty=str(chain.get("uncertainty") or "model_generated_unverified")[:600],
                attributes={
                    "chain_id": chain_name, "claim": str(chain.get("claim") or "")[:600],
                    "root_cause": str(chain.get("root_cause") or "")[:600],
                    "invariant_kind": chain.get("invariant_kind"),
                    "decision_ids": list(chain.get("decision_ids") or []),
                    "verdict": chain.get("verdict"),
                },
            )
            for decision_id in chain.get("decision_ids") or []:
                experiment_id = "experiment:" + str(decision_id)
                if experiment_id in graph.nodes:
                    graph.add_edge(experiment_id, chain_id, kind="supports",
                                   epistemic_status="inferred", evidence=[str(decision_id)],
                                   uncertainty="candidate_chain_interpretation")
            for dependency in chain.get("dependencies") or []:
                source_state = "state:" + str(dependency.get("from_decision_id") or "")
                target_state = "state:" + str(dependency.get("to_decision_id") or "")
                if source_state in graph.nodes and target_state in graph.nodes:
                    graph.add_edge(
                        source_state, target_state, kind="enables",
                        epistemic_status="inferred",
                        evidence=[str(dependency.get("from_decision_id") or ""),
                                  str(dependency.get("to_decision_id") or "")],
                        uncertainty="model_proposed_dependency_independently_checked",
                    )
            if validation:
                validation_id = "chain_evidence:" + chain_name
                graph.add_node(
                    validation_id, kind="validation_evidence", epistemic_status="observed",
                    attributes={
                        "chain_id": chain_name,
                        "independently_validated": bool(validation.get("independently_validated")),
                        "status": validation.get("status"),
                        "checks": validation.get("checks") or {},
                        "missing": validation.get("missing") or [],
                        "verified": False,
                    },
                )
                graph.add_edge(validation_id, chain_id, kind="evaluates",
                               epistemic_status="observed", evidence=[chain_name])
        return graph

    def compact_view(self, *, recent: int = 24) -> dict[str, Any]:
        nodes = list(self.nodes.values())
        edges = list(self.edges.values())
        return {
            "schema": self.SCHEMA,
            "counts": {
                "nodes": len(nodes), "edges": len(edges),
                "observed": sum(row["epistemic_status"] == "observed" for row in nodes + edges),
                "inferred": sum(row["epistemic_status"] == "inferred" for row in nodes + edges),
            },
            "recent_nodes": nodes[-recent:], "recent_edges": edges[-recent:],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.SCHEMA, "updated_utc": utc_now(),
            "nodes": sorted(self.nodes.values(), key=lambda row: row["id"]),
            "edges": sorted(self.edges.values(), key=lambda row: row["id"]),
        }

    def save(self, path: Path) -> None:
        write_json(path, self.to_dict())
