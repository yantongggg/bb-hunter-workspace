"""Generic deterministic comparator using the same catalog and executor context."""
from __future__ import annotations

from typing import Any

from .workflow import route_relationship


_RISKY_WORKFLOW_WORDS = {
    "auth", "login", "signup", "password", "email", "phone", "verify", "unlock",
    "upload", "picture", "video", "coupon", "comment", "status", "reset", "token",
}
_CLEANUP_WORDS = {"delete", "remove", "cancel", "return", "rollback", "revoke", "archive", "cleanup"}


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


def _binding(location: str, name: str, *, ref: str = "", literal: str = "",
             value_type: str = "reference") -> dict[str, str]:
    return {"location": location, "name": name, "value_ref": ref,
            "literal": literal, "value_type": value_type}


def _matches(slot: str, field: str) -> bool:
    left, right = slot.lower().replace("_", ""), field.lower().replace("_", "")
    return left == right or left == "id" or left.endswith("id") and right.endswith("id")


def _root(name: str) -> str:
    value = name.lower().replace("_", "").replace("-", "")
    for suffix in ("identifier", "reference", "uuid", "guid", "code", "number", "id"):
        if value.endswith(suffix) and len(value) > len(suffix):
            return value[:-len(suffix)]
    return value


def _literal_for(name: str) -> tuple[str, str] | None:
    lower = name.lower()
    if any(word in lower for word in ("quantity", "count", "repeats", "limit")):
        return "1", "integer"
    if lower.startswith(("is_", "has_")) or lower in {"force", "enabled", "active", "repeat"}:
        return "false", "boolean"
    if any(word in lower for word in ("label", "title", "content", "description", "details", "note", "name")):
        return "phase31-local-test", "string"
    return None


def _attempted(context: dict[str, Any], endpoint: str, actor: str, method: str | None = None) -> bool:
    return any(row.get("endpoint") == endpoint and row.get("actor") == actor and
               (method is None or row.get("method") == method)
               for row in context.get("attempted_experiments") or [])


def _resource_for(slot: str, actor: str, resources: list[dict[str, Any]],
                  endpoints: dict[str, dict[str, Any]], *, created_only: bool = False) -> dict[str, Any] | None:
    root = _root(slot)
    choices = []
    for resource in resources:
        if actor not in resource.get("associated_actors", []):
            continue
        if created_only and not any(row.get("actor") == actor for row in resource.get("created_by", [])):
            continue
        if not _matches(slot, str(resource.get("field") or "")):
            continue
        source = endpoints.get(str(resource.get("source_endpoint") or ""), {})
        path = str(source.get("path_template") or "").lower().replace("_", "").replace("-", "")
        choices.append((root not in path if root else True, resource["handle"], resource))
    return sorted(choices, key=lambda row: (row[0], row[1]))[0][2] if choices else None


def _workflow_bindings(workflow: dict[str, Any], actor: str, resources: list[dict[str, Any]],
                       endpoints: dict[str, dict[str, Any]], *, created_only: bool = False) -> list[dict[str, str]] | None:
    bindings: list[dict[str, str]] = []
    for location, key in (("path", "path_slots"), ("query", "query_slots"), ("json", "body_slots")):
        for slot in workflow.get(key) or []:
            resource = _resource_for(slot, actor, resources, endpoints, created_only=created_only)
            if resource:
                bindings.append(_binding(location, slot, ref=resource["handle"]))
                continue
            literal = _literal_for(slot)
            if location == "path" or (location == "json" and literal is None):
                return None
            if literal:
                bindings.append(_binding(location, slot, literal=literal[0], value_type=literal[1]))
    return bindings


