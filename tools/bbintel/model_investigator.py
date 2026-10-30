"""Bounded lab research loop: model intentions, independent scoped executor, durable feedback."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlencode

import libbb

from .core import next_id, read_json, research_dir, target_dir, utc_now, write_json
from .hypothesis import empty_hypothesis, list_hypotheses, rank_score, save_hypothesis

_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,39}\Z")
_FORBIDDEN = re.compile(r"token|secret|password|cookie|authorization|key", re.I)


def endpoints_for(config: dict) -> list[dict]:
    raw = config.get("research_endpoints") or [
        {"id": "detail", "path_template": config.get("detail_path_template"), "methods": ["GET"],
         "access_intent": "unknown"}]
    if not isinstance(raw, list) or not raw or len(raw) > 12:
        raise ValueError("Bounded research_endpoints required")
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Invalid endpoint")
        ident, path = item.get("id"), item.get("path_template")
        methods = item.get("methods") or ["GET"]
        params = item.get("parameters") or []
        access_intent = item.get("access_intent", "unknown")
        if (not isinstance(ident, str) or not _NAME.fullmatch(ident) or
                not isinstance(path, str) or not path.startswith("/") or path.count("{id}") != 1 or
                "?" in path or "#" in path or ".." in path or
                not isinstance(methods, list) or not methods or
                any(method not in ("GET", "HEAD", "POST") for method in methods) or
                not isinstance(params, list) or len(params) > 8 or
                access_intent not in ("owner_only", "authenticated_shared", "public", "unknown") or
                any(not isinstance(p, str) or not _NAME.fullmatch(p) or _FORBIDDEN.search(p) for p in params)):
            raise ValueError("Unsafe lab endpoint declaration")
        rows.append({"id": ident, "path_template": path, "methods": sorted(set(methods)),
                     "parameters": params, "access_intent": access_intent})
    if len({x["id"] for x in rows}) != len(rows):
        raise ValueError("Duplicate endpoint ID")
    return rows


def _summary(response: dict) -> dict:
    try:
        body = json.loads(response["text"])
    except (ValueError, TypeError):
        body = None
    fields = {}
    if isinstance(body, dict):
        for key, value in body.items():
            if len(fields) >= 12:
                break
            if (isinstance(key, str) and not _FORBIDDEN.search(key) and
                    isinstance(value, (str, int, float, bool)) and len(str(value)) <= 120):
                fields[key] = value
    return {"status": response["status"], "response_sha256": response["response_sha256"],
            "field_names": sorted(body)[:30] if isinstance(body, dict) else [], "fields": fields}


def _collection(base: str, path: str, actor: str, token: str, target: str) -> dict:
    response = libbb.http_exchange(base, "GET", path, {"Authorization": "Bearer " + token},
                                   None, 12, platform="lab", target=target, lab=True)
    try:
        body = json.loads(response["text"])
    except (ValueError, TypeError):
        body = None
    resources = []
    if isinstance(body, dict) and isinstance(body.get("data"), list):
        for item in body["data"][:30]:
            if (isinstance(item, dict) and isinstance(item.get("id"), (str, int)) and
                    _ID.fullmatch(str(item["id"])) and isinstance(item.get("owner_id"), (str, int))):
                resources.append({"id": str(item["id"]), "owner_id": item["owner_id"]})
    return {"actor": actor, "path": path, "owned_resources": resources, **_summary(response)}


def _request_for(intent: dict, endpoints: list[dict], resources: dict[str, list], attempted: set[str]) -> dict:
    if not isinstance(intent, dict):
        raise ValueError("Experiment must be an object")
    spec = next((x for x in endpoints if x["id"] == intent.get("endpoint")), None)
    method, actor, ident = intent.get("method"), intent.get("actor"), intent.get("resource_id")
    params = intent.get("params") or {}
    if (spec is None or method not in spec["methods"] or actor not in ("A", "B", "anonymous") or
            not isinstance(ident, str) or not any(ident == str(x["id"]) for rows in resources.values() for x in rows) or
            not isinstance(params, dict) or len(params) > 8 or
            any(k not in spec["parameters"] or not isinstance(v, (str, int, bool)) or
                len(str(v)) > 80 or _FORBIDDEN.search(str(v)) for k, v in params.items())):
        raise ValueError("Experiment leaves observed resources or declared request surface")
    path = spec["path_template"].replace("{id}", ident)
    if params:
        path += "?" + urlencode(sorted((k, str(v).lower() if isinstance(v, bool) else str(v)) for k, v in params.items()))
    libbb.check_path(path)
    key = json.dumps([method, actor, path], separators=(",", ":"))
    if key in attempted:
        raise ValueError("Repeated experiment")
    if actor == "anonymous" and method != "GET":
        raise ValueError("Only anonymous GET controls are authorized")
    return {"key": key, "method": method, "actor": actor, "path": path,
            "endpoint": spec["id"], "resource_id": ident, "params": params,
            "access_intent": spec["access_intent"]}


def _classify(request: dict, observation: dict, resources: dict[str, list]) -> tuple[str, str | None]:
    owner = next((ref for ref, rows in resources.items() if any(str(x["id"]) == request["resource_id"] for x in rows)), None)
    if request["access_intent"] != "owner_only":
        return "inconclusive", owner
    if (request["method"] == "GET" and request["actor"] in ("A", "B") and owner and
            request["actor"] != owner and observation["status"] == 200 and
            str(observation["fields"].get("owner_id")) == str(next(x["owner_id"] for x in resources[owner]
                                                              if str(x["id"]) == request["resource_id"]))):
        return "candidate", owner
    if request["actor"] == owner or request["actor"] == "anonymous":
        return "control", owner
    return "dead_end", owner


def run_model_lab(target: str, *, max_probes: int, planner, validate: bool = False) -> dict:
    if not 2 <= max_probes <= 100:
        raise ValueError("Model lab needs 2 to 100 network probes")
    root = target_dir("lab", target)
    config_file = root / "target.json"
    config = read_json(config_file)
    if config.get("research_mode") == "generalized":
        from .web_research import run_web_research
        return run_web_research("lab", target, max_experiments=max_probes,
                                planner=planner, validate=validate)
    scope_file = research_dir("lab", target) / "scope.json"
    if not scope_file.is_file():
        raise ValueError("Recorded scope required")
    config_hash = hashlib.sha256(config_file.read_bytes()).hexdigest()
    scope_hash = hashlib.sha256(scope_file.read_bytes()).hexdigest()
    endpoints = endpoints_for(config)
    base, collection = str(config.get("base_url") or "").rstrip("/"), config.get("discovery_path")
    if not isinstance(collection, str) or not collection.startswith("/") or "?" in collection:
        raise ValueError("A collection entrypoint is required")
    actors = config.get("actors") or {}
    tokens = {ref: os.environ[actors[ref]["token_env"]] for ref in ("A", "B")}
    if not all(tokens.values()) or tokens["A"] == tokens["B"]:
        raise ValueError("Independent self-owned identities required")
    path = research_dir("lab", target) / "model_investigator.json"
    state = read_json(path) if path.exists() else {
        "schema": "bbintel.model_investigator.v1", "platform": "lab", "target": target,
        "phase": "observe", "observations": [], "decisions": [], "attempted": [],
        "candidates": [], "dead_ends": [], "hypothesis_revisions": [],
        "config_sha256": config_hash, "scope_sha256": scope_hash, "started_utc": utc_now()}
    if state["config_sha256"] != config_hash or state["scope_sha256"] != scope_hash:
        raise ValueError("Target or scope changed; review old research before resuming")
    if state.get("validation_results"):
        from .adversary import evidence_completeness
        from .hypothesis import load_hypothesis
        for ident, result in state["validation_results"].items():
            if result.get("confirmed") and not evidence_completeness(
                    load_hypothesis("lab", target, ident))["complete"]:
                result["confirmed"] = False
                result["invalidated"] = True
                state["phase"] = "candidate_review"
    started = time.monotonic()
    probes = 0
    calls = 0

    def save():
        state["updated_utc"] = utc_now()
        state["elapsed_this_invocation_seconds"] = round(time.monotonic() - started, 3)
        state["probes_this_invocation"] = probes
        state["planner_invocations"] = list(planner.invocations)
        write_json(path, state)

    for ref in ("A", "B"):
        if any(x.get("actor") == ref and x.get("path") == collection for x in state["observations"]):
            continue
        if probes >= max_probes:
            state["phase"] = "paused"
            save()
            return state
        obs = _collection(base, collection, ref, tokens[ref], target)
        state["observations"].append(obs)
        probes += 1
        save()
    resources = {ref: next(x["owned_resources"] for x in state["observations"]
                           if x.get("actor") == ref and x.get("path") == collection) for ref in ("A", "B")}
    if not all(resources.values()):
        state["phase"] = "blocked"
        save()
        return state
    if {str(x["id"]) for x in resources["A"]} & {str(x["id"]) for x in resources["B"]}:
        raise ValueError("Actor-owned resource IDs must be distinct")
    while probes < max_probes and calls < max_probes + 2:
        recent = [{"experiment": x["experiment"], "observation": x["observation"],
                   "classification": x["classification"], "hypothesis": x["hypothesis"],
                   "validation": x.get("validation")}
                  for x in state["decisions"][-5:] if x.get("experiment")]
        context = {"objective": "Investigate declared access intent on self-owned lab resources; a 200 alone is not proof.",
                   "endpoints": endpoints, "resources": resources, "recent_experiments": recent,
                   "attempted": state["attempted"][-30:],
                   "candidate_count": len(state["candidates"]), "probes_remaining": max_probes - probes}
        decision = planner.decide(context)
        calls += 1
        if not isinstance(decision, dict) or decision.get("action") not in ("experiment", "stop"):
            raise ValueError("Planner returned an invalid action")
        hypothesis = decision.get("hypothesis")
        reason = decision.get("reason")
        if not isinstance(hypothesis, str) or not 8 <= len(hypothesis) <= 500 or not isinstance(reason, str) or len(reason) > 500:
            raise ValueError("Planner must state a bounded hypothesis and reason")
        prior = next((x["hypothesis"] for x in reversed(state["decisions"])
                      if x["action"] == "experiment"), None)
        if decision["action"] == "experiment" and prior and prior != hypothesis:
            state["hypothesis_revisions"].append({"from": prior, "to": hypothesis,
                                                   "after_decision": len(state["decisions"])})
        if decision["action"] == "stop":
            state["decisions"].append({"action": "stop", "hypothesis": hypothesis, "reason": reason})
            state["phase"] = "candidate_review"
            save()
            break
        try:
            request = _request_for(decision.get("experiment"), endpoints, resources, set(state["attempted"]))
        except ValueError as exc:
            state["decisions"].append({"action": "rejected", "hypothesis": hypothesis,
                                       "reason": reason, "rejection": str(exc)})
            save()
            if sum(x["action"] == "rejected" for x in state["decisions"][-3:]) >= 3:
                state["phase"] = "blocked"
                break
            continue
        headers = {} if request["actor"] == "anonymous" else {"Authorization": "Bearer " + tokens[request["actor"]]}
        response = libbb.http_exchange(base, request["method"], request["path"], headers,
                                       None, 12, platform="lab", target=target, lab=True)
        observation = {"actor": request["actor"], "method": request["method"], "path": request["path"],
                       "key": request["key"], **_summary(response)}
        classification, owner = _classify(request, observation, resources)
        state["attempted"].append(request["key"])
        state["observations"].append(observation)
        record = {"action": "experiment", "hypothesis": hypothesis, "reason": reason,
                  "expected_invariant": str(decision.get("expected_invariant") or "")[:500],
                  "negative_control": str(decision.get("negative_control") or "")[:500],
                  "experiment": request, "observation": observation, "classification": classification}
        state["decisions"].append(record)
        probes += 1
        if classification == "candidate":
            existing = list_hypotheses("lab", target)
            hyp_id = next_id([x["id"] for x in existing], "H")
            hyp = empty_hypothesis("lab", target, hyp_id)
            hyp.update({"title": "Cross-actor lab resource read candidate", "object_type": "observed_resource",
                        "operation": request["method"], "delta": "actor_swap", "impact_class": "read",
                        "status": "hypothesis", "in_scope": True,
                        "expected_behavior": record["expected_invariant"] or
                            f"{request['actor']} should not read a {owner}-owned private resource",
                        "actual_behavior": "Other actor received owner-linked response; independent controls pending",
                        "notes": "Model-selected experiment; validation is independent of planner."})
            rank_score(hyp)
            save_hypothesis(hyp)
            candidate = {"hypothesis_id": hyp_id, "owner": owner, "reader": request["actor"],
                         "path": request["path"], "method": request["method"],
                         "endpoint_template": next(x["path_template"] for x in endpoints if x["id"] == request["endpoint"]),
                         "access_intent": request["access_intent"],
                         "root_cause_key": request["endpoint"] + ":cross_actor_read",
                         "status": "needs_independent_controls"}
            state["candidates"].append(candidate)
            record["candidate_id"] = hyp_id
        elif classification == "dead_end":
            state["dead_ends"].append({"experiment": request, "status": observation["status"],
                                       "response_sha256": observation["response_sha256"]})
        state["phase"] = "feedback"
        save()
        if classification == "candidate" and validate:
            from .autonomous_validation import validate_lab_candidate
            state.setdefault("validation_results", {})
            validation = validate_lab_candidate(target, state["candidates"][-1], state)
            state["validation_results"][record["candidate_id"]] = validation
            record["validation"] = {"confirmed": validation["confirmed"],
                                    "failed_controls": validation.get("failed_controls", [])}
            save()
    if state["phase"] == "feedback":
        state["phase"] = "paused" if probes >= max_probes else "candidate_review"
    if validate:
        from .autonomous_validation import validate_lab_candidate
        from .adversary import evidence_completeness
        from .hypothesis import load_hypothesis
        state.setdefault("validation_results", {})
        for candidate in state["candidates"]:
            ident = candidate["hypothesis_id"]
            if ident not in state["validation_results"]:
                state["validation_results"][ident] = validate_lab_candidate(target, candidate, state)
            elif state["validation_results"][ident].get("confirmed") and not evidence_completeness(
                    load_hypothesis("lab", target, ident))["complete"]:
                state["validation_results"][ident]["confirmed"] = False
                state["validation_results"][ident]["invalidated"] = True
        if any(x.get("confirmed") for x in state["validation_results"].values()):
            state["phase"] = "validated_lab"
    save()
    return state
