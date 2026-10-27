"""Deep target modeling: endpoints, authz matrix, workflows, trust boundaries."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import SCHEMA_TARGET_MODEL
from .core import read_json, research_dir, target_dir, utc_now, write_json

OBJECT_HINTS = {
    "order": "order",
    "orders": "order",
    "account": "account",
    "accounts": "account",
    "profile": "profile",
    "profiles": "profile",
    "user": "user",
    "users": "user",
    "flag": "feature_flag",
    "flags": "feature_flag",
    "project": "project",
    "projects": "project",
    "coupon": "coupon",
    "coupons": "coupon",
    "payment": "payment",
    "payments": "payment",
    "refund": "refund",
    "refunds": "refund",
    "webhook": "webhook",
    "webhooks": "webhook",
    "invoice": "invoice",
    "invoices": "invoice",
    "quote": "quote",
    "quotes": "quote",
    "application": "application",
    "applications": "application",
    "session": "session",
    "sessions": "session",
    "token": "token",
    "role": "role",
    "roles": "role",
    "org": "organization",
    "organization": "organization",
    "tenant": "tenant",
    "file": "file",
    "export": "export",
    "job": "job",
    "jobs": "job",
}

SIDE_EFFECTS = {
    "pay": "money",
    "payment": "money",
    "refund": "money",
    "coupon": "money",
    "quote": "money",
    "invoice": "money",
    "admin": "admin",
    "role": "admin",
    "export": "export",
    "webhook": "webhook",
    "callback": "webhook",
    "oauth": "identity",
    "auth": "identity",
    "session": "identity",
    "login": "identity",
    "invite": "identity",
}

PARAM_RE = re.compile(r"\$\{([A-Z][A-Za-z0-9_]*)\}")
PATH_ID_RE = re.compile(r"\{[^}]+\}")


def empty_model(platform: str, target: str) -> dict[str, Any]:
    return {
        "schema": SCHEMA_TARGET_MODEL,
        "platform": platform,
        "target": target,
        "updated_utc": utc_now(),
        "architecture": {
            "style": "unknown",
            "components": [],
            "trust_boundaries": [],
            "data_flows": [],
        },
        "endpoints": [],
        "actors": [],
        "objects": [],
        "authz_matrix": [],
        "workflows": [],
        "state_machines": [],
        "cross_feature": [],
        "notes": "Inferred from cases and surface files. Treat inferred entries as hypotheses until observed.",
    }


def model_path(platform: str, target: str) -> Path:
    return research_dir(platform, target) / "model.json"


def load_model(platform: str, target: str) -> dict[str, Any]:
    path = model_path(platform, target)
    if not path.is_file():
        return empty_model(platform, target)
    data = read_json(path)
    if data.get("schema") != SCHEMA_TARGET_MODEL:
        raise ValueError("Unsupported target model schema")
    return data


def save_model(model: dict[str, Any]) -> Path:
    model["updated_utc"] = utc_now()
    path = model_path(model["platform"], model["target"])
    write_json(path, model)
    return path


def normalize_path(path: str) -> str:
    cleaned = PARAM_RE.sub(r"{\1}", path.split("?")[0])
    return cleaned or path


def infer_object(path: str) -> str | None:
    parts = [part for part in path.lower().split("/") if part and not part.startswith("{")]
    for part in reversed(parts):
        if part in OBJECT_HINTS:
            return OBJECT_HINTS[part]
    return None


def infer_side_effect(method: str, path: str, category: str = "") -> str:
    blob = f"{method} {path} {category}".lower()
    for needle, effect in SIDE_EFFECTS.items():
        if needle in blob:
            return effect
    if method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
        return "write"
    return "read"


def id_locations(path: str, body: Any) -> list[str]:
    locations = []
    if "{" in path or "${" in path:
        locations.append("path")
    if "?" in path:
        locations.append("query")
    if isinstance(body, dict) and any(str(k).lower().endswith("id") or str(k).lower() in {"id", "owner", "tenant"} for k in body):
        locations.append("body")
    return locations or (["none"] if "${" not in path else ["path"])


def _endpoint_key(method: str, path: str) -> str:
    return method.upper() + " " + normalize_path(path)


def upsert_endpoint(model: dict[str, Any], endpoint: dict[str, Any]) -> None:
    key = _endpoint_key(endpoint["method"], endpoint["path"])
    for existing in model["endpoints"]:
        if _endpoint_key(existing["method"], existing["path"]) == key:
            for field in ("auth", "source", "confidence", "observed", "side_effect", "object_types", "id_locations", "case_id"):
                if endpoint.get(field) and not existing.get(field):
                    existing[field] = endpoint[field]
            if endpoint.get("observed"):
                existing["observed"] = True
                existing["confidence"] = "observed"
            return
    endpoint.setdefault("id", f"EP-{len(model['endpoints']) + 1:03d}")
    model["endpoints"].append(endpoint)


def upsert_object(model: dict[str, Any], object_type: str, operation: str, endpoint_id: str) -> None:
    if not object_type:
        return
    for obj in model["objects"]:
        if obj["type"] == object_type:
            ops = obj.setdefault("operations", {})
            ops.setdefault(operation, endpoint_id)
            return
    model["objects"].append(
        {
            "type": object_type,
            "id_parameter": object_type + "_id",
            "owner_field": "owner_id",
            "tenant_field": "tenant_id",
            "states": [],
            "sensitive_fields": [],
            "operations": {operation: endpoint_id},
        }
    )


def operation_from_endpoint(method: str, path: str) -> str:
    lowered = path.lower()
    method = method.upper()
    if "export" in lowered:
        return "export"
    if "share" in lowered or "invite" in lowered:
        return "share"
    if "job" in lowered or "async" in lowered:
        return "async"
    if method == "GET" and PATH_ID_RE.search(normalize_path(path)):
        return "detail"
    if method == "GET":
        return "list"
    if method in {"PUT", "PATCH"}:
        return "update"
    if method == "DELETE":
        return "delete"
    if method == "POST":
        return "create"
    return "other"


def ingest_cases(model: dict[str, Any], cases_dir: Path) -> int:
    added = 0
    if not cases_dir.is_dir():
        return 0
    import libbb

    for path in sorted(cases_dir.glob("*.json")):
        case = read_json(path)
        for step in libbb.steps_of(case):
            req = step.get("request") or {}
            method = str(req.get("method", "GET")).upper()
            raw_path = str(req.get("path", ""))
            if not raw_path.startswith("/"):
                continue
            object_type = infer_object(raw_path)
            endpoint = {
                "method": method,
                "path": normalize_path(raw_path),
                "auth": "token" if "Authorization" in (req.get("headers") or {}) else "unknown",
                "scopes": [],
                "object_types": [object_type] if object_type else [],
                "id_locations": id_locations(raw_path, req.get("body")),
                "side_effect": infer_side_effect(method, raw_path, str(case.get("category", ""))),
                "observed": False,
                "source": "case",
                "confidence": "documented",
                "case_id": case.get("id", path.stem),
                "invariant": case.get("invariant", ""),
                "category": case.get("category", "other"),
            }
            upsert_endpoint(model, endpoint)
            upsert_object(model, object_type or "", operation_from_endpoint(method, raw_path), endpoint.get("id", ""))
            added += 1
    return added


def ingest_surface(model: dict[str, Any], surface: dict[str, Any]) -> int:
    added = 0
    methods = surface.get("methods") or {}
    for path in surface.get("paths") or []:
        verbs = methods.get(path) or ["GET"]
        for method in verbs:
            object_type = infer_object(path)
            endpoint = {
                "method": str(method).upper(),
                "path": normalize_path(path),
                "auth": "unknown",
                "scopes": [],
                "object_types": [object_type] if object_type else [],
                "id_locations": id_locations(path, None),
                "side_effect": infer_side_effect(str(method), path),
                "observed": False,
                "source": "surface",
                "confidence": "inferred",
            }
            upsert_endpoint(model, endpoint)
            upsert_object(model, object_type or "", operation_from_endpoint(str(method), path), "")
            added += 1
    if surface.get("graphql_mentions"):
        model["architecture"]["style"] = "graphql" if model["architecture"]["style"] in {"unknown", "graphql"} else "mixed"
    elif model["architecture"]["style"] == "unknown":
        model["architecture"]["style"] = "api"
    return added


def ingest_config_actors(model: dict[str, Any], config: dict[str, Any]) -> None:
    actors = config.get("actors") or {}
    model["actors"] = []
    for ref, spec in actors.items():
        if isinstance(spec, dict):
            model["actors"].append(
                {
                    "ref": ref,
                    "role": spec.get("role", ""),
                    "privileges": spec.get("privileges", []),
                    "tenant": spec.get("tenant", ""),
                    "token_env": spec.get("token_env", ""),
                }
            )
        else:
            model["actors"].append({"ref": ref, "role": str(spec), "privileges": [], "tenant": "", "token_env": ""})
    if not model["actors"]:
        model["actors"] = [
            {"ref": "A", "role": "owner", "privileges": [], "tenant": "", "token_env": "BB_TOKEN_A"},
            {"ref": "B", "role": "other-user-or-tenant", "privileges": [], "tenant": "", "token_env": "BB_TOKEN_B"},
        ]


def rebuild_authz_matrix(model: dict[str, Any]) -> None:
    roles = [a["ref"] for a in model.get("actors") or []] + ["anon"]
    matrix = []
    for obj in model.get("objects") or []:
        for operation, endpoint_id in (obj.get("operations") or {}).items():
            row = {
                "object_type": obj["type"],
                "operation": operation,
                "endpoint_id": endpoint_id,
                "expected": {role: "deny" if role in {"B", "anon"} and operation != "list" else "allow" for role in roles},
                "observed": {},
                "gaps": [],
            }
            if "A" in row["expected"]:
                row["expected"]["A"] = "allow"
            if "anon" in row["expected"]:
                row["expected"]["anon"] = "deny"
            matrix.append(row)
    model["authz_matrix"] = matrix


def infer_trust_and_flows(model: dict[str, Any]) -> None:
    components = [
        {"id": "client", "name": "Client", "kind": "browser-or-api-client", "trust_zone": "untrusted"},
        {"id": "edge", "name": "Edge / API gateway", "kind": "gateway", "trust_zone": "perimeter"},
        {"id": "app", "name": "Application API", "kind": "service", "trust_zone": "trusted-app"},
    ]
    if any(ep.get("side_effect") == "money" for ep in model["endpoints"]):
        components.append({"id": "ledger", "name": "Ledger / payments", "kind": "service", "trust_zone": "high-value"})
    if any(ep.get("side_effect") == "webhook" for ep in model["endpoints"]):
        components.append({"id": "egress", "name": "Outbound fetch / webhooks", "kind": "egress", "trust_zone": "egress"})
    model["architecture"]["components"] = components
    model["architecture"]["trust_boundaries"] = [
        {"id": "TB-001", "from": "client", "to": "edge", "control": "TLS + authentication", "notes": "Caller is untrusted."},
        {"id": "TB-002", "from": "edge", "to": "app", "control": "authn identity, not object ownership", "notes": "Ownership must be enforced in the app, not assumed from routing."},
    ]
    if any(c["id"] == "ledger" for c in components):
        model["architecture"]["trust_boundaries"].append(
            {"id": "TB-003", "from": "app", "to": "ledger", "control": "server-side price and state", "notes": "Client amounts and skipped workflow steps must not move money."}
        )
    if any(c["id"] == "egress" for c in components):
        model["architecture"]["trust_boundaries"].append(
            {"id": "TB-004", "from": "app", "to": "egress", "control": "URL allowlist / signed callbacks", "notes": "Caller-controlled URLs cross a trust boundary."}
        )
    flows = []
    for endpoint in model["endpoints"]:
        data_class = endpoint.get("side_effect") or "read"
        flows.append(
            {
                "id": "DF-" + endpoint.get("id", "x"),
                "source": "client",
                "sink": "app",
                "data_class": data_class,
                "auth": endpoint.get("auth", "unknown"),
                "endpoint": endpoint.get("method", "") + " " + endpoint.get("path", ""),
            }
        )
    model["architecture"]["data_flows"] = flows[:80]


def infer_workflows(model: dict[str, Any]) -> None:
    money_eps = [ep for ep in model["endpoints"] if ep.get("side_effect") == "money"]
    if not money_eps:
        return
    existing = {wf.get("id") for wf in model.get("workflows") or []}
    if "WF-CHECKOUT" not in existing:
        model.setdefault("workflows", []).append(
            {
                "id": "WF-CHECKOUT",
                "name": "Checkout / payment",
                "states": ["draft", "quoted", "paid", "fulfilled", "refunded"],
                "transitions": [
                    {"from": "draft", "to": "quoted", "actor": "A", "guard": "server quote"},
                    {"from": "quoted", "to": "paid", "actor": "A", "guard": "captured amount == quote"},
                    {"from": "paid", "to": "fulfilled", "actor": "system", "guard": "paid"},
                    {"from": "paid", "to": "refunded", "actor": "A", "guard": "refund <= captured"},
                ],
                "invariants": [
                    "Client cannot set final price, currency, or tax.",
                    "Expired or replayed quotes cannot be captured.",
                    "Fulfillment requires payment.",
                    "Refund cannot exceed captured amount.",
                ],
                "money": True,
            }
        )
    if any("coupon" in (ep.get("path") or "") or "reward" in (ep.get("path") or "") for ep in model["endpoints"]):
        if "WF-REWARD" not in existing:
            model.setdefault("workflows", []).append(
                {
                    "id": "WF-REWARD",
                    "name": "One-time coupon or reward",
                    "states": ["available", "redeemed"],
                    "transitions": [{"from": "available", "to": "redeemed", "actor": "A", "guard": "single redeem"}],
                    "invariants": ["A one-time coupon, referral, trial, or credit stays one-time."],
                    "money": True,
                }
            )


def infer_cross_feature(model: dict[str, Any]) -> None:
    objects = [obj["type"] for obj in model.get("objects") or []]
    pairs = []
    interesting = [
        ("order", "payment"),
        ("order", "coupon"),
        ("user", "session"),
        ("account", "application"),
        ("project", "feature_flag"),
        ("order", "export"),
        ("webhook", "order"),
    ]
    for left, right in interesting:
        if left in objects and right in objects:
            pairs.append({"a": left, "b": right, "shared_object": left, "risk": "independent features sharing " + left + " may skip one feature's authorization"})
    graphql = any("graphql" in (ep.get("path") or "").lower() for ep in model["endpoints"])
    rest_objects = {obj for obj in objects if obj}
    if graphql and rest_objects:
        pairs.append({"a": "graphql", "b": "rest", "shared_object": ",".join(sorted(rest_objects)[:4]), "risk": "GraphQL node or nested resolver may skip the REST ownership guard"})
    model["cross_feature"] = pairs


def build_model(platform: str, target: str) -> dict[str, Any]:
    directory = target_dir(platform, target)
    config = read_json(directory / "target.json")
    model = load_model(platform, target)
    model["platform"] = platform
    model["target"] = target
    ingest_config_actors(model, config)
    ingest_cases(model, directory / "cases")
    surface_path = directory / "surface.json"
    if surface_path.is_file():
        ingest_surface(model, read_json(surface_path))
    host = urlsplit(str(config.get("base_url") or "")).hostname
    if host:
        model["architecture"]["components"] = model["architecture"].get("components") or []
    rebuild_authz_matrix(model)
    infer_trust_and_flows(model)
    infer_workflows(model)
    infer_cross_feature(model)
    if any("graphql" in (ep.get("path") or "").lower() for ep in model["endpoints"]):
        style = model["architecture"].get("style") or "unknown"
        model["architecture"]["style"] = "mixed" if style in {"api", "mixed"} else "graphql"
    elif model["architecture"].get("style") == "unknown" and model["endpoints"]:
        model["architecture"]["style"] = "api"
    return model


def record_observation(model: dict[str, Any], method: str, path: str, actor: str, status: int, effect: str) -> None:
    norm = normalize_path(path)
    for endpoint in model["endpoints"]:
        if endpoint["method"].upper() == method.upper() and normalize_path(endpoint["path"]) == norm:
            endpoint["observed"] = True
            endpoint["confidence"] = "observed"
            break
    object_type = infer_object(path)
    operation = operation_from_endpoint(method, path)
    observed = "allow" if status < 400 else "deny"
    for row in model.get("authz_matrix") or []:
        if row.get("object_type") == object_type and row.get("operation") == operation:
            row.setdefault("observed", {})[actor] = {"result": observed, "status": status, "effect": effect}
            expected = (row.get("expected") or {}).get(actor)
            if expected and expected != observed:
                gap = f"{actor} {operation} {object_type}: expected {expected}, observed {observed}"
                if gap not in row["gaps"]:
                    row["gaps"].append(gap)