class DeterministicResearchPlanner:
    """Enumerate safe observations and cross-identity substitutions without hidden truth."""

    decision_source = "deterministic"

    def __init__(self) -> None:
        self.invocations: list[dict] = []
        self._submitted: set[str] = set()

    def decide(self, context: dict[str, Any]) -> dict[str, Any]:
        endpoints = context.get("endpoints") or []
        endpoint_by_id = {row["id"]: row for row in endpoints}
        actors = [row["actor"] for row in context.get("identities") or []]
        decisions = context.get("recent_decisions") or []
        resources = context.get("observation_graph", {}).get("resources") or []
        by_handle = {row["handle"]: row for row in resources}
        phase = context.get("phase", "research")
        workflows = context.get("first_party_workflows") or []
        workflow_state = context.get("workflow_state") or {}

        if phase == "cleanup":
            options = []
            for obligation in workflow_state.get("outstanding_cleanup") or []:
                actor = obligation.get("actor")
                for workflow in workflows:
                    words = set(workflow["path_template"].lower().replace("_", "/").split("/"))
                    if not words & _CLEANUP_WORDS:
                        continue
                    bindings = _workflow_bindings(workflow, actor, resources, endpoint_by_id,
                                                  created_only=True)
                    if bindings and any(binding["value_ref"] for binding in bindings):
                        score = len(words & _CLEANUP_WORDS)
                        options.append((-score, workflow["path_template"], actor, workflow, bindings))
            if options:
                _, _, actor, workflow, bindings = sorted(options)[0]
                return {**_base("Use a first-party compensating workflow on the creating identity's resource"),
                        "action": "cleanup", "candidate": _empty_candidate(),
                        "experiment": {"endpoint": workflow["endpoint"], "method": workflow["method"],
                                       "actor": actor, "bindings": bindings}}
            return {**_base("No discovered cleanup operation can safely bind a self-created resource"),
                    "action": "stop", "experiment": _empty_experiment(), "candidate": _empty_candidate()}

        if phase == "workflow_bootstrap":
            safe = []
            for workflow in workflows:
                path_words = set(workflow["path_template"].lower().replace("_", "/").split("/"))
                if (workflow["method"] != "POST" or not workflow.get("body_slots") or
                        path_words & _RISKY_WORKFLOW_WORDS or workflow.get("path_slots")):
                    continue
                roots = [_root(slot) for slot in workflow.get("body_slots") or []]
                dependency_routes = [row for row in endpoints if "GET" in row.get("methods", []) and
                                     not row.get("path_slots") and any(root and root in
                                     row["path_template"].lower().replace("_", "").replace("-", "")
                                     for root in roots)]
                unresolved = [slot for slot in workflow.get("body_slots") or []
                              if _literal_for(slot) is None and not any(
                                  _root(slot) in row["path_template"].lower().replace("_", "").replace("-", "")
                                  for row in dependency_routes)]
                if not unresolved:
                    safe.append((workflow["path_template"], workflow, dependency_routes))
            if not safe:
                return {**_base("No bounded first-party resource-creation workflow is currently resolvable"),
                        "action": "stop", "experiment": _empty_experiment(), "candidate": _empty_candidate()}
            _, workflow, dependency_routes = sorted(safe, key=lambda row: row[0])[0]
            created = workflow_state.get("created_resources_by_actor") or {}
            actor = next((name for name in actors if not created.get(name)), None)
            if actor is None:
                return {**_base("Both identities now have self-created resources; begin adaptive research"),
                        "action": "stop", "experiment": _empty_experiment(), "candidate": _empty_candidate()}

            pending = next((row for row in reversed(workflow_state.get("recent_actions") or [])
                            if row.get("kind") == "write" and row.get("actor") == actor and
                            row.get("status") == "awaiting_verification"), None)
            if pending:
                related = [row for row in workflow.get("related_read_endpoints") or []
                           if not endpoint_by_id.get(row["endpoint"], {}).get("path_slots")]
                if related:
                    endpoint = endpoint_by_id[related[0]["endpoint"]]
                    return {**_base("Repeat the legitimate collection after the write to establish new references"),
                            "action": "experiment", "candidate": _empty_candidate(),
                            "experiment": {"endpoint": endpoint["id"], "method": "GET",
                                           "actor": actor, "bindings": []}}

            bindings = _workflow_bindings(workflow, actor, resources, endpoint_by_id)
            if bindings is None:
                for endpoint in dependency_routes:
                    if not _attempted(context, endpoint["id"], actor, "GET"):
                        return {**_base("Observe a first-party workflow input before creating state"),
                                "action": "experiment", "candidate": _empty_candidate(),
                                "experiment": {"endpoint": endpoint["id"], "method": "GET",
                                               "actor": actor, "bindings": []}}
                return {**_base("Required first-party workflow inputs remain unavailable"),
                        "action": "stop", "experiment": _empty_experiment(), "candidate": _empty_candidate()}

            related = [row for row in workflow.get("related_read_endpoints") or []
                       if not endpoint_by_id.get(row["endpoint"], {}).get("path_slots")]
            baseline = (endpoint_by_id[related[0]["endpoint"]]
                        if related and not any(_attempted(context, row["endpoint"], actor, "GET")
                                               for row in related) else None)
            if baseline:
                return {**_base("Record the actor's baseline collection before one ordinary write"),
                        "action": "experiment", "candidate": _empty_candidate(),
                        "experiment": {"endpoint": baseline["id"], "method": "GET",
                                       "actor": actor, "bindings": []}}
            return {**_base("Create one ordinary self-owned resource through the observed first-party workflow"),
                    "action": "experiment", "candidate": _empty_candidate(),
                    "experiment": {"endpoint": workflow["endpoint"], "method": workflow["method"],
                                   "actor": actor, "bindings": bindings}}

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
        created_handles = {handle for handles in
                           (workflow_state.get("created_resources_by_actor") or {}).values()
                           for handle in handles}
        for endpoint in endpoints:
            if "GET" not in endpoint.get("methods", []) or not endpoint.get("path_slots"):
                continue
            for resource in resources:
                if created_handles and resource["handle"] not in created_handles:
                    continue
                source = endpoint_by_id.get(str(resource.get("source_endpoint") or ""), {})
                if (resource.get("created_by") and source and
                        route_relationship(source.get("path_template", ""), endpoint["path_template"]) <= 0):
                    continue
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
                                                         "value_ref": resource["handle"], "literal": "",
                                                         "value_type": "reference"}]}}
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
