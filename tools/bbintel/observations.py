"""Recursive Observation Graph with opaque handles and explicit inference labels."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any


MAX_DEPTH = 8
MAX_FACTS_PER_RESPONSE = 320
MAX_ARRAY_ITEMS = 40
_IDENTIFIER_NAME = re.compile(
    r"(?:^id$|(?:^|[_-])id$|uuid$|guid$|vin$|slug$|(?:^|[_-])ref(?:erence)?$|"
    r"number$|code$|username$|handle$|name$)", re.I,
)
_CAMEL_IDENTIFIER_NAME = re.compile(r"(?:Id|Key|Nonce)$")
_SECRET_NAME = re.compile(r"token|secret|password|cookie|authorization|session|api[_-]?key", re.I)
_STATE_NAME = re.compile(r"state|status|phase|stage", re.I)


def _pointer(parts: list[str]) -> str:
    return "/" + "/".join(part.replace("~", "~0").replace("/", "~1") for part in parts)


def _scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))


def _normalized_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def _hint_for(name: str, hints: list[dict[str, str]]) -> dict[str, str] | None:
    field = _normalized_name(name)
    for hint in hints:
        candidate = _normalized_name(hint.get("name"))
        if field == candidate:
            return hint
        # First-party clients often shorten `archiveFingerprint` to
        # `fingerprint` in a nested resource object. Require a substantial
        # suffix so ordinary fields such as name/code never match by accident.
        if min(len(field), len(candidate)) >= 8 and (field.endswith(candidate) or
                                                     candidate.endswith(field)):
            return hint
    return None


def _safe_identifier(name: str, value: Any, hints: list[dict[str, str]]) -> tuple[bool, dict[str, str] | None]:
    hint = _hint_for(name, hints)
    if (_SECRET_NAME.search(name) or
            not (hint or _IDENTIFIER_NAME.search(name) or _CAMEL_IDENTIFIER_NAME.search(name)) or
            isinstance(value, bool) or value is None):
        return False, None
    if isinstance(value, (int, float)):
        return True, hint
    return (isinstance(value, str) and 1 <= len(value) <= 160 and
            "\n" not in value), hint


class ObservationGraph:
    """Store observed facts, private handle values, and labelled inferences."""

    def __init__(self, *, expose_semantic_states: bool = False) -> None:
        self.facts: list[dict[str, Any]] = []
        self.resources: dict[str, dict[str, Any]] = {}
        self.relationships: list[dict[str, Any]] = []
        self._values: dict[str, Any] = {}
        self._fact_keys: set[tuple[str, str, str, str]] = set()
        self.expose_semantic_states = expose_semantic_states

    @staticmethod
    def _handle(endpoint_id: str, field: str, value: Any) -> str:
        # A handle follows the same observed identifier across collection/detail routes.
        # The endpoint-specific provenance stays on the resource row and facts.
        raw = json.dumps([field, value], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return "ref-" + hashlib.sha256(raw.encode()).hexdigest()[:16]

    def observe(self, *, actor: str, endpoint_id: str, method: str, path: str,
                status: int, response_text: str, request_key: str,
                legitimate_workflow: bool = False,
                identifier_hints: list[dict[str, str]] | None = None) -> dict[str, Any]:
        try:
            body = json.loads(response_text)
        except (TypeError, ValueError):
            body = None
        before_facts = len(self.facts)
        found_handles: list[str] = []
        resource_groups: list[list[str]] = []
        shapes: set[str] = set()
        semantic_states: list[dict[str, Any]] = []

        def walk(value: Any, parts: list[str], depth: int) -> set[str]:
            if len(self.facts) - before_facts >= MAX_FACTS_PER_RESPONSE or depth > MAX_DEPTH:
                return set()
            if isinstance(value, dict):
                shapes.add(_pointer(parts) + ":object")
                direct_handles: set[str] = set()
                for key, child in list(value.items())[:80]:
                    if isinstance(key, str):
                        child_handles = walk(child, [*parts, key], depth + 1)
                        if _scalar(child):
                            direct_handles.update(child_handles)
                if direct_handles:
                    resource_groups.append(sorted(direct_handles))
                return direct_handles
            if isinstance(value, list):
                shapes.add(_pointer(parts) + ":array")
                for index, child in enumerate(value[:MAX_ARRAY_ITEMS]):
                    walk(child, [*parts, str(index)], depth + 1)
                return set()
            if not _scalar(value):
                return set()
            field = parts[-1] if parts else "$"
            pointer = _pointer(parts) if parts else "/"
            secret_like = bool(_SECRET_NAME.search(field))
            if (self.expose_semantic_states and _STATE_NAME.search(field) and not secret_like and
                    isinstance(value, (str, int, float, bool)) and not isinstance(value, float) and
                    len(str(value)) <= 80 and "\n" not in str(value)):
                semantic_states.append({"json_pointer": pointer, "field": field, "value": value})
            key = (actor, endpoint_id, pointer, type(value).__name__)
            if key not in self._fact_keys:
                self._fact_keys.add(key)
                self.facts.append({
                    "id": "fact-" + hashlib.sha256(json.dumps([actor, endpoint_id, pointer, len(self.facts)]).encode()).hexdigest()[:14],
                    "kind": "observed", "actor": actor, "endpoint": endpoint_id,
                    "method": method, "path": path, "json_pointer": pointer,
                    "field": field, "value_type": "null" if value is None else type(value).__name__,
                    "secret_like": secret_like, "status": int(status), "request_key": request_key,
                })
            safe, hint = _safe_identifier(field, value, identifier_hints or [])
            if not safe:
                return set()
            handle = self._handle(endpoint_id, field, value)
            self._values[handle] = value
            row = self.resources.setdefault(handle, {
                "handle": handle, "kind": "inferred_identifier", "field": field,
                "value_type": type(value).__name__, "source_endpoint": endpoint_id,
                "source_pointer": pointer, "associated_actors": [], "seen_by": [],
                "ownership": "unknown", "basis": [], "created_by": [],
                "workflow_dependencies": [], "cleanup": [],
                "binding_hints": [], "recognition_basis": [],
            })
            basis = ("catalog_slot" if hint else "identifier_shape")
            if basis not in row["recognition_basis"]:
                row["recognition_basis"].append(basis)
            if hint and hint not in row["binding_hints"]:
                row["binding_hints"].append(dict(hint))
            if actor not in row["seen_by"]:
                row["seen_by"].append(actor)
            if legitimate_workflow and actor != "anonymous" and actor not in row["associated_actors"]:
                row["associated_actors"].append(actor)
                row["basis"].append({"kind": "inferred_association", "actor": actor,
                                     "request_key": request_key,
                                     "reason": "identifier appeared in an authenticated legitimate workflow"})
            found_handles.append(handle)
            return {handle}

        if body is not None:
            walk(body, [], 0)
        unique_handles = sorted(set(found_handles))
        for left_index, left in enumerate(unique_handles):
            for right in unique_handles[left_index + 1:]:
                relation = {"kind": "co_observed", "left": left, "right": right,
                            "endpoint": endpoint_id, "request_key": request_key,
                            "confidence": "inferred"}
                if relation not in self.relationships and len(self.relationships) < 500:
                    self.relationships.append(relation)
        return {
            "json_kind": "array" if isinstance(body, list) else "object" if isinstance(body, dict) else
                         "scalar" if body is not None else "non_json",
            "field_count": len(self.facts) - before_facts,
            "resource_handles": unique_handles,
            "resource_groups": resource_groups[:MAX_ARRAY_ITEMS],
            "shape_paths": sorted(shapes)[:80],
            "semantic_states": semantic_states[:40],
        }

    def mark_created(self, handle: str, *, actor: str, action_id: str, request_key: str,
                     basis_kind: str, dependencies: list[str] | None = None) -> None:
        """Record workflow provenance without converting association into ownership."""
        row = self.resources.get(handle)
        if row is None:
            raise ValueError("Unknown observed resource handle")
        if basis_kind not in {"observed_write_response", "correlated_repeated_observation"}:
            raise ValueError("Invalid workflow creation basis")
        provenance = {"actor": actor, "action_id": action_id, "request_key": request_key,
                      "basis": basis_kind}
        if provenance not in row["created_by"]:
            row["created_by"].append(provenance)
        if actor not in row["associated_actors"]:
            row["associated_actors"].append(actor)
        for dependency in dependencies or []:
            relation = {"action_id": action_id, "resource_ref": dependency,
                        "kind": "workflow_dependency"}
            if relation not in row["workflow_dependencies"]:
                row["workflow_dependencies"].append(relation)

    def mark_cleanup(self, handle: str, *, actor: str, action_id: str, request_key: str,
                     status: int, verification_status: int) -> None:
        row = self.resources.get(handle)
        if row is None:
            raise ValueError("Unknown observed resource handle")
        row["cleanup"].append({"actor": actor, "action_id": action_id,
                               "request_key": request_key, "status": int(status),
                               "verification_status": int(verification_status)})

    def resolve(self, handle: str) -> Any:
        if handle not in self._values:
            raise ValueError("Unknown observed resource handle")
        return self._values[handle]

    def resource(self, handle: str) -> dict[str, Any]:
        if handle not in self.resources:
            raise ValueError("Unknown observed resource handle")
        return dict(self.resources[handle])

    def counterpart(self, handle: str, actor: str) -> str | None:
        source = self.resource(handle)
        candidates = []
        for other_handle, row in self.resources.items():
            if other_handle == handle:
                continue
            if (row["source_endpoint"] == source["source_endpoint"] and
                    row["source_pointer"] == source["source_pointer"] and
                    row["field"] == source["field"] and actor in row["associated_actors"]):
                candidates.append(other_handle)
        return sorted(candidates)[0] if candidates else None

    def prompt_view(self, *, max_resources: int = 100, max_facts: int = 120) -> dict[str, Any]:
        resources = []
        for row in sorted(self.resources.values(), key=lambda item: item["handle"])[:max_resources]:
            resources.append({key: row.get(key, []) if key in {
                "created_by", "workflow_dependencies", "cleanup", "binding_hints",
                "recognition_basis",
            } else row.get(key) for key in (
                "handle", "kind", "field", "value_type", "source_endpoint",
                "source_pointer", "associated_actors", "seen_by", "ownership",
                "created_by", "workflow_dependencies", "cleanup",
                "binding_hints", "recognition_basis",
            )})
        facts = [{key: row[key] for key in (
            "id", "kind", "actor", "endpoint", "method", "json_pointer",
            "field", "value_type", "secret_like", "status",
        )} for row in self.facts[-max_facts:]]
        return {"resources": resources, "facts": facts,
                "relationships": self.relationships[-80:]}

    def to_dict(self) -> dict[str, Any]:
        """Persist only prompt-safe metadata; private scalar values stay in memory."""
        return {"schema": "bbintel.observation_graph.v1", **self.prompt_view(max_resources=1000, max_facts=1000)}

    def private_checkpoint(self) -> dict[str, Any]:
        """Return restart state for a chmod-0600 local vault, never model context."""
        return {
            "schema": "bbintel.observation_graph.private.v1",
            "expose_semantic_states": self.expose_semantic_states,
            "facts": self.facts,
            "resources": self.resources,
            "relationships": self.relationships,
            "values": self._values,
        }

    def restore_private_checkpoint(self, value: dict[str, Any]) -> None:
        """Restore a trusted local vault while rechecking its bounded shape."""
        if (not isinstance(value, dict) or
                value.get("schema") != "bbintel.observation_graph.private.v1"):
            raise ValueError("Invalid Observation Graph checkpoint")
        facts = value.get("facts")
        resources = value.get("resources")
        relationships = value.get("relationships")
        values = value.get("values")
        if (not isinstance(facts, list) or len(facts) > 10000 or
                not isinstance(resources, dict) or len(resources) > 5000 or
                not isinstance(relationships, list) or len(relationships) > 5000 or
                not isinstance(values, dict) or len(values) > 5000):
            raise ValueError("Observation Graph checkpoint exceeds bounds")
        if set(resources) != set(values):
            raise ValueError("Observation Graph checkpoint handle set is inconsistent")
        for handle, scalar in values.items():
            if (not isinstance(handle, str) or not handle.startswith("ref-") or
                    not _scalar(scalar) or isinstance(scalar, str) and
                    (len(scalar) > 160 or "\n" in scalar)):
                raise ValueError("Observation Graph checkpoint contains an unsafe value")
        self.facts = facts
        self.resources = resources
        self.relationships = relationships
        self._values = values
        self.expose_semantic_states = bool(value.get("expose_semantic_states"))
        self._fact_keys = {
            (str(row.get("actor") or ""), str(row.get("endpoint") or ""),
             str(row.get("json_pointer") or ""),
             "NoneType" if row.get("value_type") == "null" else
             str(row.get("value_type") or ""))
            for row in facts if isinstance(row, dict)
        }
