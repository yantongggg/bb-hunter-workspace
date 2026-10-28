"""Discovered legitimate workflows, state provenance, and controlled cleanup."""
from __future__ import annotations

import re
from typing import Any

from .observations import ObservationGraph
from .surface import SurfaceCatalog


READ_METHODS = {"GET", "HEAD", "OPTIONS"}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
_GENERIC_SEGMENTS = {"api", "rest", "v1", "v2", "v3", "v4", "user", "me", "id"}
_ACTION_SEGMENTS = {
    "all", "list", "recent", "detail", "details", "create", "add", "update", "edit",
    "delete", "remove", "return", "cancel", "rollback", "revoke", "archive", "cleanup",
    "get", "post", "put", "patch", "comment", "status",
}
_CLEANUP_SEGMENTS = {"delete", "remove", "return", "cancel", "rollback", "revoke", "archive", "cleanup"}
_STRONG_IDENTIFIER = re.compile(
    r"(?:^id$|(?:^|[_-])id$|Id$|uuid$|guid$|vin$|(?:^|[_-])ref(?:erence)?$|number$|code$)", re.I,
)


def _tokens(path: str) -> set[str]:
    values = set()
    for segment in path.split("/"):
        if segment.startswith("{") and segment.endswith("}"):
            continue
        clean = re.sub(r"[^A-Za-z0-9_-]", "", segment).lower().replace("_", "-")
        if clean and clean not in _GENERIC_SEGMENTS and not clean.startswith("{"):
            for part in clean.split("-"):
                if len(part) <= 2 or part in _ACTION_SEGMENTS:
                    continue
                values.add(part[:-1] if part.endswith("s") and len(part) > 3 else part)
    return values


def _subject(path: str) -> str:
    ordered = []
    for segment in path.split("/"):
        if segment.startswith("{") and segment.endswith("}"):
            continue
        clean = re.sub(r"[^A-Za-z0-9_-]", "", segment).lower().replace("_", "-")
        if not clean or clean in _GENERIC_SEGMENTS:
            continue
        for part in clean.split("-"):
            if len(part) <= 2 or part in _ACTION_SEGMENTS or part in _GENERIC_SEGMENTS:
                continue
            ordered.append(part[:-1] if part.endswith("s") and len(part) > 3 else part)
    return ordered[-1] if ordered else ""


def route_relationship(left: str, right: str) -> float:
    """Return a small lexical relationship score without assigning semantics."""
    a, b = _tokens(left), _tokens(right)
    if not a or not b or not _subject(left) or _subject(left) != _subject(right):
        return 0.0
    overlap = len(a & b)
    return round(overlap / min(len(a), len(b)), 3) if overlap else 0.0


def cleanup_semantics(path: str, method: str) -> bool:
    if method.upper() == "DELETE":
        return True
    words = {part for segment in path.lower().replace("_", "-").split("/")
             for part in segment.split("-")}
    return bool(words & _CLEANUP_SEGMENTS)


def discovered_workflows(catalog: SurfaceCatalog) -> list[dict[str, Any]]:
    """Describe first-party write candidates and related observed read surfaces."""
    endpoints = catalog.endpoints()
    reads = [row for row in endpoints if any(method in READ_METHODS for method in row["methods"])]
    workflows = []
    for row in endpoints:
        for method in sorted(set(row["methods"]) & WRITE_METHODS):
            related = sorted(
                ({"endpoint": other["id"], "path_template": other["path_template"],
                  "score": route_relationship(row["path_template"], other["path_template"])}
                 for other in reads
                 if route_relationship(row["path_template"], other["path_template"]) > 0),
                key=lambda item: (-item["score"], item["path_template"]),
            )[:12]
            workflows.append({
                "endpoint": row["id"], "method": method,
                "path_template": row["path_template"],
                "path_slots": row["path_slots"], "query_slots": row["query_slots"],
                "body_slots": row["body_slots"], "confidence": row["confidence"],
                "first_party_sources": sorted({source["type"] for source in row["sources"]}),
                "related_read_endpoints": related,
            })
    return sorted(workflows, key=lambda item: (item["path_template"], item["method"]))


