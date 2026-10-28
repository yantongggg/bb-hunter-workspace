"""Generalized model-driven Web/API research over discovered local surfaces."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Iterable

from .auth_context import AuthContextStore
from .core import read_json, research_dir, target_dir, utc_now, write_json
from .experiment import ExperimentExecutor
from .generic_validation import IndependentComparisonValidator
from .observations import ObservationGraph
from .surface import SurfaceCatalog, discover_live, ingest_file, merge_catalogs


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
    return catalog, observations


def _bounded_text(value: Any, *, minimum: int = 0, maximum: int = 800) -> str:
    if not isinstance(value, str) or len(value) < minimum or len(value) > maximum:
        raise ValueError("Planner returned invalid bounded text")
    return value


def _negative(observation: dict[str, Any]) -> bool:
    return (observation.get("status", 999) >= 400 or observation.get("json_kind") == "non_json" or
            not observation.get("resource_handles"))


def _metrics(state: dict[str, Any], planner: Any, executor: ExperimentExecutor,
             started: float, surface_requests: int) -> dict[str, Any]:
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
    source = str(getattr(planner, "decision_source", "model"))
    return {
        "decision_source": source,
        "surface_requests": surface_requests,
        "investigation_requests": len(experiments),
        "validation_requests": max(0, executor.request_count - len(experiments)),
        "http_requests_total": surface_requests + executor.request_count,
        "model_invocations": len(invocations),
        "successful_model_responses": sum(row.get("status") == "ok" for row in invocations),
        "failed_model_invocations": sum(row.get("status") != "ok" for row in invocations),
        "tokens": usage,
        "actual_http_experiments": len(experiments),
        "model_driven_experiments": len(experiments) if source == "model" else 0,
        "deterministic_experiments": len(experiments) if source == "deterministic" else 0,
        "scripted_experiments": len(experiments) if source == "scripted" else 0,
        "successful_pivots": pivots,
        "candidate_submissions": len(state.get("candidates", [])),
        "independently_verified_root_causes": len({row["root_cause_key"] for row in verified}),
        "false_confirmations": 0,
        "seconds": round(time.monotonic() - started, 3),
    }


def run_web_research(platform: str, target: str, *, max_experiments: int, planner: Any,
                     validate: bool = True, surface_files: Iterable[Path] = ()) -> dict[str, Any]:
    """Run a fresh generalized research session; credentials never enter state."""
    if not 2 <= max_experiments <= 100:
        raise ValueError("Research budget must be 2 to 100 model-driven experiments")
    root = target_dir(platform, target)
    config_path = root / "target.json"
    scope_path = research_dir(platform, target) / "scope.json"
    if not config_path.is_file() or not scope_path.is_file():
        raise ValueError("Target config and recorded scope are required")
    config = read_json(config_path)
    scope = read_json(scope_path)
    auth = AuthContextStore.from_config(config)
    started = time.monotonic()
    catalog, surface_observations = build_surface(platform, target, config, surface_files)
    graph = ObservationGraph()
    executor = ExperimentExecutor(
        base_url=str(config["base_url"]), platform=platform, target=target,
        lab=bool(config.get("lab")), catalog=catalog, graph=graph, auth=auth,
        allow_writes=bool(config.get("allow_self_owned_writes", False)),
        allow_literals=bool(config.get("allow_bounded_literals", True)),
    )
    validator = IndependentComparisonValidator(executor, graph)
    state: dict[str, Any] = {
        "schema": "bbintel.web_research.v1", "platform": platform, "target": target,
        "phase": "research", "started_utc": utc_now(),
        "config_sha256": _file_hash(config_path), "scope_sha256": _file_hash(scope_path),
        "scope_retrieval_status": scope.get("retrieval_status"),
        "surface_observations": surface_observations, "decisions": [],
        "hypothesis_revisions": [], "candidates": [], "validations": [],
        "human_intervention": {
            "preprovisioned_identity_contexts": len(auth.actors()),
            "operator_route_manifest": False,
            "operator_vulnerability_labels": False,
            "local_surface_files": len(list(surface_files)) + len(config.get("surface_sources") or []),
        },
    }
    previous_hypothesis: str | None = None
    calls = 0
    while calls < max_experiments + 6:
        calls += 1
        experiment_count = len([row for row in state["decisions"] if row.get("action") == "experiment"])
        context = {
            "objective": "Find authorization weaknesses using only self-owned identities and independently validated controls.",
            "identities": [{"actor": row["actor"], "kind": row["kind"]} for row in auth.public_context()],
            "endpoints": catalog.prompt_view(), "observation_graph": graph.prompt_view(),
            "recent_decisions": state["decisions"][-8:],
            "attempted_experiments": [{"endpoint": row["experiment"]["endpoint"],
                                       "actor": row["experiment"]["actor"],
                                       "resource_refs": row["experiment"].get("resource_refs", [])}
                                      for row in state["decisions"] if row.get("action") == "experiment"],
            "submitted_candidates": [{key: row.get(key) for key in ("id", "decision_id", "verdict")}
                                     for row in state["candidates"][-10:]],
            "experiments_remaining": max_experiments - experiment_count,
        }
        serialized_context = json.dumps(context, ensure_ascii=False)
        if auth.contains_secret(serialized_context):
            raise RuntimeError("Credential material reached planner context")
        decision = planner.decide(context)
        action = decision.get("action") if isinstance(decision, dict) else None
        if action not in {"experiment", "submit_candidate", "stop"}:
            raise ValueError("Planner returned an invalid research action")
        hypothesis = _bounded_text(decision.get("hypothesis"), minimum=8, maximum=600)
        reason = _bounded_text(decision.get("reason"), maximum=600)
        expected = _bounded_text(decision.get("expected_invariant"), maximum=600)
        control = _bounded_text(decision.get("negative_control"), maximum=600)
        if previous_hypothesis and hypothesis != previous_hypothesis:
            state["hypothesis_revisions"].append({"from": previous_hypothesis, "to": hypothesis,
                                                   "after_decision": len(state["decisions"])})
        if action == "stop":
            state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}", "action": "stop",
                                       "hypothesis": hypothesis, "reason": reason})
            state["phase"] = "candidate_review"
            break
        if action == "submit_candidate":
            raw = decision.get("candidate") or {}
            decision_id = str(raw.get("decision_id") or "")
            source = next((row for row in state["decisions"]
                           if row.get("id") == decision_id and row.get("action") == "experiment"), None)
            candidate = {
                "id": f"C-{len(state['candidates']) + 1:03d}", "decision_id": decision_id,
                "resource_ref": str(raw.get("resource_ref") or ""),
                "owner_actor": str(raw.get("owner_actor") or ""),
                "reader_actor": str(raw.get("reader_actor") or ""),
                "claim": _bounded_text(raw.get("claim"), minimum=8, maximum=600),
                "expected_invariant": expected, "negative_control": control,
                "model_status": "candidate_only",
            }
            if source is None:
                candidate["verdict"] = "rejected"
                candidate["rejection"] = "Candidate must reference a completed real experiment"
            elif validate:
                validation = validator.validate(candidate, source["experiment"])
                candidate["verdict"] = validation["verdict"]
                state["validations"].append({"candidate_id": candidate["id"], **validation})
            else:
                candidate["verdict"] = "pending_independent_validation"
            state["candidates"].append(candidate)
            state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                       "action": "submit_candidate", "hypothesis": hypothesis,
                                       "reason": reason, "candidate_id": candidate["id"],
                                       "validation": candidate["verdict"]})
            previous_hypothesis = hypothesis
            continue
        experiment = decision.get("experiment") or {}
        if experiment_count >= max_experiments:
            state["decisions"].append({"id": f"D-{len(state['decisions']) + 1:03d}",
                                       "action": "rejected", "hypothesis": hypothesis,
                                       "reason": reason, "rejection": "Investigation budget exhausted"})
            state["phase"] = "paused"
            break
        result = executor.execute(experiment)
        result.pop("_response_text", None)
        row = {
            "id": f"D-{len(state['decisions']) + 1:03d}", "action": "experiment",
            "hypothesis": hypothesis, "reason": reason, "expected_invariant": expected,
            "negative_control": control, "experiment": result["request"],
            "observation": result["observation"], "negative_evidence": _negative(result["observation"]),
        }
        state["decisions"].append(row)
        previous_hypothesis = hypothesis
    else:
        state["phase"] = "blocked"
    state["surface_catalog"] = catalog.to_dict()
    state["observation_graph"] = graph.to_dict()
    state["planner_invocations"] = list(getattr(planner, "invocations", []))
    state["metrics"] = _metrics(state, planner, executor, started, len(surface_observations))
    state["updated_utc"] = utc_now()
    serialized = json.dumps(state, ensure_ascii=False)
    if auth.contains_secret(serialized):
        raise RuntimeError("Credential material reached persisted research state")
    write_json(_state_path(platform, target), state)
    validation_dir = research_dir(platform, target) / "independent_validations"
    for row in state["validations"]:
        write_json(validation_dir / (row["candidate_id"] + ".json"), row)
    return state
