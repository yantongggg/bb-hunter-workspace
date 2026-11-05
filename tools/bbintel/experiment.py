"""Scoped executor for model intentions drawn from the Surface Catalog."""
from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any, Callable
from urllib.parse import urlencode

import libbb

from .auth_context import AuthContextStore
from .observations import ObservationGraph
from .surface import SurfaceCatalog


_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
_FORBIDDEN = re.compile(r"token|secret|password|cookie|authorization|api[_-]?key|host", re.I)
_IDENTIFIER_TARGET = re.compile(
    r"(?:^id$|(?:^|[_-])id$|uuid$|guid$|vin$|(?:^|[_-])ref(?:erence)?$|number$|code$)",
    re.I,
)
_CAMEL_IDENTIFIER_TARGET = re.compile(r"Id$")
_ORDINARY_CODE_OR_NUMBER = re.compile(r"^(?:postalCode|phoneNumber|verificationCode)$", re.I)
_READ_METHODS = {"GET", "HEAD", "OPTIONS"}


def _identifier_target(name: str) -> bool:
    return bool(_IDENTIFIER_TARGET.search(name) or _CAMEL_IDENTIFIER_TARGET.search(name))


class ExperimentExecutor:
    """Resolve bounded intentions without exposing HTTP or credentials to the model."""

    def __init__(self, *, base_url: str, platform: str, target: str, lab: bool,
                 catalog: SurfaceCatalog, graph: ObservationGraph,
                 auth: AuthContextStore, allow_writes: bool = False,
                 allow_literals: bool = True, timeout: float = 12,
                 before_request: Callable[[dict[str, Any], bool], Any] | None = None,
                 after_request: Callable[[Any, dict[str, Any], dict[str, Any] | None,
                                          BaseException | None], None] | None = None):
        libbb.require_base(base_url, lab=lab)
        self.base_url = base_url.rstrip("/")
        self.platform = platform
        self.target = target
        self.lab = lab
        self.catalog = catalog
        self.graph = graph
        self.auth = auth
        self.allow_writes = allow_writes
        self.allow_literals = allow_literals
        self.timeout = timeout
        self.before_request = before_request
        self.after_request = after_request
        self.attempted: set[str] = set()
        self.attempted_mutations: set[str] = set()
        self.request_count = 0
        self.state_epoch = 0

    def _value(self, binding: dict[str, Any]) -> Any:
        ref = binding.get("value_ref")
        literal = binding.get("literal")
        value_type = binding.get("value_type")
        if value_type == "reference":
            if not isinstance(ref, str):
                raise ValueError("Invalid resource reference")
            if not ref or literal != "":
                raise ValueError("A reference binding needs one observed reference")
            return self.graph.resolve(ref)
        if ref != "" or value_type not in {"string", "integer", "number", "boolean", "null"}:
            raise ValueError("A literal binding cannot contain a resource reference")
        if not self.allow_literals or not isinstance(literal, str) or len(literal) > 160 or any(
                character in literal for character in "\r\n\0"):
            raise ValueError("Unsafe literal binding")
        if value_type == "string":
            if "://" in literal:
                raise ValueError("Literal URLs are not allowed in model-selected workflows")
            return literal
        if value_type == "integer":
            if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})", literal):
                raise ValueError("Invalid integer literal")
            return int(literal)
        if value_type == "number":
            try:
                value = float(literal)
            except ValueError as exc:
                raise ValueError("Invalid number literal") from exc
            if not math.isfinite(value) or abs(value) > 1_000_000_000:
                raise ValueError("Unsafe number literal")
            return value
        if value_type == "boolean":
            if literal not in {"true", "false"}:
                raise ValueError("Invalid boolean literal")
            return literal == "true"
        if literal not in {"", "null"}:
            raise ValueError("Invalid null literal")
        return None

    def prepare(self, intention: dict[str, Any], *, replay: bool = False) -> dict[str, Any]:
        if not isinstance(intention, dict):
            raise ValueError("Experiment intention must be an object")
        endpoint = self.catalog.get(str(intention.get("endpoint") or ""))
        method = str(intention.get("method") or "").upper()
        actor = str(intention.get("actor") or "")
        bindings = intention.get("bindings") or []
        if method not in endpoint["methods"] or actor not in {*self.auth.actors(), "anonymous"}:
            raise ValueError("Experiment leaves the observed endpoint, method, or identity surface")
        if method not in _READ_METHODS and not self.allow_writes:
            raise ValueError("State-changing methods require explicit self-owned write authorization")
        if actor == "anonymous" and method not in _READ_METHODS:
            raise ValueError("Anonymous state-changing experiments are not authorized")
        if not isinstance(bindings, list) or len(bindings) > 16:
            raise ValueError("Invalid experiment bindings")
        path_values: dict[str, Any] = {}
        query_values: dict[str, Any] = {}
        body_values: dict[str, Any] = {}
        refs: list[str] = []
        path_refs: list[str] = []
        target_binding_count = 0
        target_ref_count = 0
        for binding in bindings:
            if not isinstance(binding, dict) or set(binding) != {
                    "location", "name", "value_ref", "literal", "value_type"}:
                raise ValueError("Malformed experiment binding")
            location, name = binding["location"], binding["name"]
            if location not in {"path", "query", "json"} or not isinstance(name, str) or not _NAME.fullmatch(name) or _FORBIDDEN.search(name):
                raise ValueError("Unsafe experiment binding")
            allowed = {"path": endpoint["path_slots"], "query": endpoint["query_slots"],
                       "json": endpoint["body_slots"]}[location]
            if name not in allowed:
                raise ValueError("Experiment uses an unobserved endpoint slot")
            bucket = {"path": path_values, "query": query_values, "json": body_values}[location]
            if name in bucket:
                raise ValueError("Duplicate experiment binding")
            bucket[name] = self._value(binding)
            is_target = location == "path" or (
                not endpoint["path_slots"] and location in {"query", "json"} and
                _identifier_target(name) and not _ORDINARY_CODE_OR_NUMBER.fullmatch(name)
            )
            if is_target:
                target_binding_count += 1
            if binding["value_ref"]:
                refs.append(binding["value_ref"])
                if is_target:
                    target_ref_count += 1
                if location == "path":
                    path_refs.append(binding["value_ref"])
        if set(path_values) != set(endpoint["path_slots"]):
            raise ValueError("Every path slot must be bound exactly once")
        if method not in _READ_METHODS:
            if target_ref_count != target_binding_count:
                raise ValueError("State-changing targets require observed resource references")
            for ref in refs:
                associated = set(self.graph.resource(ref).get("associated_actors") or [])
                if actor not in associated:
                    raise ValueError("State-changing references must belong to the same actor workflow")
            for ref in path_refs:
                associated = set(self.graph.resource(ref).get("associated_actors") or [])
                if associated & (set(self.auth.actors()) - {actor}):
                    raise ValueError("State-changing targets must be exclusive to the same actor workflow")
        path = endpoint["path_template"]
        for name in endpoint["path_slots"]:
            value = urllib_quote(path_values[name])
            path = path.replace("{" + name + "}", value)
        if query_values:
            path += "?" + urlencode(sorted((name, _string(value)) for name, value in query_values.items()))
        libbb.check_path(path)
        body = body_values or None
        # The durable epoch distinguishes a legitimate transition in a new
        # state from replay of the same write after a crash in the old state.
        epoch = self.state_epoch
        request_key = hashlib.sha256(json.dumps(
            [method, actor, path, body, epoch], ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode()).hexdigest()
        mutation_key = hashlib.sha256(json.dumps(
            [method, actor, path, body], ensure_ascii=False, sort_keys=True,
            separators=(",", ":"),
        ).encode()).hexdigest()
        if request_key in self.attempted and not replay:
            raise ValueError("Repeated experiment")
        if method not in _READ_METHODS and mutation_key in self.attempted_mutations and not replay:
            raise ValueError("Repeated state-changing experiment")
        return {"key": request_key, "endpoint": endpoint["id"], "method": method,
                "actor": actor, "path": path, "body": body, "bindings": bindings,
                "resource_refs": sorted(set(refs)), "mutation_key": mutation_key}

    def execute(self, intention: dict[str, Any], *, replay: bool = False,
                legitimate_workflow: bool | None = None) -> dict[str, Any]:
        request = self.prepare(intention, replay=replay)
        return self.execute_prepared(request, replay=replay,
                                     legitimate_workflow=legitimate_workflow)

    def execute_prepared(self, request: dict[str, Any], *, replay: bool = False,
                         legitimate_workflow: bool | None = None) -> dict[str, Any]:
        """Execute a validated request, allowing callers to journal it first."""
        ticket = self.before_request(request, replay) if self.before_request else None
        self.request_count += 1
        try:
            response = libbb.http_exchange(
                self.base_url, request["method"], request["path"],
                self.auth.headers_for(request["actor"]), request["body"], self.timeout,
                platform=self.platform, target=self.target, lab=self.lab,
            )
        except BaseException as exc:
            if self.after_request:
                self.after_request(ticket, request, None, exc)
            raise
        if not replay:
            self.attempted.add(request["key"])
            if request["method"] not in _READ_METHODS:
                self.attempted_mutations.add(request["mutation_key"])
        if legitimate_workflow is None:
            foreign = False
            for ref in request["resource_refs"]:
                associated = self.graph.resource(ref)["associated_actors"]
                if associated and request["actor"] not in associated:
                    foreign = True
            legitimate_workflow = (request["actor"] != "anonymous" and request["method"] in _READ_METHODS and
                                   not foreign and response["status"] < 400)
        profile = self.graph.observe(
            actor=request["actor"], endpoint_id=request["endpoint"], method=request["method"],
            path=request["path"], status=response["status"], response_text=response["text"],
            request_key=request["key"], legitimate_workflow=bool(legitimate_workflow),
            identifier_hints=self.catalog.binding_hints(),
        )
        self.catalog.mark_observed(request["endpoint"], request["method"], response["status"], request["actor"])
        result = {
            "request": {key: request[key] for key in (
                "key", "endpoint", "method", "actor", "path", "bindings", "resource_refs",
            )},
            "observation": {
                "status": response["status"], "duration_ms": response["duration_ms"],
                "response_bytes_capped": response["response_bytes_capped"],
                "response_sha256": response["response_sha256"],
                "response_header_names": response["response_header_names"], **profile,
            },
            "_response_text": response["text"],
        }
        if request["method"] not in _READ_METHODS and response["status"] < 400:
            self.state_epoch += 1
        if self.after_request:
            self.after_request(ticket, request, result, None)
        return result


def urllib_quote(value: Any) -> str:
    from urllib.parse import quote
    return quote(_string(value), safe="")


def _string(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    return str(value)