class WorkflowLedger:
    """Track model-selected writes, before/after resources, and cleanup obligations."""

    def __init__(self, actors: list[str]):
        self.actors = sorted(actors)
        self.actions: list[dict[str, Any]] = []
        self._snapshots: dict[tuple[str, str], set[str]] = {}

    @staticmethod
    def _strong_handles(graph: ObservationGraph, handles: list[str]) -> set[str]:
        return {handle for handle in handles
                if handle in graph.resources and _STRONG_IDENTIFIER.search(graph.resources[handle]["field"])}

    @staticmethod
    def _value_keys(graph: ObservationGraph, handles: set[str] | list[str]) -> set[tuple[str, str]]:
        keys = set()
        for handle in handles:
            if handle in graph.resources:
                value = graph.resolve(handle)
                keys.add((type(value).__name__, str(value)))
        return keys

    def _action(self, action_id: str) -> dict[str, Any]:
        row = next((item for item in self.actions if item["id"] == action_id), None)
        if row is None:
            raise ValueError("Unknown workflow action")
        return row

    def replay_allowed(self, actor: str, endpoint_id: str, catalog: SurfaceCatalog) -> bool:
        endpoint = catalog.get(endpoint_id)
        for action in reversed(self.actions):
            if (action["kind"] == "write" and action["actor"] == actor and
                    action["status"] in {"awaiting_verification", "resource_observed"} and
                    route_relationship(action["path_template"], endpoint["path_template"]) > 0):
                return True
        return False

    def authorize_cleanup(self, intention: dict[str, Any], catalog: SurfaceCatalog,
                          graph: ObservationGraph) -> list[str]:
        endpoint = catalog.get(str(intention.get("endpoint") or ""))
        actor = str(intention.get("actor") or "")
        method = str(intention.get("method") or "").upper()
        refs = {str(binding.get("value_ref") or "") for binding in intention.get("bindings") or []}
        refs.discard("")
        if method not in WRITE_METHODS:
            raise ValueError("Cleanup must use a discovered state-changing method")
        if not cleanup_semantics(endpoint["path_template"], method):
            raise ValueError("Cleanup endpoint has no observed compensating-operation semantics")
        eligible = []
        for ref in refs:
            if ref not in graph.resources:
                continue
            resource = graph.resource(ref)
            creators = [row for row in resource.get("created_by", []) if row.get("actor") == actor]
            if not creators:
                continue
            if route_relationship(endpoint["path_template"], catalog.get(resource["source_endpoint"])["path_template"]) <= 0:
                continue
            eligible.append(ref)
        if not eligible:
            raise ValueError("Cleanup must target a resource created by the same identity through a related workflow")
        return sorted(eligible)

    def record(self, *, action: str, result: dict[str, Any], catalog: SurfaceCatalog,
               graph: ObservationGraph, known_handles_before: set[str]) -> dict[str, Any]:
        request, observation = result["request"], result["observation"]
        endpoint = catalog.get(request["endpoint"])
        action_id = f"W-{len(self.actions) + 1:03d}"
        method, actor = request["method"], request["actor"]
        handles = self._strong_handles(graph, observation.get("resource_handles") or [])
        if method in READ_METHODS:
            key = (actor, request["endpoint"])
            previous = self._snapshots.get(key)
            self._snapshots[key] = set(handles)
            linked: list[str] = []
            if previous is not None:
                for pending in reversed(self.actions):
                    if (pending["kind"] != "write" or pending["actor"] != actor or
                            pending["status"] != "awaiting_verification" or
                            route_relationship(pending["path_template"], endpoint["path_template"]) <= 0):
                        continue
                    new_handles = handles - previous - set(pending["known_handles_before"])
                    dependency_values = self._value_keys(
                        graph, set(pending["known_handles_before"]) | set(pending["dependencies"]),
                    )
                    new_handles = {handle for handle in new_handles
                                   if (type(graph.resolve(handle)).__name__, str(graph.resolve(handle)))
                                   not in dependency_values}
                    for handle in sorted(new_handles):
                        graph.mark_created(
                            handle, actor=actor, action_id=pending["id"],
                            request_key=request["key"], basis_kind="inferred_before_after",
                            dependencies=pending["dependencies"],
                        )
                    pending["created_resources"] = sorted(set(pending["created_resources"]) | new_handles)
                    if new_handles:
                        pending["status"] = "resource_observed"
                    linked.extend(sorted(new_handles))
                    break
            row = {
                "id": action_id, "kind": "observation", "actor": actor,
                "endpoint": request["endpoint"], "method": method,
                "path_template": endpoint["path_template"], "status": observation["status"],
                "resource_handles": sorted(handles), "new_resources_after_write": linked,
            }
            self.actions.append(row)
            return row

        if action == "cleanup":
            eligible = self.authorize_cleanup(request, catalog, graph)
            completed = observation["status"] < 400
            row = {
                "id": action_id, "kind": "cleanup", "actor": actor,
                "endpoint": request["endpoint"], "method": method,
                "path_template": endpoint["path_template"], "status": observation["status"],
                "resource_handles": eligible,
                "outcome": "compensation_observed" if completed else "cleanup_failed",
            }
            self.actions.append(row)
            for handle in eligible:
                graph.mark_cleanup(handle, actor=actor, action_id=action_id,
                                   request_key=request["key"], status=observation["status"])
                for creator in graph.resource(handle).get("created_by", []):
                    if creator.get("actor") == actor:
                        source = self._action(str(creator["action_id"]))
                        source["cleanup_action"] = action_id
                        source["cleanup_status"] = row["outcome"]
            return row

        dependencies = sorted(set(request.get("resource_refs") or []))
        direct = handles - known_handles_before - set(dependencies)
        dependency_values = self._value_keys(graph, known_handles_before | set(dependencies))
        direct = {handle for handle in direct
                  if (type(graph.resolve(handle)).__name__, str(graph.resolve(handle))) not in dependency_values}
        row = {
            "id": action_id, "kind": "write", "actor": actor,
            "endpoint": request["endpoint"], "method": method,
            "path_template": endpoint["path_template"], "http_status": observation["status"],
            "dependencies": dependencies, "known_handles_before": sorted(known_handles_before),
            "created_resources": sorted(direct),
            "status": "awaiting_verification" if observation["status"] < 400 else "write_failed",
            "cleanup_action": None, "cleanup_status": "outstanding" if observation["status"] < 400 else "not_required",
        }
        self.actions.append(row)
        for handle in sorted(direct):
            graph.mark_created(
                handle, actor=actor, action_id=action_id, request_key=request["key"],
                basis_kind="observed_write_response", dependencies=dependencies,
            )
        if direct:
            row["status"] = "resource_observed"
        return row

    def created_by_actor(self) -> dict[str, list[str]]:
        result = {actor: [] for actor in self.actors}
        for action in self.actions:
            if action.get("kind") == "write" and action.get("actor") in result:
                result[action["actor"]].extend(action.get("created_resources") or [])
        return {actor: sorted(set(handles)) for actor, handles in result.items()}

    def bootstrap_complete(self) -> bool:
        return all(self.created_by_actor().get(actor) for actor in self.actors)

    def outstanding(self) -> list[dict[str, Any]]:
        return [{key: action.get(key) for key in (
                    "id", "actor", "endpoint", "method", "path_template", "status",
                    "http_status", "dependencies", "created_resources", "cleanup_status",
                )}
                for action in self.actions
                if action.get("kind") == "write" and action.get("status") != "write_failed" and
                action.get("cleanup_status") != "compensation_observed"]

    def prompt_view(self) -> dict[str, Any]:
        return {
            "bootstrap_complete": self.bootstrap_complete(),
            "created_resources_by_actor": self.created_by_actor(),
            "outstanding_cleanup": self.outstanding(),
            "recent_actions": [{key: row.get(key) for key in (
                "id", "kind", "actor", "endpoint", "method", "path_template", "status",
                "http_status", "dependencies", "created_resources", "cleanup_action", "cleanup_status",
                "new_resources_after_write", "outcome",
            )} for row in self.actions[-20:]],
        }

    def to_dict(self) -> dict[str, Any]:
        return {"schema": "bbintel.workflow_ledger.v1", **self.prompt_view()}
