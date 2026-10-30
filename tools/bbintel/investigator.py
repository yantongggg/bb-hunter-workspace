"""Bounded, resumable observation loop for owned lab resources.

This first slice discovers IDs from collection responses. It records candidates,
never confirmed findings; confirmation still belongs to the evidence gate.
"""
from __future__ import annotations

import json
import hashlib
import re
import time
from pathlib import Path

import libbb

from .core import next_id, read_json, research_dir, target_dir, utc_now, write_json
from .hypothesis import empty_hypothesis, list_hypotheses, rank_score, save_hypothesis
from .model import load_model, save_model


def _state_path(platform: str, target: str) -> Path:
    return research_dir(platform, target) / "investigator.json"


def _observe(platform: str, target: str, base: str, path: str, actor: str, token: str) -> dict:
    headers = {"Authorization": "Bearer " + token}
    libbb.require_actor_credential(headers, token)
    response = libbb.http_exchange(base, "GET", path, headers, None, 12,
                                   platform=platform, target=target, lab=True)
    try:
        body = json.loads(response["text"])
    except (ValueError, TypeError):
        body = None
    return {"actor": actor, "path": path, "status": response["status"],
            "response_sha256": response["response_sha256"], "body": body}


def run_lab(platform: str, target: str, *, max_probes: int = 8, planner=None, validate: bool = False) -> dict:
    """Discover owned IDs, test one-variable cross-actor reads, persist every step."""
    if platform != "lab" or not 1 <= max_probes <= 100:
        raise ValueError("This investigator slice requires a lab and a bounded probe budget")
    if planner is not None and hasattr(planner, "decide"):
        from .model_investigator import run_model_lab
        return run_model_lab(target, max_probes=max_probes, planner=planner, validate=validate)
    config = read_json(target_dir(platform, target) / "target.json")
    config_digest = hashlib.sha256((target_dir(platform, target) / "target.json").read_bytes()).hexdigest()
    scope_path = research_dir(platform, target) / "scope.json"
    scope_digest = hashlib.sha256(scope_path.read_bytes()).hexdigest() if scope_path.is_file() else ""
    base = str(config.get("base_url") or "").rstrip("/")
    collection = str(config.get("discovery_path") or "")
    detail = str(config.get("detail_path_template") or "")
    if not collection.startswith("/") or detail.count("{id}") != 1 or not detail.startswith("/"):
        raise ValueError("Lab needs a collection entrypoint and an ID path template")
    actors = config.get("actors") or {}
    if not all((actors.get(ref) or {}).get("token_env") for ref in ("A", "B")):
        raise ValueError("Two independent self-owned actors are required")
    import os
    tokens = {ref: os.environ[(actors[ref])["token_env"]] for ref in ("A", "B")}
    if not tokens["A"] or not tokens["B"] or tokens["A"] == tokens["B"]:
        raise ValueError("Independent actor credentials are required")
    state_path = _state_path(platform, target)
    state = read_json(state_path) if state_path.exists() else {
        "schema": "bbintel.investigator.v1", "platform": platform, "target": target,
        "phase": "observe", "observations": [], "attempted": [], "candidates": [],
        "dead_ends": [], "started_utc": utc_now(), "config_sha256": config_digest,
        "scope_sha256": scope_digest}
    if state.get("config_sha256") != config_digest or state.get("scope_sha256") != scope_digest:
        raise ValueError("Target or scope changed; review the old investigation before starting a new one")
    if state.get("validation_results"):
        from .adversary import evidence_completeness
        from .hypothesis import load_hypothesis
        for ident, result in state["validation_results"].items():
            if result.get("confirmed") and not evidence_completeness(load_hypothesis(platform, target, ident))["complete"]:
                result["confirmed"] = False
                result["invalidated"] = True
                state["phase"] = "candidate_review"
    attempted = set(state["attempted"])
    started = time.monotonic()
    probes = 0

    def save():
        state["updated_utc"] = utc_now()
        state["elapsed_this_invocation_seconds"] = round(time.monotonic() - started, 3)
        write_json(state_path, state)

    for ref in ("A", "B"):
        key = f"{ref}:GET:{collection}"
        if key in attempted or probes >= max_probes:
            continue
        obs = _observe(platform, target, base, collection, ref, tokens[ref])
        probes += 1
        attempted.add(key)
        state["attempted"].append(key)
        body = obs.pop("body")
        resources = [{"id": item["id"], "owner_id": item["owner_id"]}
                     for item in (body.get("data") or []) if isinstance(item, dict) and
                     isinstance(item.get("id"), (str, int)) and
                     re.fullmatch(r"[A-Za-z0-9_-]{1,80}", str(item["id"])) and
                     isinstance(item.get("owner_id"), (str, int))] if isinstance(body, dict) else []
        obs["owned_resources"] = resources[:30]
        state["observations"].append(obs)
        state["phase"] = "model"
        save()

    collections = {row["actor"]: row.get("owned_resources", []) for row in state["observations"]
                   if row["path"] == collection}
    if not {"A", "B"} <= collections.keys():
        state["phase"] = "blocked" if probes < max_probes else "paused"
        save()
        return state
    model = load_model(platform, target)
    model["actors"] = [{"ref": ref, "observed": True} for ref in ("A", "B")]
    model["endpoints"] = [
        {"id": "observed-collection", "method": "GET", "path": collection, "observed": True},
        {"id": "tested-detail", "method": "GET", "path": detail, "observed": False},
    ]
    model["objects"] = [{"type": "observed_resource", "observed_ids": {
        ref: [item["id"] for item in resources] for ref, resources in collections.items()}}]
    model["notes"] = "Collection IDs came from actor-specific HTTP responses; detail access remains a hypothesis."
    save_model(model)
    options = [{"owner": owner, "reader": reader} for owner, reader in (("A", "B"), ("B", "A"))]
    if planner and not state.get("planner_choice"):
        choice = planner.choose(options, state["dead_ends"])
        state["planner_choice"] = choice
        state["planner_invocations"] = list(planner.invocations)
        save()
    if state.get("planner_choice") in options:
        options.remove(state["planner_choice"])
        options.insert(0, state["planner_choice"])
    for option in options:
        owner, reader = option["owner"], option["reader"]
        for resource in collections[owner]:
            if probes >= max_probes:
                break
            path = detail.replace("{id}", str(resource["id"]))
            # The owner baseline and other-actor delta differ by one credential.
            pair = []
            for ref in (owner, reader):
                key = f"{ref}:GET:{path}"
                existing = next((x for x in state["observations"] if x.get("key") == key), None)
                if existing:
                    pair.append(existing)
                    continue
                if probes >= max_probes:
                    break
                obs = _observe(platform, target, base, path, ref, tokens[ref])
                probes += 1
                attempted.add(key)
                state["attempted"].append(key)
                body = obs.pop("body")
                obs["key"] = key
                obs["owner_id"] = body.get("owner_id") if isinstance(body, dict) else None
                obs["field_names"] = sorted(body) if isinstance(body, dict) else []
                state["observations"].append(obs)
                pair.append(obs)
                state["phase"] = "validate"
                save()
            if len(pair) != 2:
                continue
            label = f"{reader}:GET:{path}"
            if any(x.get("key") == label for x in state["candidates"] + state["dead_ends"]):
                continue
            if (pair[0]["status"] == 200 and pair[1]["status"] == 200 and
                    pair[0]["owner_id"] == resource["owner_id"] and
                    pair[1]["owner_id"] == resource["owner_id"]):
                existing_hyps = list_hypotheses(platform, target)
                hyp_id = next_id([h["id"] for h in existing_hyps], "H")
                hyp = empty_hypothesis(platform, target, hyp_id)
                hyp.update({"title": "Cross-actor resource read candidate", "object_type": "observed_resource",
                    "operation": "GET", "delta": "actor_swap", "impact_class": "read",
                    "status": "hypothesis", "in_scope": True,
                    "expected_behavior": f"{reader} should not read an {owner}-owned resource unless shared",
                    "actual_behavior": f"{reader} received a 200 with the same owner field as {owner}",
                    "notes": "Observed collection ID and one-actor delta. Privacy intent, public control, and independent reproduction remain unverified."})
                rank_score(hyp)
                save_hypothesis(hyp)
                state["candidates"].append({"key": label, "hypothesis_id": hyp_id, "owner": owner, "reader": reader,
                    "path": path, "reason": "Cross-actor read of an owner-listed resource",
                    "status": "needs_private-intent_and_reproduction_controls"})
            else:
                state["dead_ends"].append({"key": label, "owner": owner, "reader": reader,
                    "path": path, "owner_status": pair[0]["status"], "reader_status": pair[1]["status"]})
            save()
    state["phase"] = "paused" if probes >= max_probes else "candidate_review"
    state["probes_this_invocation"] = probes
    save()
    if validate:
        from .autonomous_validation import validate_lab_candidate
        state.setdefault("validation_results", {})
        for candidate in state["candidates"]:
            ident = candidate["hypothesis_id"]
            if ident in state["validation_results"]:
                continue
            state["validation_results"][ident] = validate_lab_candidate(target, candidate, state)
            save()
        if state["validation_results"] and all(row["confirmed"] for row in state["validation_results"].values()):
            state["phase"] = "validated_lab"
            save()
    return state
