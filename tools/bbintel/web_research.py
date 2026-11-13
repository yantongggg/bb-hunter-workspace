"""Generalized model-driven Web/API research over discovered local surfaces."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Iterable

from .auth_context import AuthContextStore
from .attack_state import AttackStateGraph, state_transition_frontier as build_state_transition_frontier
from .chain_validation import IndependentChainValidator
from .coverage import reconcile_research_coverage
from .core import read_json, research_dir, target_dir, utc_now, write_json
from .experiment import ExperimentExecutor
from .generic_validation import IndependentComparisonValidator
from .observations import ObservationGraph
from .research_memory import ResearchMemory
from .source_runtime import source_runtime_leads
from .surface import SurfaceCatalog, discover_live, ingest_file, merge_catalogs
from .workflow import DurableWorkflowJournal, READ_METHODS, WorkflowLedger, discovered_workflows


def _isolate_model_planner(planner: Any, auth: AuthContextStore) -> None:
    """Fail closed unless a model-backed planner can exclude target credentials."""
    if getattr(planner, "decision_source", "") not in {"model", "hybrid"}:
        return
    configure = getattr(planner, "configure_isolation", None)
    if not callable(configure):
        raise RuntimeError("Model planner does not support mandatory credential isolation")
    configure(
        credential_env_names=auth.credential_environment_names(),
        credential_values=auth.credential_values(),
    )


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _state_path(platform: str, target: str) -> Path:
    return research_dir(platform, target) / "web_research.json"


def build_surface(platform: str, target: str, config: dict,
                  source_files: Iterable[Path] = ()) -> tuple[SurfaceCatalog, list[dict[str, Any]]]:
    base = str(config.get("base_url") or "").rstrip("/")
    catalog, observations = discover_live(
        base, platform=platform, target=target, lab=bool(config.get("lab")),
        entry_paths=config.get("entrypoints") or ["/"],
    )
    root = target_dir(platform, target)
    configured = config.get("surface_sources") or []
    if not isinstance(configured, list):
        raise ValueError("surface_sources must be a list")
    sources = [Path(item) if Path(item).is_absolute() else root / item for item in configured]
    sources.extend(Path(item) for item in source_files)
    for path in sources:
        ingest_file(path, catalog)
    if not catalog.endpoints():
        raise ValueError("Surface discovery produced no authorized endpoint candidates")
    classifications = config.get("access_intents") or []
    if not isinstance(classifications, list):
        raise ValueError("access_intents must be a list of independently evidenced classifications")
    for row in classifications:
        if not isinstance(row, dict) or set(row) != {
                "path_template", "intent", "source", "evidence_kind"}:
            raise ValueError("Invalid access-intent classification")
        catalog.classify_access_intent(
            str(row["path_template"]), intent=str(row["intent"]),
            source=str(row["source"]), evidence_kind=str(row["evidence_kind"]),
            lab=bool(config.get("lab")),
        )
    return catalog, observations


def _bounded_text(value: Any, *, minimum: int = 0, maximum: int = 800) -> str:
    if not isinstance(value, str) or len(value) < minimum or len(value) > maximum:
        raise ValueError("Planner returned invalid bounded text")
    return value


def _negative(observation: dict[str, Any]) -> bool:
    return (observation.get("status", 999) >= 400 or observation.get("json_kind") == "non_json" or
            not observation.get("resource_handles"))


def _research_leads(state: dict[str, Any], graph: ObservationGraph) -> list[dict[str, Any]]:
    """Return evidence-backed cross-identity observations, without calling them findings."""
    leads: list[dict[str, Any]] = []
    validated_chain_ids = {validation.get("chain_id")
                           for validation in state.get("chain_validations", [])
                           if validation.get("independently_validated")}
    validated_chain_decisions = {
        str(dependency.get("to_decision_id"))
        for chain in state.get("chains", []) if chain.get("id") in validated_chain_ids
        for dependency in chain.get("dependencies") or []
        if dependency.get("to_decision_id")
    }
    validated_chain_endpoints = {
        (decision.get("experiment") or {}).get("endpoint")
        for decision in state.get("decisions", [])
        if decision.get("id") in validated_chain_decisions
    }
    for row in state.get("decisions", []):
        if row.get("action") != "experiment":
            continue
        experiment = row.get("experiment") or {}
        reader = str(experiment.get("actor") or "")
        observed = set((row.get("observation") or {}).get("resource_handles") or [])
        for resource_ref in experiment.get("resource_refs") or []:
            if resource_ref not in observed:
                continue
            resource = graph.resource(resource_ref)
            for owner in resource.get("associated_actors") or []:
                if not owner or owner == reader:
                    continue
                counterpart = graph.counterpart(resource_ref, reader)
                if counterpart is None:
                    continue
                matching = [candidate for candidate in state.get("candidates", [])
                            if candidate.get("decision_id") == row.get("id") and
                            candidate.get("resource_ref") == resource_ref and
                            candidate.get("owner_actor") == owner and
                            candidate.get("reader_actor") == reader]
                covered = any(
                    validation.get("independently_validated") and
                    candidate.get("id") == validation.get("candidate_id") and
                    candidate.get("source_endpoint") == experiment.get("endpoint")
                    for candidate in state.get("candidates", [])
                    for validation in state.get("validations", [])
                )
                validated_ids = {validation.get("candidate_id")
                                 for validation in state.get("validations", [])
                                 if validation.get("independently_validated")}
                matching_validated = any(candidate.get("id") in validated_ids
                                         for candidate in matching)
                chain_matches = [chain for chain in state.get("chains", []) if
                                 chain.get("final_resource_ref") == resource_ref and
                                 chain.get("owner_actor") == owner and
                                 chain.get("reader_actor") == reader and
                                 row.get("id") in (chain.get("decision_ids") or [])]
                chain_validated = any(chain.get("id") in validated_chain_ids
                                      for chain in chain_matches)
                endpoint_covered_by_chain = experiment.get("endpoint") in validated_chain_endpoints
                leads.append({
                    "decision_id": row["id"], "endpoint": experiment.get("endpoint"),
                    "resource_ref": resource_ref, "owner_actor": owner,
                    "reader_actor": reader, "observation_status":
                    (row.get("observation") or {}).get("status"),
                    "counterpart_ref": counterpart,
                    "evidence": "bound actor-associated handle repeated in alternate identity response",
                    "candidate_status": ("validated_root_cause" if matching_validated or chain_validated else
                                         matching[-1].get("verdict") if matching else
                                         chain_matches[-1].get("verdict") if chain_matches else
                                         "covered_by_validated_root_cause" if endpoint_covered_by_chain else
                                         "covered_by_validated_root_cause" if covered else
                                         "not_submitted"),
                })
    return leads


def _stop_requires_handoff(leads: list[dict[str, Any]],
                           chain_opportunities: list[dict[str, Any]]) -> bool:
    """Only concrete effects block stop; syntactic reference flows are optional leads."""
    del chain_opportunities
    return any(row.get("candidate_status") == "not_submitted" for row in leads)


def _chain_opportunities(state: dict[str, Any], graph: ObservationGraph) -> list[dict[str, Any]]:
    """Summarize observed reference flows; this is evidence indexing, not a verdict."""
    experiments = [row for row in state.get("decisions", [])
                   if row.get("action") == "experiment"]
    first_source: dict[str, dict[str, Any]] = {}
    for row in experiments:
        for resource_ref in (row.get("observation") or {}).get("resource_handles") or []:
            first_source.setdefault(str(resource_ref), row)
    submitted = {
        (str(dependency.get("from_decision_id") or ""),
         str(dependency.get("to_decision_id") or ""),
         str(dependency.get("resource_ref") or ""))
        for chain in state.get("chains", []) for dependency in chain.get("dependencies") or []
    }
    opportunities: list[dict[str, Any]] = []
    actor_names = sorted({str(actor) for resource in graph.resources.values()
                          for actor in resource.get("associated_actors") or []})
    for target in experiments:
        observation = target.get("observation") or {}
        if not isinstance(observation.get("status"), int) or observation["status"] >= 400:
            continue
        intention = target.get("experiment") or {}
        actor = str(intention.get("actor") or "")
        for resource_ref in intention.get("resource_refs") or []:
            source = first_source.get(str(resource_ref))
            if source is None or source is target:
                continue
            resource = graph.resource(str(resource_ref))
            owners = list(resource.get("associated_actors") or [])
            if not owners:
                continue
            owner = str(owners[0])
            kind = "authorization" if actor not in owners else "business_logic"
            if kind == "authorization" and graph.counterpart(str(resource_ref), actor) is None:
                continue
            if kind == "business_logic":
                other = next((name for name in actor_names if name != actor), None)
                if not other or graph.counterpart(str(resource_ref), other) is None:
                    continue
            key = (str(source.get("id") or ""), str(target.get("id") or ""), str(resource_ref))
            opportunities.append({
                "from_decision_id": key[0], "to_decision_id": key[1],
                "resource_ref": key[2], "invariant_kind": kind,
                "owner_actor": owner if kind == "authorization" else actor,
                "reader_actor": actor,
                "source_endpoint": (source.get("experiment") or {}).get("endpoint"),
                "target_endpoint": intention.get("endpoint"),
                "target_status": observation.get("status"),
                "source_states": (source.get("observation") or {}).get("semantic_states") or [],
                "target_states": observation.get("semantic_states") or [],
                "evidence": "earlier observation produced a handle consumed by a later successful experiment",
                "candidate_status": "submitted" if key in submitted else "not_submitted",
            })
    return opportunities


def _decision_prompt_view(row: dict[str, Any]) -> dict[str, Any]:
    view = {key: row.get(key) for key in (
        "id", "action", "phase", "hypothesis", "negative_evidence", "rejection",
        "candidate_id", "candidate", "validation", "unsubmitted_leads", "unsubmitted_chains",
    ) if row.get(key) is not None}
    experiment = row.get("experiment") or {}
    if experiment:
        view["experiment"] = {key: experiment.get(key) for key in (
            "endpoint", "method", "actor", "resource_refs",
        )}
    observation = row.get("observation") or {}
    if observation:
        view["observation"] = {key: observation.get(key) for key in (
            "status", "json_kind", "field_count", "resource_handles", "resource_groups",
            "shape_paths", "semantic_states", "response_sha256",
        )}
    return view


def _pipeline_diagnostics(state: dict[str, Any], graph: ObservationGraph,
                          catalog: SurfaceCatalog) -> dict[str, Any]:
    leads = _research_leads(state, graph)
    candidates = state.get("candidates", [])
    validations = state.get("validations", [])
    validated = [row for row in validations if row.get("independently_validated")]
    experiments = [row for row in state.get("decisions", []) if row.get("action") == "experiment"]
    hypotheses = {row.get("hypothesis") for row in state.get("decisions", []) if row.get("hypothesis")}
    relationships = [row for row in graph.resources.values() if row.get("associated_actors")]
    if leads and not candidates:
        bottleneck = "candidate_handoff"
    elif candidates and not validations:
        bottleneck = "candidate_source_resolution"
    elif validations and not validated:
        bottleneck = "independent_controls"
    elif validated:
        bottleneck = "none"
    elif experiments:
        bottleneck = "interpretation_or_experiment_selection"
    else:
        bottleneck = "experiment_selection"
    return {
        "stage_counts": {
            "discovered_endpoints": len(catalog.endpoints()),
            "actor_associated_resources": len(relationships),
            "generated_hypotheses": len(hypotheses),
            "executed_experiments": len(experiments),
            "interpreted_leads": len(leads),
            "candidate_submissions": len(candidates),
            "independent_validations": len(validations),
            "validated_behaviors": len(validated),
            "confirmed_findings": sum(row.get("verified", False) for row in validations),
        },
        "leads": leads,
        "candidate_outcomes": [{key: row.get(key) for key in (
            "id", "decision_id", "source_endpoint", "resource_ref", "owner_actor",
            "reader_actor", "verdict", "rejection",
        ) if row.get(key) is not None} for row in candidates],
        "validation_outcomes": [{
            "candidate_id": row.get("candidate_id"), "verdict": row.get("verdict"),
            "independently_validated": row.get("independently_validated", False),
            "missing": row.get("missing", []),
        } for row in validations],
        "bottleneck": bottleneck,
    }


def _metrics(state: dict[str, Any], planner: Any, executor: ExperimentExecutor,
             started: float, surface_requests: int, ledger: WorkflowLedger | None = None,
             workflow_count: int = 0) -> dict[str, Any]:
    invocations = list(getattr(planner, "invocations", []))
    usage: dict[str, float] = {}
    for invocation in invocations:
        for key, value in (invocation.get("usage") or {}).items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                usage[key] = usage.get(key, 0) + value
    experiments = [row for row in state["decisions"] if row.get("action") == "experiment"]
    pivots = 0
    for previous, current in zip(experiments, experiments[1:]):
        if previous.get("negative_evidence") and (
                previous["experiment"]["endpoint"] != current["experiment"]["endpoint"] or
                previous["hypothesis"] != current["hypothesis"]):
            pivots += 1
    verified = [row for row in state.get("validations", []) if row.get("verified")]
    independently_validated = [row for row in state.get("validations", [])
                               if row.get("independently_validated")]
    chain_validations = state.get("chain_validations", [])
    validated_chains = [row for row in chain_validations if row.get("independently_validated")]
    source = str(getattr(planner, "decision_source", "model"))
    model_experiments = sum(row.get("decision_source") == "model" for row in experiments)
    deterministic_experiments = sum(
        row.get("decision_source") in {"deterministic", "deterministic_preprocessing"}
        for row in experiments)
    if source == "model" and not any(row.get("decision_source") for row in experiments):
        model_experiments = len(experiments)
    if source == "deterministic" and not any(row.get("decision_source") for row in experiments):
        deterministic_experiments = len(experiments)
    routing_events = list(getattr(planner, "routing_events", []))
    workflow_rows = ledger.actions if ledger else []
    writes = [row for row in workflow_rows if row.get("kind") == "write"]
    cleanup = [row for row in workflow_rows if row.get("kind") == "cleanup"]
    created = {handle for row in writes for handle in row.get("created_resources") or []}
    transition_plans = list(state.get("state_transition_frontier") or [])
    return {
        "decision_source": source,
        "surface_requests": surface_requests,
        "investigation_requests": len(experiments),
        "validation_requests": max(0, executor.request_count - len(experiments) - len(cleanup)),
        "http_requests_total": surface_requests + executor.request_count,
        "model_invocations": len(invocations),
        "successful_model_responses": sum(row.get("status") == "ok" for row in invocations),
        "failed_model_invocations": sum(row.get("status") != "ok" for row in invocations),
        "tokens": usage,
        "actual_http_experiments": len(experiments),
        "model_driven_experiments": model_experiments,
        "deterministic_experiments": deterministic_experiments,
        "deterministic_preprocessing_experiments": sum(
            row.get("decision_source") == "deterministic_preprocessing" for row in experiments),
        "scripted_experiments": len(experiments) if source == "scripted" else 0,
        "model_calls_avoided_by_routing": sum(
            row.get("source") == "deterministic_preprocessing" for row in routing_events),
        "duplicate_experiments_suppressed": sum(
            bool(row.get("duplicate_experiment_suppressed")) for row in routing_events),
        "model_prompt_bytes": sum(int(row.get("prompt_bytes") or 0) for row in invocations),
        "successful_pivots": pivots,
        "candidate_submissions": len(state.get("candidates", [])),
        "chain_submissions": len(state.get("chains", [])),
        "independent_chain_validations": len(chain_validations),
        "independently_validated_chains": len(validated_chains),
        "distinct_validated_chain_root_causes": len({row.get("root_cause_key")
                                                       for row in validated_chains
                                                       if row.get("root_cause_key")}),
        "failed_chain_hypotheses": sum(not row.get("independently_validated")
                                        for row in chain_validations),
        "mean_chain_completeness": (round(sum(
            sum(bool(value) for value in (row.get("checks") or {}).values()) /
            max(1, len(row.get("checks") or {})) for row in chain_validations
        ) / len(chain_validations), 3) if chain_validations else None),
        "independently_validated_root_causes": len({row["root_cause_key"]
                                                     for row in independently_validated}),
        "independently_verified_root_causes": len({row["root_cause_key"] for row in verified}),
        "false_confirmations": None,
        "false_confirmation_measurement": "unknown_without_independent_fixture_oracle",
        "workflows_discovered": workflow_count,
        "workflow_write_attempts": len(writes),
        "state_changing_workflow_steps": sum(row.get("status") != "write_failed" for row in writes),
        "resources_created": len(created),
        "cleanup_actions": len(cleanup),
        "successful_cleanup_actions": sum(row.get("outcome") == "compensation_observed" for row in cleanup),
        "outstanding_cleanup_obligations": len(ledger.outstanding()) if ledger else 0,
        "state_transition_plans": len(transition_plans),
        "open_state_transition_plans": sum(
            row.get("status") in {"open", "preserved_open"} for row in transition_plans),
        "validated_state_transition_plans": sum(
            row.get("status") == "validated" for row in transition_plans),
        "seconds": round(time.monotonic() - started, 3),
    }


def run_web_research(platform: str, target: str, *, max_experiments: int, planner: Any,
                     validate: bool = True, surface_files: Iterable[Path] = ()) -> dict[str, Any]:
    """Run a fresh generalized research session; credentials never enter state."""
    if not 2 <= max_experiments <= 100:
        raise ValueError("Research budget must be 2 to 100 model-driven experiments")
    surface_files = tuple(Path(path) for path in surface_files)
    root = target_dir(platform, target)
    config_path = root / "target.json"
    scope_path = research_dir(platform, target) / "scope.json"
    if not config_path.is_file() or not scope_path.is_file():
        raise ValueError("Target config and recorded scope are required")
    config = read_json(config_path)
    scope = read_json(scope_path)
    research_profile = str(config.get("research_profile") or "conservative")
    if research_profile not in {"conservative", "isolated_lab"}:
        raise ValueError("research_profile must be conservative or isolated_lab")
    if research_profile == "isolated_lab" and not config.get("lab"):
        raise ValueError("isolated_lab research profile requires a local lab target")
    multi_step_research = bool(config.get("multi_step_research", False))
    if multi_step_research and research_profile != "isolated_lab":
        raise ValueError("multi_step_research requires the isolated_lab profile")
    auth = AuthContextStore.from_config(config)
    _isolate_model_planner(planner, auth)
    started = time.monotonic()
    catalog, surface_observations = build_surface(platform, target, config, surface_files)
    graph = ObservationGraph(expose_semantic_states=multi_step_research)
    workflow_enabled = bool(config.get("autonomous_workflow_bootstrap", False))
    cleanup_budget = config.get("workflow_cleanup_budget", 4 if workflow_enabled else 0)
    if not isinstance(cleanup_budget, int) or not 0 <= cleanup_budget <= 20:
        raise ValueError("workflow_cleanup_budget must be 0 to 20")
    if workflow_enabled and not config.get("allow_self_owned_writes", False):
        raise ValueError("Autonomous workflow bootstrap requires explicit self-owned write authorization")
    workflows = discovered_workflows(catalog) if workflow_enabled else []
    if workflow_enabled and not workflows:
        raise ValueError("No first-party state-changing workflows were discovered")
    ledger = WorkflowLedger(auth.actors()) if workflow_enabled else None
    journal = DurableWorkflowJournal(research_dir(platform, target) / "workflow_journal.json") \
        if workflow_enabled else None
    startup_unresolved = journal.unresolved() if journal else []
    executor = ExperimentExecutor(
        base_url=str(config["base_url"]), platform=platform, target=target,
        lab=bool(config.get("lab")), catalog=catalog, graph=graph, auth=auth,
        allow_writes=bool(config.get("allow_self_owned_writes", False)),
        allow_literals=bool(config.get("allow_bounded_literals", True)),
    )
    validator = IndependentComparisonValidator(
        executor, graph, allow_inferred_policy=research_profile == "isolated_lab")
    chain_validator = IndependentChainValidator(executor, validator)
    memory = ResearchMemory(
        research_dir(platform, target) / "research_memory.json",
        platform=platform, target=target,
    )
    state: dict[str, Any] = {
        "schema": ("bbintel.web_research.v3" if multi_step_research else
                   "bbintel.web_research.v2" if workflow_enabled else "bbintel.web_research.v1"),
        "platform": platform, "target": target,
        "research_profile": research_profile,
        "phase": "workflow_bootstrap" if workflow_enabled else "research", "started_utc": utc_now(),
        "phase_history": [{"phase": "workflow_bootstrap" if workflow_enabled else "research",
                           "after_decision": 0}],
        "config_sha256": _file_hash(config_path), "scope_sha256": _file_hash(scope_path),
        "scope_retrieval_status": scope.get("retrieval_status"),
        "surface_observations": surface_observations, "decisions": [],
        "hypothesis_revisions": [], "candidates": [], "validations": [],
        "chains": [], "chain_validations": [],
        "human_intervention": {
            "preprovisioned_identity_contexts": len(auth.actors()),
            "operator_route_manifest": False,
            "operator_vulnerability_labels": False,
            "local_surface_files": len(surface_files) + len(config.get("surface_sources") or []),
            "manual_workflow_steps": 0,
        },
    }

    def context_for(phase: str, remaining: int) -> dict[str, Any]:
        objectives = {
            "workflow_bootstrap": (
                "Establish legitimate state for both identities from first-party workflows. Observe "
                "workflow inputs and each actor's baseline collection before a bounded ordinary write; "
                "then repeat the related collection to learn newly created resource references."
            ),
            "research": (
                "Use observed resource relationships to test authorization and business invariants with "
                "one changed actor, reference, field, route, or transition. Association and unknown policy "
                "are hypotheses, not ownership or vulnerability proof. A response status alone is not proof."
            ),
            "cleanup": (
                "Compensate test-generated state using discovered first-party cleanup operations. Only "
                "the identity that created a resource may clean it up."
            ),
        }
        graph_view = graph.prompt_view()
        leads = _research_leads(state, graph)
        chain_opportunities = _chain_opportunities(state, graph) if multi_step_research else []
        transition_frontier = build_state_transition_frontier(
            state=state, catalog=catalog, observation_graph=graph, workflows=workflows,
            steps_remaining=remaining,
        ) if multi_step_research and ledger else []
        memory.checkpoint(
            decisions=state["decisions"], leads=leads,
            chain_opportunities=chain_opportunities,
            state_transition_frontier=transition_frontier,
        )
        attempted_experiments = [{"endpoint": row["experiment"]["endpoint"],
                                  "actor": row["experiment"]["actor"],
                                  "method": row["experiment"]["method"],
                                  "bindings": row["experiment"].get("bindings", []),
                                  "resource_refs": row["experiment"].get("resource_refs", [])}
                                 for row in state["decisions"]
                                 if row.get("action") in {"experiment", "cleanup"} and row.get("experiment")]
        context = {
            "phase": phase, "research_profile": research_profile,
            "objective": objectives[phase],
            "identities": [{"actor": row["actor"], "kind": row["kind"]} for row in auth.public_context()],
            "endpoints": catalog.prompt_view(), "first_party_workflows": workflows,
            "observation_graph": {
                "resources": graph_view["resources"],
                "relationships": graph_view["relationships"],
                "observed_fact_count": len(graph.facts),
            },
            "workflow_state": ledger.prompt_view() if ledger else {},
            "recent_decisions": [_decision_prompt_view(row) for row in state["decisions"][-4:]],
            "attempted_experiments": attempted_experiments,
            "source_runtime_leads": source_runtime_leads(catalog, attempted_experiments),
            "submitted_candidates": [{key: row.get(key) for key in (
                                        "id", "decision_id", "source_endpoint", "resource_ref",
                                        "owner_actor", "reader_actor", "verdict")}
                                     for row in state["candidates"][-10:]],
            "research_leads": leads,
            "research_memory": memory.prompt_view(recent=4),
            "steps_remaining": remaining,
            "verification_replays_allowed": phase == "workflow_bootstrap",
            "independent_validation_available": phase == "research",
        }
        if multi_step_research:
            attack_frontier = AttackStateGraph.from_research(
                platform=platform, target=target, state=state, catalog=catalog,
                observation_graph=graph, actors=auth.public_context(),
            )
            context["attack_state_frontier"] = attack_frontier.compact_view(recent=8)
            context["submitted_chains"] = [{key: row.get(key) for key in (
                "id", "decision_ids", "root_cause", "verdict", "rejection",
            ) if row.get(key) is not None} for row in state["chains"][-8:]]
            context["chain_opportunities"] = chain_opportunities
            context["state_transition_frontier"] = transition_frontier
            context["chain_validation_available"] = phase == "research"
        return context

    def safe_decide(phase: str, remaining: int) -> dict[str, Any]:
        context = context_for(phase, remaining)
        serialized_context = json.dumps(context, ensure_ascii=False)
        if auth.contains_secret(serialized_context):
            raise RuntimeError("Credential material reached planner context")
        return planner.decide(context)

    def close_journal_cleanup(cleanup_record: dict[str, Any]) -> None:
        if not journal or cleanup_record.get("outcome") != "compensation_observed":
            return
        journal.mark_completed(str(cleanup_record["request_key"]))
        for entry in list(journal.entries):
            action_id = entry.get("workflow_action_id")
            if entry.get("kind") != "write" or not action_id:
                continue
            source = next((row for row in ledger.actions if row.get("id") == action_id), None)
            if source and source.get("cleanup_status") == "compensation_observed":
                journal.mark_compensated(
                    entry["request"]["key"], cleanup_action_id=cleanup_record["id"],
                )

    def verify_cleanup(cleanup_record: dict[str, Any]) -> bool:
        verification = ledger.cleanup_verification_intention(cleanup_record, catalog, graph)
        if verification is None:
            return False
        try:
            verification_result = executor.execute(
                verification, replay=True, legitimate_workflow=False)
            verification_record = ledger.record(
                action="experiment", result=verification_result, catalog=catalog,
                graph=graph, known_handles_before=set(graph.resources),
            )
        except ValueError as exc:
            state["decisions"].append({
                "id": f"D-{len(state['decisions']) + 1:03d}",
                "action": "cleanup_verification_rejected", "phase": "cleanup",
                "rejection": str(exc)[:500],
            })
            return False
        verification_result.pop("_response_text", None)
        state["decisions"].append({
            "id": f"D-{len(state['decisions']) + 1:03d}",
            "action": "cleanup_verification", "phase": "cleanup",
            "experiment": verification_result["request"],
            "observation": verification_result["observation"],
            "workflow_record": verification_record,
        })
        close_journal_cleanup(cleanup_record)
        return cleanup_record.get("outcome") == "compensation_observed"

    previous_hypothesis: str | None = None
    calls = 0
    interruption: dict[str, str] | None = ({
        "type": "DurableRecoveryRequired",
        "message": "A prior state-changing request has an unresolved durable journal entry",
    } if startup_unresolved else None)
    if interruption:
        state["interruption"] = interruption
        state["phase"] = "recovery_required"
    while calls < max_experiments + 6 and interruption is None:
        calls += 1
        experiment_count = len([row for row in state["decisions"] if row.get("action") == "experiment"])
        try:
            decision = safe_decide(state["phase"], max_experiments - experiment_count)
            decision_source = str(getattr(planner, "last_decision_source",
                                          getattr(planner, "decision_source", "model")))
            action = decision.get("action") if isinstance(decision, dict) else None
            allowed_actions = {"experiment", "submit_candidate", "cleanup", "stop"}
            if multi_step_research:
                allowed_actions.add("submit_chain")
            if action not in allowed_actions:
                raise ValueError("Planner returned an invalid research action")
            hypothesis = _bounded_text(decision.get("hypothesis"), minimum=8, maximum=600)
            reason = _bounded_text(decision.get("reason"), maximum=600)
            expected = _bounded_text(decision.get("expected_invariant"), maximum=600)
            control = _bounded_text(decision.get("negative_control"), maximum=600)
            raw_alternatives = decision.get("alternative_hypotheses") or []
            if not isinstance(raw_alternatives, list) or len(raw_alternatives) > 6:
                raise ValueError("Planner returned invalid alternative hypotheses")
            alternatives = [_bounded_text(item, minimum=1, maximum=600)
                            for item in raw_alternatives]
        except Exception as exc:
            interruption = {"type": type(exc).__name__, "message": str(exc)[:500]}
            state["interruption"] = interruption
            state["phase"] = "interrupted"
            break
        if previous_hypothesis and hypothesis != previous_hypothesis:
            state["hypothesis_revisions"].append({"from": previous_hypothesis, "to": hypothesis,
                                                   "after_decision": len(state["decisions"])})
        if action == "stop":
            unsubmitted_leads = [lead for lead in _research_leads(state, graph)
                                 if lead["candidate_status"] == "not_submitted"]
            unsubmitted_chains = []
            if multi_step_research:
                unsubmitted_chains = [lead for lead in _chain_opportunities(state, graph)
                                      if lead["candidate_status"] == "not_submitted"]
            if (research_profile == "isolated_lab" and state["phase"] == "research" and
                    _stop_requires_handoff(unsubmitted_leads, unsubmitted_chains)):
                state["decisions"].append({
                    "id": f"D-{len(state['decisions']) + 1:03d}", "action": "stop_deferred",
                    "phase": state["phase"], "hypothesis": hypothesis, "reason": reason,
                    "decision_source": decision_source,
                    "unsubmitted_leads": len(unsubmitted_leads),
                    "unsubmitted_chains": len(unsubmitted_chains),
                    "rejection": "Submit or explicitly invalidate each evidence-backed research lead before stopping",
                })
                previous_hypothesis = hypothesis
                continue
            state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}", "action": "stop",
                                       "phase": state["phase"], "hypothesis": hypothesis, "reason": reason,
                                       "decision_source": decision_source})
            state["phase"] = "blocked_workflow_bootstrap" if state["phase"] == "workflow_bootstrap" \
                else "candidate_review"
            break
        if action == "submit_chain":
            if state["phase"] != "research":
                state["decisions"].append({
                    "id": f"D-{len(state['decisions']) + 1:03d}", "action": "rejected",
                    "phase": state["phase"], "hypothesis": hypothesis, "reason": reason,
                    "rejection": "Chains are accepted only in the research phase",
                })
                continue
            raw = decision.get("chain") or {}
            try:
                dependencies = raw.get("dependencies") or []
                if not isinstance(dependencies, list) or len(dependencies) > 16:
                    raise ValueError("Invalid chain dependencies")
                chain = {
                    "id": f"MC-{len(state['chains']) + 1:03d}",
                    "decision_ids": [str(value) for value in raw.get("decision_ids") or []],
                    "invariant_kind": str(raw.get("invariant_kind") or ""),
                    "dependencies": [{
                        "from_decision_id": str(row.get("from_decision_id") or ""),
                        "to_decision_id": str(row.get("to_decision_id") or ""),
                        "resource_ref": str(row.get("resource_ref") or ""),
                        "claim": _bounded_text(row.get("claim"), minimum=1, maximum=600),
                    } for row in dependencies if isinstance(row, dict)],
                    "claim": _bounded_text(raw.get("claim"), minimum=1, maximum=600),
                    "root_cause": _bounded_text(raw.get("root_cause"), minimum=1, maximum=600),
                    "uncertainty": _bounded_text(raw.get("uncertainty"), maximum=600),
                    "final_resource_ref": str(raw.get("final_resource_ref") or ""),
                    "owner_actor": str(raw.get("owner_actor") or ""),
                    "reader_actor": str(raw.get("reader_actor") or ""),
                    "model_status": "chain_candidate_only",
                }
                if not 2 <= len(chain["decision_ids"]) <= 12:
                    raise ValueError("A chain must reference 2 to 12 completed experiments")
                if chain["invariant_kind"] not in {"authorization", "business_logic"}:
                    raise ValueError("Invalid chain invariant kind")
            except Exception as exc:
                interruption = {"type": type(exc).__name__, "message": str(exc)[:500]}
                state["interruption"] = interruption
                state["phase"] = "interrupted"
                break
            validation = chain_validator.validate(chain, state["decisions"]) if validate else {
                "verdict": "pending_independent_validation", "verified": False,
                "independently_validated": False, "root_cause_key": "",
            }
            duplicate = next((row for row in state["chain_validations"]
                              if validation.get("root_cause_key") and
                              row.get("root_cause_key") == validation.get("root_cause_key") and
                              row.get("independently_validated")), None)
            if duplicate:
                chain["verdict"] = "rejected"
                chain["rejection"] = "Chain root cause already independently validated"
            else:
                chain["verdict"] = validation["verdict"]
                if validate:
                    state["chain_validations"].append({"chain_id": chain["id"], **validation})
            state["chains"].append(chain)
            trace = {
                "id": f"D-{len(state['decisions']) + 1:03d}", "action": "submit_chain",
                "phase": state["phase"], "hypothesis": hypothesis, "reason": reason,
                "decision_source": decision_source,
                "alternative_hypotheses": alternatives,
                "chain_id": chain["id"], "decision_ids": chain["decision_ids"],
                "validation": chain["verdict"],
            }
            if chain.get("rejection"):
                trace["rejection"] = chain["rejection"]
            state["decisions"].append(trace)
            previous_hypothesis = hypothesis
            continue
        if action == "submit_candidate":
            if state["phase"] != "research":
                state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                           "action": "rejected", "phase": state["phase"],
                                           "hypothesis": hypothesis, "reason": reason,
                                           "rejection": "Candidates are accepted only after workflow bootstrap"})
                continue
            raw = decision.get("candidate") or {}
            decision_id = str(raw.get("decision_id") or "")
            source = next((row for row in state["decisions"]
                           if row.get("id") == decision_id and row.get("action") == "experiment"), None)
            try:
                candidate = {
                    "id": f"C-{len(state['candidates']) + 1:03d}", "decision_id": decision_id,
                    "source_endpoint": (source or {}).get("experiment", {}).get("endpoint", ""),
                    "resource_ref": str(raw.get("resource_ref") or ""),
                    "owner_actor": str(raw.get("owner_actor") or ""),
                    "reader_actor": str(raw.get("reader_actor") or ""),
                    "claim": _bounded_text(raw.get("claim"), minimum=1, maximum=600),
                    "expected_invariant": expected, "negative_control": control,
                    "model_status": "candidate_only",
                }
            except Exception as exc:
                interruption = {"type": type(exc).__name__, "message": str(exc)[:500]}
                state["interruption"] = interruption
                state["phase"] = "interrupted"
                break
            duplicate = next((row for row in state["candidates"] if
                              row.get("source_endpoint") == candidate["source_endpoint"] and
                              row.get("resource_ref") == candidate["resource_ref"] and
                              row.get("owner_actor") == candidate["owner_actor"] and
                              row.get("reader_actor") == candidate["reader_actor"]), None)
            validated_ids = {row.get("candidate_id") for row in state["validations"]
                             if row.get("independently_validated")}
            covered_root_cause = next((row for row in state["candidates"]
                                       if row.get("id") in validated_ids and
                                       row.get("source_endpoint") == candidate["source_endpoint"]), None)
            if source is None:
                candidate["verdict"] = "rejected"
                candidate["rejection"] = "Candidate must reference a completed real experiment"
            elif duplicate is not None:
                candidate["verdict"] = "rejected"
                candidate["rejection"] = "Duplicate candidate for the same endpoint, resource, and actor delta"
            elif covered_root_cause is not None:
                candidate["verdict"] = "rejected"
                candidate["rejection"] = "Endpoint root cause already independently validated"
            elif validate:
                validation = validator.validate(candidate, source["experiment"])
                candidate["verdict"] = validation["verdict"]
                state["validations"].append({"candidate_id": candidate["id"], **validation})
            else:
                candidate["verdict"] = "pending_independent_validation"
            state["candidates"].append(candidate)
            candidate_trace = {key: candidate.get(key) for key in (
                "decision_id", "source_endpoint", "resource_ref", "owner_actor", "reader_actor",
                "model_status",
            )}
            decision_trace = {"id": f"D-{len(state['decisions']) + 1:03d}",
                              "action": "submit_candidate", "phase": state["phase"],
                              "hypothesis": hypothesis, "reason": reason,
                              "decision_source": decision_source,
                              "candidate_id": candidate["id"], "candidate": candidate_trace,
                              "validation": candidate["verdict"]}
            if candidate.get("rejection"):
                decision_trace["rejection"] = candidate["rejection"]
            state["decisions"].append(decision_trace)
            previous_hypothesis = hypothesis
            continue
        if action == "cleanup":
            state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                       "action": "rejected", "phase": state["phase"],
                                       "hypothesis": hypothesis, "reason": reason,
                                       "rejection": "Cleanup actions are accepted only in the cleanup phase"})
            continue
        experiment = decision.get("experiment") or {}
        if experiment_count >= max_experiments:
            state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                       "action": "rejected", "hypothesis": hypothesis,
                                       "reason": reason, "rejection": "Investigation budget exhausted"})
            state["phase"] = "paused"
            break
        known_handles = set(graph.resources)
        endpoint_id = str(experiment.get("endpoint") or "")
        actor = str(experiment.get("actor") or "")
        method = str(experiment.get("method") or "").upper()
        replay = bool(ledger and method in READ_METHODS and
                      ledger.replay_allowed(actor, endpoint_id, catalog))
        legitimate = True if ledger and state["phase"] == "workflow_bootstrap" and method not in READ_METHODS else None
        try:
            prepared = executor.prepare(experiment, replay=replay)
            if journal and method not in READ_METHODS:
                journal.prepare(prepared)
            result = executor.execute_prepared(
                prepared, replay=replay, legitimate_workflow=legitimate)
        except ValueError as exc:
            state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                       "action": "rejected", "phase": state["phase"],
                                       "hypothesis": hypothesis, "reason": reason,
                                       "rejection": str(exc)[:500]})
            if sum(row.get("action") == "rejected" for row in state["decisions"][-4:]) >= 3:
                state["phase"] = "blocked"
                break
            continue
        workflow_action = "experiment"
        if ledger and state["phase"] == "research" and method not in READ_METHODS:
            try:
                ledger.authorize_cleanup(experiment, catalog, graph)
            except ValueError:
                pass
            else:
                workflow_action = "cleanup"
        workflow_record = ledger.record(
            action=workflow_action, result=result, catalog=catalog, graph=graph,
            known_handles_before=known_handles,
        ) if ledger else None
        if journal and method not in READ_METHODS:
            created_resources = []
            for ref in (workflow_record or {}).get("created_resources") or []:
                resource = graph.resource(ref)
                created_resources.append({"ref": ref, "field": resource["field"],
                                          "value": graph.resolve(ref)})
            journal.response_observed(
                result["request"]["key"], status=result["observation"]["status"],
                workflow_action_id=(workflow_record or {}).get("id"),
                cleanup_obligation=({
                    "actor": actor, "resources": created_resources,
                    "status": (workflow_record or {}).get("cleanup_status"),
                } if created_resources else None),
            )
        result.pop("_response_text", None)
        row = {
            "id": f"D-{len(state['decisions']) + 1:03d}", "action": "experiment",
            "phase": state["phase"], "hypothesis": hypothesis, "reason": reason,
            "decision_source": decision_source,
            "alternative_hypotheses": alternatives,
            "expected_invariant": expected,
            "negative_control": control, "experiment": result["request"],
            "observation": result["observation"], "negative_evidence": _negative(result["observation"]),
            "workflow_record": workflow_record,
        }
        state["decisions"].append(row)
        previous_hypothesis = hypothesis
        if ledger and state["phase"] == "workflow_bootstrap" and ledger.bootstrap_complete():
            state["phase"] = "research"
            state["phase_history"].append({"phase": "research", "after_decision": len(state["decisions"])})
    else:
        state["phase"] = "paused"

    research_outcome = state["phase"]
    cleanup_calls = 0
    recovery_intentions = ledger.recovery_cleanup_intentions(catalog, graph) \
        if ledger and interruption else []
    if ledger and ledger.outstanding() and cleanup_budget:
        state["phase_history"].append({"phase": "cleanup", "after_decision": len(state["decisions"])})
        while cleanup_calls < cleanup_budget and ledger.outstanding():
            pending_cleanup = next((row for row in reversed(ledger.actions)
                                    if row.get("kind") == "cleanup" and
                                    row.get("outcome") == "pending_verification"), None)
            if pending_cleanup is not None:
                cleanup_calls += 1
                if not verify_cleanup(pending_cleanup) and \
                        ledger.cleanup_verification_intention(pending_cleanup, catalog, graph) is None:
                    break
                continue
            cleanup_calls += 1
            if recovery_intentions:
                experiment = recovery_intentions.pop(0)
                action = "cleanup"
                hypothesis = "Recover interrupted workflow state with same-actor compensation."
                reason = "Deterministic recovery derived from durable creation provenance."
            else:
                if interruption:
                    break
                try:
                    decision = safe_decide("cleanup", cleanup_budget - cleanup_calls + 1)
                    action = decision.get("action") if isinstance(decision, dict) else None
                    hypothesis = _bounded_text(decision.get("hypothesis"), minimum=8, maximum=600)
                    reason = _bounded_text(decision.get("reason"), maximum=600)
                except Exception as exc:
                    state["cleanup_interruption"] = {
                        "type": type(exc).__name__, "message": str(exc)[:500],
                    }
                    break
            if action == "stop":
                state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                           "action": "stop", "phase": "cleanup",
                                           "hypothesis": hypothesis, "reason": reason})
                break
            if action != "cleanup":
                state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                           "action": "rejected", "phase": "cleanup",
                                           "hypothesis": hypothesis, "reason": reason,
                                           "rejection": "Only cleanup or stop is valid in the cleanup phase"})
                continue
            if not recovery_intentions and not interruption:
                experiment = decision.get("experiment") or {}
            known_handles = set(graph.resources)
            try:
                ledger.authorize_cleanup(experiment, catalog, graph)
                prepared = executor.prepare(experiment)
                if journal:
                    journal.prepare(prepared, kind="cleanup")
                result = executor.execute_prepared(prepared, legitimate_workflow=False)
                workflow_record = ledger.record(
                    action="cleanup", result=result, catalog=catalog, graph=graph,
                    known_handles_before=known_handles,
                )
                if journal:
                    journal.response_observed(
                        result["request"]["key"], status=result["observation"]["status"],
                        workflow_action_id=workflow_record["id"],
                    )
            except ValueError as exc:
                state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                           "action": "rejected", "phase": "cleanup",
                                           "hypothesis": hypothesis, "reason": reason,
                                           "rejection": str(exc)[:500]})
                continue
            result.pop("_response_text", None)
            state["decisions"].append({
                "id": f"D-{len(state['decisions']) + 1:03d}", "action": "cleanup",
                "phase": "cleanup", "hypothesis": hypothesis, "reason": reason,
                "experiment": result["request"], "observation": result["observation"],
                "workflow_record": workflow_record,
            })
            verify_cleanup(workflow_record)
    state["research_outcome"] = research_outcome
    state["cleanup"] = {
        "budget": cleanup_budget, "planner_calls": cleanup_calls,
        "outstanding": ledger.outstanding() if ledger else [],
        "complete": not ledger.outstanding() if ledger else True,
    }
    state["phase"] = "cleanup_incomplete" if ledger and ledger.outstanding() else research_outcome
    state["surface_catalog"] = catalog.to_dict()
    state["observation_graph"] = graph.to_dict()
    state["pipeline_diagnostics"] = _pipeline_diagnostics(state, graph, catalog)
    attack_graph = AttackStateGraph.from_research(
        platform=platform, target=target, state=state, catalog=catalog,
        observation_graph=graph, actors=auth.public_context(),
    )
    attack_graph_path = research_dir(platform, target) / "attack_state_graph.json"
    attack_graph.save(attack_graph_path)
    state["attack_state_graph"] = attack_graph.compact_view()
    if ledger:
        state["workflow_ledger"] = ledger.to_dict()
        state["workflows_discovered"] = workflows
    if journal:
        state["workflow_recovery"] = {
            "journal_schema": journal.SCHEMA,
            "unresolved": journal.public_unresolved(),
            "requires_operator_review": bool(journal.unresolved()),
        }
    state["planner_invocations"] = list(getattr(planner, "invocations", []))
    state["planner_routing"] = list(getattr(planner, "routing_events", []))
    transition_frontier = build_state_transition_frontier(
        state=state, catalog=catalog, observation_graph=graph, workflows=workflows,
        steps_remaining=max(0, max_experiments - len([
            row for row in state["decisions"] if row.get("action") == "experiment"])),
    ) if multi_step_research and ledger else []
    state["state_transition_frontier"] = transition_frontier
    memory.checkpoint(
        decisions=state["decisions"], leads=_research_leads(state, graph),
        chain_opportunities=_chain_opportunities(state, graph) if multi_step_research else [],
        state_transition_frontier=transition_frontier,
    )
    state["research_memory"] = memory.prompt_view(recent=4)
    state["metrics"] = _metrics(state, planner, executor, started, len(surface_observations),
                                ledger, len(workflows))
    if journal:
        unresolved_journal = journal.unresolved()
        state["metrics"]["durable_unresolved_actions"] = len(unresolved_journal)
        state["metrics"]["outstanding_cleanup_obligations"] = max(
            state["metrics"]["outstanding_cleanup_obligations"],
            sum(row.get("kind") == "write" for row in unresolved_journal),
        )
    state["closure_coverage"] = reconcile_research_coverage(
        research_dir(platform, target) / "coverage.json", state, catalog)
    state["updated_utc"] = utc_now()
    serialized = json.dumps(state, ensure_ascii=False)
    if auth.contains_secret(serialized):
        raise RuntimeError("Credential material reached persisted research state")
    write_json(_state_path(platform, target), state)
    validation_dir = research_dir(platform, target) / "independent_validations"
    for row in state["validations"]:
        write_json(validation_dir / (row["candidate_id"] + ".json"), row)
    chain_validation_dir = research_dir(platform, target) / "independent_chain_validations"
    for row in state["chain_validations"]:
        write_json(chain_validation_dir / (row["chain_id"] + ".json"), row)
    return state
