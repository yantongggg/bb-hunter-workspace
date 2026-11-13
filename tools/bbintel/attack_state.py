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


def _identifier_root(value: Any) -> str:
    """Normalize route slots and observed fields without assigning business meaning."""
    text = "".join(character.lower() for character in str(value) if character.isalnum())
    for suffix in ("reference", "ref", "identifier", "id", "uuid", "guid", "code", "number"):
        if text.endswith(suffix) and len(text) > len(suffix):
            return text[:-len(suffix)]
    return text


def state_transition_frontier(*, state: dict[str, Any], catalog: Any,
                              observation_graph: Any, workflows: list[dict[str, Any]],
                              steps_remaining: int) -> list[dict[str, Any]]:
    """Index evidence-backed lifecycle proof gaps; never declare a security finding.

    A frontier is derived from first-party write/read relationships and test-created
    resources. Route names and state values remain opaque, so novel workflows do not
    need a historical CVE or a vulnerability-specific keyword.
    """
    from .workflow import READ_METHODS

    decisions = [row for row in state.get("decisions", [])
                 if row.get("action") in {"experiment", "cleanup"}]
    validations = {str(row.get("chain_id") or ""): row
                   for row in state.get("chain_validations", [])}
    submitted = list(state.get("chains", []))
    endpoints = {row["id"]: row for row in catalog.endpoints()}
    frontier: list[dict[str, Any]] = []
    resources = observation_graph.prompt_view(max_resources=1000, max_facts=0)["resources"]
    for resource in resources:
        creators = [row for row in resource.get("created_by") or [] if row.get("actor")]
        if not creators:
            continue
        field_root = _identifier_root(resource.get("field"))
        if not field_root:
            continue
        for creator in creators:
            actor = str(creator.get("actor") or "")
            transition_operations = []
            observation_operations: dict[str, dict[str, Any]] = {}
            for workflow in workflows:
                endpoint = endpoints.get(str(workflow.get("endpoint") or ""))
                if endpoint is None:
                    continue
                target_slots = [*endpoint.get("path_slots", []),
                                *endpoint.get("query_slots", []),
                                *endpoint.get("body_slots", [])]
                if not any(_identifier_root(slot) == field_root for slot in target_slots):
                    continue
                transition_operations.append({
                    "endpoint": endpoint["id"], "method": workflow.get("method"),
                    "path_template": endpoint["path_template"],
                    "binding_slots": sorted(slot for slot in target_slots
                                            if _identifier_root(slot) == field_root),
                })
                related_ids = {str(row.get("endpoint") or "")
                               for row in workflow.get("related_read_endpoints") or []}
                related_ids.add(endpoint["id"])
                for related_id in related_ids:
                    related = endpoints.get(related_id)
                    if related is None or not set(related.get("methods") or []) & READ_METHODS:
                        continue
                    slots = [*related.get("path_slots", []), *related.get("query_slots", [])]
                    if not any(_identifier_root(slot) == field_root for slot in slots):
                        continue
                    observation_operations[related_id] = {
                        "endpoint": related_id, "methods": sorted(
                            set(related.get("methods") or []) & READ_METHODS),
                        "path_template": related["path_template"],
                        "binding_slots": sorted(slot for slot in slots
                                                if _identifier_root(slot) == field_root),
                    }
            if not transition_operations or not observation_operations:
                continue
            transition_keys = {(str(row["endpoint"]), str(row["method"]).upper())
                               for row in transition_operations}
            observation_ids = set(observation_operations)
            counterpart_resources = [row for row in resources
                                     if row["handle"] != resource["handle"] and
                                     row.get("field") == resource.get("field") and
                                     any(name != actor for name in row.get("associated_actors") or [])]
            relevant = []
            for index, decision in enumerate(decisions):
                experiment = decision.get("experiment") or {}
                if (experiment.get("actor") != actor or
                        resource["handle"] not in (experiment.get("resource_refs") or [])):
                    continue
                relevant.append((index, decision, str(experiment.get("method") or "").upper()))
            mutations = [(index, row) for index, row, method in relevant
                         if (str((row.get("experiment") or {}).get("endpoint") or ""), method)
                         in transition_keys]
            first_mutation = mutations[0][0] if mutations else None
            last_mutation = mutations[-1][0] if mutations else None
            baseline = [row for index, row, method in relevant
                        if method in READ_METHODS and
                        (row.get("experiment") or {}).get("endpoint") in observation_ids and
                        (first_mutation is None or index < first_mutation)]
            after = [row for index, row, method in relevant
                     if method in READ_METHODS and
                     (row.get("experiment") or {}).get("endpoint") in observation_ids and
                     last_mutation is not None and index > last_mutation]
            control_rows: list[dict[str, Any]] = []
            for counterpart in counterpart_resources:
                control_actors = [name for name in counterpart.get("associated_actors") or []
                                  if name != actor]
                for control_actor in control_actors:
                    control_relevant = []
                    for index, decision in enumerate(decisions):
                        experiment = decision.get("experiment") or {}
                        if (experiment.get("actor") == control_actor and
                                counterpart["handle"] in (experiment.get("resource_refs") or [])):
                            control_relevant.append(
                                (index, decision, str(experiment.get("method") or "").upper()))
                    control_mutations = [(index, row) for index, row, method in control_relevant
                                         if (str((row.get("experiment") or {}).get("endpoint") or ""),
                                             method) in transition_keys]
                    if not control_mutations:
                        continue
                    last_control_mutation = control_mutations[-1][0]
                    control_after = [row for index, row, method in control_relevant
                                     if index > last_control_mutation and method in READ_METHODS and
                                     (row.get("experiment") or {}).get("endpoint") in observation_ids]
                    if control_after:
                        control_rows.extend([control_mutations[-1][1], control_after[0]])
            stage_rows = {"baseline": baseline,
                          "transition": [row for _, row in mutations],
                          "after": after, "control": control_rows}
            stages = {name: {
                "status": "observed" if rows else "open",
                "decision_ids": [str(row.get("id") or "") for row in rows],
            } for name, rows in stage_rows.items()}
            delta = "unknown"
            if baseline and after:
                before_hash = (baseline[-1].get("observation") or {}).get("response_sha256")
                after_hash = (after[0].get("observation") or {}).get("response_sha256")
                if before_hash and after_hash:
                    delta = ("unchanged_after_transition" if before_hash == after_hash
                             else "changed_after_transition")
            affected_identities = []
            observed_actors = sorted({
                str((row.get("experiment") or {}).get("actor") or "")
                for row in decisions
                if resource["handle"] in ((row.get("experiment") or {}).get("resource_refs") or [])
                and (row.get("experiment") or {}).get("endpoint") in observation_ids
                and str((row.get("experiment") or {}).get("method") or "").upper() in READ_METHODS
            } - {"", "anonymous"})
            for observed_actor in observed_actors:
                identity_reads = [(index, row) for index, row in enumerate(decisions)
                                  if (row.get("experiment") or {}).get("actor") == observed_actor and
                                  resource["handle"] in ((row.get("experiment") or {}).get("resource_refs") or []) and
                                  (row.get("experiment") or {}).get("endpoint") in observation_ids and
                                  str((row.get("experiment") or {}).get("method") or "").upper() in READ_METHODS]
                before_rows = [row for index, row in identity_reads
                               if first_mutation is None or index < first_mutation]
                after_rows = [row for index, row in identity_reads
                              if last_mutation is not None and index > last_mutation]
                if not before_rows:
                    continue
                effect = "unknown"
                if after_rows:
                    before_observation = before_rows[-1].get("observation") or {}
                    after_observation = after_rows[0].get("observation") or {}
                    if int(before_observation.get("status") or 999) < 400:
                        if int(after_observation.get("status") or 999) >= 400:
                            effect = "access_revoked"
                        elif (before_observation.get("response_sha256") and
                              before_observation.get("response_sha256") ==
                              after_observation.get("response_sha256")):
                            effect = "access_persisted_unchanged"
                        else:
                            effect = "access_persisted_changed"
                affected_identities.append({
                    "actor": observed_actor,
                    "before_decision_ids": [str(row.get("id") or "") for row in before_rows],
                    "after_decision_ids": [str(row.get("id") or "") for row in after_rows],
                    "observed_effect": effect,
                    "epistemic_status": "observed" if after_rows else "inferred",
                })
            used_ids = {str(row.get("id") or "") for rows in stage_rows.values() for row in rows}
            validated = any(
                used_ids and used_ids.issubset(set(map(str, chain.get("decision_ids") or []))) and
                validations.get(str(chain.get("id") or ""), {}).get("independently_validated")
                for chain in submitted
            )
            proof_gaps = [("independent_control" if name == "control" else name)
                          for name, value in stages.items() if value["status"] == "open"]
            proof_gaps.extend(
                "post_transition_access:" + row["actor"]
                for row in affected_identities
                if not row["after_decision_ids"] and mutations
            )
            if not validated:
                proof_gaps.append("independent_reproduction")
            plan_status = "validated" if validated else (
                "preserved_open" if steps_remaining <= 0 else "open")
            frontier.append({
                "id": _ident("transition", resource["handle"], actor,
                             sorted(transition_keys), sorted(observation_ids)),
                "epistemic_status": "inferred",
                "uncertainty": "workflow_relationship_is_not_a_security_effect",
                "resource_ref": resource["handle"], "resource_field": resource.get("field"),
                "actor": actor, "created_by_action": creator.get("action_id"),
                "counterpart_refs": sorted(row["handle"] for row in counterpart_resources),
                "transition_operations": sorted(transition_operations,
                                                key=lambda row: (row["endpoint"], row["method"])),
                "observation_operations": sorted(observation_operations.values(),
                                                 key=lambda row: row["endpoint"]),
                "stages": stages, "observed_delta": delta,
                "affected_identities": affected_identities,
                "proof_gaps": list(dict.fromkeys(proof_gaps)), "status": plan_status,
            })
    return sorted(frontier, key=lambda row: (row["status"] == "validated", row["id"]))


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
        previous_resource_state: dict[tuple[str, str], tuple[str, str]] = {}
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
                    "method": experiment.get("method"),
                    "resource_refs": list(experiment.get("resource_refs") or []),
                    "semantic_states": list(observation.get("semantic_states") or []),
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
            method = str(experiment.get("method") or "").upper()
            for resource_ref in experiment.get("resource_refs") or []:
                resource_key = (str(experiment.get("actor") or ""), str(resource_ref))
                previous = previous_resource_state.get(resource_key)
                if previous and previous[0] != state_id and (
                        previous[1] not in {"GET", "HEAD", "OPTIONS"} or
                        method not in {"GET", "HEAD", "OPTIONS"}):
                    graph.add_edge(
                        previous[0], state_id, kind="state_transition",
                        epistemic_status="observed", evidence=[decision_id],
                        uncertainty="shared_resource_cross_operation_transition",
                    )
                previous_resource_state[resource_key] = (state_id, method)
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
