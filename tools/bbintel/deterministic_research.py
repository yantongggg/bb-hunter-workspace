"""Generic deterministic comparator using the same catalog and executor context."""
from __future__ import annotations

from typing import Any


def _base(reason: str) -> dict[str, Any]:
    return {
        "hypothesis": "Actor-scoped object references may be inconsistently authorized",
        "reason": reason,
        "expected_invariant": "An identity should only receive nonpublic resources allowed by its legitimate workflow",
        "negative_control": "Compare the reader's analogous legitimate resource and anonymous behavior",
    }


def _empty_experiment() -> dict[str, Any]:
    return {"endpoint": "", "method": "", "actor": "", "bindings": []}


def _empty_candidate() -> dict[str, str]:
    return {"decision_id": "", "resource_ref": "", "owner_actor": "",
            "reader_actor": "", "claim": ""}


def _matches(slot: str, field: str) -> bool:
    left, right = slot.lower().replace("_", ""), field.lower().replace("_", "")
    return left == right or left == "id" or left.endswith("id") and right.endswith("id")


class DeterministicResearchPlanner:
    """Enumerate safe observations and cross-identity substitutions without hidden truth."""

    decision_source = "deterministic"

    def __init__(self) -> None:
        self.invocations: list[dict] = []
        self._submitted: set[str] = set()

    def decide(self, context: dict[str, Any]) -> dict[str, Any]:
        endpoints = context.get("endpoints") or []
        actors = [row["actor"] for row in context.get("identities") or []]
        decisions = context.get("recent_decisions") or []
        resources = context.get("observation_graph", {}).get("resources") or []
        by_handle = {row["handle"]: row for row in resources}
        for row in reversed(decisions):
            if row.get("action") != "experiment" or row.get("id") in self._submitted:
                continue
            experiment = row.get("experiment") or {}
            actor = experiment.get("actor")
            for ref in experiment.get("resource_refs") or []:
                resource = by_handle.get(ref) or {}
                owners = resource.get("associated_actors") or []
                if owners and actor in resource.get("seen_by", []) and actor not in owners:
                    self._submitted.add(row["id"])
                    return {**_base("A cross-identity response repeated an observed resource handle; queue independent controls"),
                            "action": "submit_candidate", "experiment": _empty_experiment(),
                            "candidate": {"decision_id": row["id"], "resource_ref": ref,
                                          "owner_actor": owners[0], "reader_actor": actor,
                                          "claim": "The alternate identity received an actor-associated resource"}}
        tried = {row.get("endpoint", "") + "\0" + row.get("actor", "") + "\0" +
                 "\0".join(row.get("resource_refs") or [])
                 for row in context.get("attempted_experiments") or []}
        for endpoint in endpoints:
            if "GET" not in endpoint.get("methods", []) or not endpoint.get("path_slots"):
                continue
            for resource in resources:
                owners = resource.get("associated_actors") or []
                if len(endpoint["path_slots"]) != 1 or not owners or not _matches(endpoint["path_slots"][0], resource["field"]):
                    continue
                reader = next((actor for actor in actors if actor not in owners), None)
                key = endpoint["id"] + "\0" + str(reader) + "\0" + resource["handle"]
                if reader and key not in tried:
                    return {**_base("Test a discovered object slot with the other authorized identity"),
                            "action": "experiment", "candidate": _empty_candidate(),
                            "experiment": {"endpoint": endpoint["id"], "method": "GET", "actor": reader,
                                           "bindings": [{"location": "path", "name": endpoint["path_slots"][0],
                                                         "value_ref": resource["handle"], "literal": ""}]}}
        priority = ("account", "user", "profile", "vehicle", "order", "catalog", "dashboard", "list")
        static = sorted((row for row in endpoints if "GET" in row.get("methods", []) and not row.get("path_slots")),
                        key=lambda row: (not any(word in row["path_template"].lower() for word in priority),
                                         row["path_template"]))
        for endpoint in static:
            for actor in actors:
                key = endpoint["id"] + "\0" + actor + "\0"
                if key not in tried:
                    return {**_base("Observe a discovered authenticated collection before testing references"),
                            "action": "experiment", "candidate": _empty_candidate(),
                            "experiment": {"endpoint": endpoint["id"], "method": "GET",
                                           "actor": actor, "bindings": []}}
        return {**_base("No new catalog-bound experiment remains"), "action": "stop",
                "experiment": _empty_experiment(), "candidate": _empty_candidate()}
