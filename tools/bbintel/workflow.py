"""Discovered legitimate workflows, state provenance, and controlled cleanup."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from .core import read_json, utc_now, write_json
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
    r"(?:^id$|(?:^|[_-])id$|uuid$|guid$|vin$|(?:^|[_-])ref(?:erence)?$|number$|code$)", re.I,
)
_CAMEL_STRONG_IDENTIFIER = re.compile(r"Id$")


def _strong_identifier(name: str) -> bool:
    return bool(_STRONG_IDENTIFIER.search(name) or _CAMEL_STRONG_IDENTIFIER.search(name))


class DurableWorkflowJournal:
    """Atomic write-ahead record for state-changing requests and compensation."""

    SCHEMA = "bbintel.workflow_journal.v1"

    def __init__(self, path: Path):
        self.path = Path(path)
        if self.path.is_file():
            value = read_json(self.path)
            if (not isinstance(value, dict) or value.get("schema") != self.SCHEMA or
                    not isinstance(value.get("entries"), list)):
                raise ValueError("Invalid workflow recovery journal")
            self.entries = value["entries"]
        else:
            self.entries: list[dict[str, Any]] = []

    def _save(self) -> None:
        write_json(self.path, {"schema": self.SCHEMA, "updated_utc": utc_now(),
                               "entries": self.entries})
        os.chmod(self.path, 0o600)

    def may_execute(self, request_key: str) -> bool:
        return not any(row.get("request", {}).get("key") == request_key and
                       row.get("status") not in {"compensated", "completed"}
                       for row in self.entries)

    def prepare(self, request: dict[str, Any], *, kind: str = "write") -> dict[str, Any]:
        key = str(request.get("key") or "")
        if kind not in {"write", "cleanup"}:
            raise ValueError("Invalid journal entry kind")
        if not key or not self.may_execute(key):
            raise ValueError("State-changing request is already journaled and cannot be replayed")
        row = {"id": f"J-{len(self.entries) + 1:03d}", "kind": kind, "status": "prepared",
               "prepared_utc": utc_now(), "request": request,
               "authorization": {
                   "decision": "executor_validated",
                   "actor": request.get("actor"), "endpoint": request.get("endpoint"),
                   "method": request.get("method"),
                   "resource_refs": list(request.get("resource_refs") or []),
               }}
        self.entries.append(row)
        self._save()
        return row

    def response_observed(self, request_key: str, *, status: int,
                          workflow_action_id: str | None = None,
                          cleanup_obligation: dict[str, Any] | None = None) -> None:
        row = next((item for item in reversed(self.entries)
                    if item.get("request", {}).get("key") == request_key), None)
        if row is None or row.get("status") != "prepared":
            raise ValueError("Write response does not match a prepared journal entry")
        row.update({"status": "response_observed", "http_status": int(status),
                    "workflow_action_id": workflow_action_id,
                    "cleanup_obligation": cleanup_obligation,
                    "response_observed_utc": utc_now()})
        self._save()

    def mark_compensated(self, request_key: str, *, cleanup_action_id: str) -> None:
        row = next((item for item in reversed(self.entries)
                    if item.get("request", {}).get("key") == request_key), None)
        if row is None:
            raise ValueError("Unknown journaled write")
        row.update({"status": "compensated", "cleanup_action_id": cleanup_action_id,
                    "compensated_utc": utc_now()})
        self._save()

    def mark_completed(self, request_key: str) -> None:
        row = next((item for item in reversed(self.entries)
                    if item.get("request", {}).get("key") == request_key), None)
        if row is None:
            raise ValueError("Unknown journaled request")
        row.update({"status": "completed", "completed_utc": utc_now()})
        self._save()

    def unresolved(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.entries
                if row.get("status") not in {"compensated", "completed"}]

    def public_unresolved(self) -> list[dict[str, Any]]:
        """Expose recovery status without raw paths, bodies, or resource values."""
        return [{
            "id": row.get("id"), "kind": row.get("kind"), "status": row.get("status"),
            "actor": row.get("authorization", {}).get("actor"),
            "endpoint": row.get("authorization", {}).get("endpoint"),
            "method": row.get("authorization", {}).get("method"),
            "workflow_action_id": row.get("workflow_action_id"),
            "cleanup_required": bool(row.get("cleanup_obligation")),
        } for row in self.unresolved()]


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
    def bound_resources(path: str) -> set[tuple[str, str]]:
        segments = [segment for segment in path.split("/") if segment]
        result = set()
        for index, segment in enumerate(segments):
            if not (segment.startswith("{") and segment.endswith("}")) or index == 0:
                continue
            collection = re.sub(r"[^A-Za-z0-9]", "", segments[index - 1]).lower()
            collection = collection[:-1] if collection.endswith("s") and len(collection) > 3 else collection
            slot = re.sub(r"[^A-Za-z0-9]", "", segment[1:-1]).lower()
            for suffix in ("reference", "identifier", "uuid", "guid", "number", "code", "ref", "id"):
                if slot.endswith(suffix) and len(slot) > len(suffix):
                    slot = slot[:-len(suffix)]
                    break
            if collection:
                result.add((collection, slot))
        return result

    # A first-party action may use a previously unseen verb after the same bound
    # resource. Preserve that structural relationship without classifying the verb.
    if bound_resources(left) & bound_resources(right):
        return 1.0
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


def _identifier_root(name: str) -> str:
    value = name.lower().replace("_", "").replace("-", "")
    for suffix in ("identifier", "reference", "uuid", "guid", "code", "number", "id"):
        if value.endswith(suffix) and len(value) > len(suffix):
            return value[:-len(suffix)]
    return value


def _slot_matches_field(slot: str, field: str, path_template: str = "") -> bool:
    left = slot.lower().replace("_", "").replace("-", "")
    right = field.lower().replace("_", "").replace("-", "")
    subject = _subject(path_template)
    generic_match = (
        left == "id" and subject and _identifier_root(right) == subject
    ) or (
        right == "id" and subject and _identifier_root(left) == subject
    )
    return left == right or generic_match or (
        left.endswith("id") and right.endswith("id") and
        _identifier_root(left) == _identifier_root(right)
    )


def _matches_related_identifier(path_template: str, catalog: SurfaceCatalog,
                                field: str) -> bool:
    """Match a field to a related route slot without treating generic id as a wildcard."""
    return any(
        _slot_matches_field(slot, field, candidate["path_template"])
        for candidate in catalog.endpoints()
        if route_relationship(path_template, candidate["path_template"]) > 0
        for slot in [*candidate["path_slots"],
                     *(name for name in candidate["query_slots"]
                       if _strong_identifier(name))]
    )


def _ordered_path_slots(path_template: str) -> list[str]:
    return re.findall(r"[{]([A-Za-z][A-Za-z0-9_]*)[}]", path_template)


def _is_exact_resource_read(cleanup_path: str, endpoint: dict[str, Any], field: str) -> bool:
    """Require a related GET whose final path segment is the exact target slot."""
    segments = [segment for segment in endpoint["path_template"].split("/") if segment]
    ordered = _ordered_path_slots(endpoint["path_template"])
    return bool(
        segments and ordered and segments[-1] == "{" + ordered[-1] + "}" and
        _slot_matches_field(ordered[-1], field, endpoint["path_template"]) and
        route_relationship(cleanup_path, endpoint["path_template"]) > 0
    )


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
                if handle in graph.resources and _strong_identifier(graph.resources[handle]["field"])}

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
        bindings = intention.get("bindings") or []
        if method not in WRITE_METHODS:
            raise ValueError("Cleanup must use a discovered state-changing method")
        if not cleanup_semantics(endpoint["path_template"], method):
            raise ValueError("Cleanup endpoint has no observed compensating-operation semantics")
        ordered_slots = _ordered_path_slots(endpoint["path_template"])
        leaf_slot = ordered_slots[-1] if ordered_slots else None
        target_bindings = [binding for binding in bindings
                           if binding.get("location") == "path" and
                           binding.get("name") == leaf_slot]
        if not target_bindings:
            target_bindings = [binding for binding in bindings
                               if binding.get("location") in {"query", "json"} and
                               _strong_identifier(str(binding.get("name") or ""))]
        if not target_bindings or any(not binding.get("value_ref") for binding in target_bindings):
            raise ValueError("Cleanup target must use an exact observed resource reference")
        refs = {str(binding["value_ref"]) for binding in target_bindings}
        eligible = []
        for ref in refs:
            if ref not in graph.resources:
                raise ValueError("Cleanup target is not an observed resource")
            resource = graph.resource(ref)
            ref_bindings = [binding for binding in target_bindings
                            if str(binding.get("value_ref")) == ref]
            if not ref_bindings or any(not _slot_matches_field(
                    str(binding.get("name") or ""), resource["field"], endpoint["path_template"])
                    for binding in ref_bindings):
                raise ValueError("Cleanup target reference does not match the resource slot")
            creators = [row for row in resource.get("created_by", []) if row.get("actor") == actor]
            if not creators:
                raise ValueError("Cleanup target was not created by the same identity")
            if route_relationship(endpoint["path_template"], catalog.get(resource["source_endpoint"])["path_template"]) <= 0:
                raise ValueError("Cleanup target is unrelated to the compensating workflow")
            eligible.append(ref)
        return sorted(eligible)

    def cleanup_verification_intention(self, cleanup: dict[str, Any], catalog: SurfaceCatalog,
                                       graph: ObservationGraph) -> dict[str, Any] | None:
        """Build a deterministic exact-resource readback for an accepted cleanup."""
        targets = list(cleanup.get("resource_handles") or [])
        if cleanup.get("outcome") != "pending_verification" or len(targets) != 1:
            return None
        target = targets[0]
        if target not in graph.resources:
            return None
        original_path_bindings = {
            str(binding.get("name")): binding for binding in cleanup.get("bindings") or []
            if binding.get("location") == "path" and binding.get("value_ref")
        }
        candidates = [endpoint for endpoint in catalog.endpoints()
                      if "GET" in endpoint["methods"] and
                      _is_exact_resource_read(cleanup["path_template"], endpoint,
                                              graph.resource(target)["field"]) and
                      all(slot in original_path_bindings or
                          _slot_matches_field(slot, graph.resource(target)["field"],
                                              endpoint["path_template"])
                          for slot in endpoint["path_slots"]) and
                      len([slot for slot in endpoint["path_slots"]
                           if _slot_matches_field(slot, graph.resource(target)["field"],
                                                  endpoint["path_template"])]) == 1]
        if not candidates:
            return None
        endpoint = sorted(candidates, key=lambda row: row["path_template"])[0]
        verification_bindings = []
        for slot in _ordered_path_slots(endpoint["path_template"]):
            if _slot_matches_field(slot, graph.resource(target)["field"],
                                   endpoint["path_template"]):
                verification_bindings.append({"location": "path", "name": slot,
                                              "value_ref": target, "literal": "",
                                              "value_type": "reference"})
            else:
                verification_bindings.append({**original_path_bindings[slot], "name": slot})
        return {
            "endpoint": endpoint["id"], "method": "GET", "actor": cleanup["actor"],
            "bindings": verification_bindings,
        }

    def recovery_cleanup_intentions(self, catalog: SurfaceCatalog,
                                    graph: ObservationGraph) -> list[dict[str, Any]]:
        """Derive conservative same-actor compensation without another model decision."""
        intentions = []
        for obligation in self.outstanding():
            actor = str(obligation.get("actor") or "")
            for ref in obligation.get("created_resources") or []:
                if ref not in graph.resources:
                    continue
                candidates: list[tuple[dict[str, Any], str, str]] = []
                for endpoint in catalog.endpoints():
                    for method in sorted(set(endpoint["methods"]) & WRITE_METHODS,
                                         key=lambda value: (value != "DELETE", value)):
                        if (not cleanup_semantics(endpoint["path_template"], method) or
                                route_relationship(obligation["path_template"],
                                                   endpoint["path_template"]) <= 0):
                            continue
                        if len(endpoint["path_slots"]) == 1:
                            candidates.append((endpoint, method, "path"))
                        elif not endpoint["path_slots"]:
                            slots = [name for name in endpoint["query_slots"]
                                     if _strong_identifier(name)]
                            if len(slots) == 1:
                                candidates.append((endpoint, method, "query"))
                if not candidates:
                    continue
                endpoint, method, location = sorted(
                    candidates, key=lambda row: (row[1] != "DELETE", row[0]["path_template"]),
                )[0]
                name = endpoint["path_slots"][0] if location == "path" else next(
                    item for item in endpoint["query_slots"] if _strong_identifier(item))
                intention = {
                    "endpoint": endpoint["id"], "method": method, "actor": actor,
                    "bindings": [{"location": location, "name": name, "value_ref": ref,
                                  "literal": "", "value_type": "reference"}],
                }
                try:
                    self.authorize_cleanup(intention, catalog, graph)
                except ValueError:
                    continue
                intentions.append(intention)
        return intentions

    def record(self, *, action: str, result: dict[str, Any], catalog: SurfaceCatalog,
               graph: ObservationGraph, known_handles_before: set[str]) -> dict[str, Any]:
        request, observation = result["request"], result["observation"]
        endpoint = catalog.get(request["endpoint"])
        action_id = f"W-{len(self.actions) + 1:03d}"
        method, actor = request["method"], request["actor"]
        handles = self._strong_handles(graph, observation.get("resource_handles") or [])
        if method in READ_METHODS:
            if observation["status"] in {404, 410} and request.get("resource_refs"):
                requested = set(request["resource_refs"])
                for cleanup in self.actions:
                    targets = set(cleanup.get("resource_handles") or [])
                    if (cleanup.get("kind") != "cleanup" or cleanup.get("actor") != actor or
                            cleanup.get("outcome") != "pending_verification" or not targets or
                            len(targets) != 1 or
                            not targets.issubset(requested) or
                            not _is_exact_resource_read(
                                cleanup["path_template"], endpoint,
                                graph.resource(next(iter(targets)))["field"])):
                        continue
                    cleanup["outcome"] = "compensation_observed"
                    cleanup["verification_request_key"] = request["key"]
                    cleanup["verification_status"] = observation["status"]
                    for handle in sorted(targets):
                        graph.mark_cleanup(
                            handle, actor=actor, action_id=cleanup["id"],
                            request_key=str(cleanup.get("request_key") or ""),
                            status=int(cleanup["status"]),
                            verification_status=int(observation["status"]),
                        )
                        for creator in graph.resource(handle).get("created_by", []):
                            if creator.get("actor") == actor:
                                self._action(str(creator["action_id"]))["cleanup_status"] = \
                                    "compensation_observed"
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
                    dependency_values = self._value_keys(
                        graph, set(pending["known_handles_before"]) | set(pending["dependencies"]),
                    )
                    dependency_keys = self._value_keys(graph, pending["dependencies"])
                    correlated_handles: set[str] = set()
                    for group in observation.get("resource_groups") or []:
                        group_handles = {handle for handle in group if handle in graph.resources}
                        if self._value_keys(graph, group_handles) & dependency_keys:
                            correlated_handles.update(group_handles)
                    response_has_dependency = bool(correlated_handles)
                    prior_candidates = set(pending.get("candidate_resources") or [])
                    if prior_candidates:
                        confirmed = prior_candidates & handles & correlated_handles
                    else:
                        new_handles = handles - previous - set(pending["known_handles_before"])
                        new_handles = {handle for handle in new_handles & correlated_handles
                                       if (type(graph.resolve(handle)).__name__, str(graph.resolve(handle)))
                                       not in dependency_values}
                        new_handles = {handle for handle in new_handles
                                       if _matches_related_identifier(
                                           pending["path_template"], catalog,
                                           graph.resource(handle)["field"])}
                        confirmed = set()
                        if pending["dependencies"] and response_has_dependency:
                            pending["candidate_resources"] = sorted(new_handles)
                            pending["candidate_observations"] = 1 if new_handles else 0
                    for handle in sorted(confirmed):
                        graph.mark_created(
                            handle, actor=actor, action_id=pending["id"],
                            request_key=request["key"], basis_kind="correlated_repeated_observation",
                            dependencies=pending["dependencies"],
                        )
                    pending["created_resources"] = sorted(
                        set(pending["created_resources"]) | confirmed)
                    if confirmed:
                        pending["status"] = "resource_observed"
                        pending["candidate_observations"] = 2
                    linked.extend(sorted(confirmed))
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
            accepted = observation["status"] < 400
            row = {
                "id": action_id, "kind": "cleanup", "actor": actor,
                "endpoint": request["endpoint"], "method": method,
                "path_template": endpoint["path_template"], "status": observation["status"],
                "resource_handles": eligible,
                "bindings": list(request.get("bindings") or []),
                "request_key": request["key"],
                "outcome": "pending_verification" if accepted else "cleanup_failed",
            }
            self.actions.append(row)
            for handle in eligible:
                for creator in graph.resource(handle).get("created_by", []):
                    if creator.get("actor") == actor:
                        source = self._action(str(creator["action_id"]))
                        source["cleanup_action"] = action_id
                        source["cleanup_status"] = row["outcome"]
            return row

        dependencies = sorted(set(request.get("resource_refs") or []))
        direct = handles - known_handles_before - set(dependencies) \
            if observation["status"] in {200, 201} else set()
        direct = {handle for handle in direct
                  if _matches_related_identifier(endpoint["path_template"], catalog,
                                                 graph.resource(handle)["field"])}
        dependency_values = self._value_keys(graph, known_handles_before | set(dependencies))
        direct = {handle for handle in direct
                  if (type(graph.resolve(handle)).__name__, str(graph.resolve(handle))) not in dependency_values}
        row = {
            "id": action_id, "kind": "write", "actor": actor,
            "endpoint": request["endpoint"], "method": method,
            "path_template": endpoint["path_template"], "http_status": observation["status"],
            "dependencies": dependencies, "known_handles_before": sorted(known_handles_before),
            "created_resources": sorted(direct),
            "candidate_resources": [], "candidate_observations": 0,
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
