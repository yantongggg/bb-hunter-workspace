"""Turn static Surface Catalog provenance into bounded dynamic experiment leads."""
from __future__ import annotations

from typing import Any


_STATIC_SOURCE_TYPES = {"javascript", "openapi", "source", "catalog"}


def _risk_signals(endpoint: dict[str, Any], method: str) -> list[str]:
    path = str(endpoint.get("path_template") or "").lower()
    fields = {str(value).lower() for value in [
        *(endpoint.get("path_slots") or []),
        *(endpoint.get("query_slots") or []),
        *(endpoint.get("body_slots") or []),
    ]}
    signals = []
    if any(part in path for part in ("/admin", "/internal", "/manage", "/privileged")):
        signals.append("privileged path")
    if any(part in path for part in ("/graphql", "/ws", "websocket", "/socket")):
        signals.append("alternate protocol or resolver")
    if any(part in path for part in ("export", "job", "worker", "queue", "report")):
        signals.append("alternate or background execution")
    if method in {"POST", "PUT", "PATCH", "DELETE"}:
        signals.append("state-changing operation")
    if any(any(word in field for word in ("owner", "user", "account", "tenant", "role",
                                           "price", "verified", "permission"))
           for field in fields):
        signals.append("security-sensitive binding")
    return signals


def source_runtime_leads(catalog: Any, attempted: list[dict[str, Any]],
                         *, limit: int = 12) -> list[dict[str, Any]]:
    """Rank source-derived, unattempted surfaces without treating them as findings."""
    if not 1 <= limit <= 50:
        raise ValueError("source-runtime lead limit must be 1 to 50")
    attempted_keys = {(str(row.get("endpoint") or ""),
                       str(row.get("method") or "").upper()) for row in attempted}
    leads = []
    for endpoint in catalog.endpoints():
        source_refs = [row for row in endpoint.get("sources") or []
                       if row.get("type") in _STATIC_SOURCE_TYPES]
        if not source_refs:
            continue
        for method in endpoint.get("methods") or ["GET"]:
            method = str(method).upper()
            if (str(endpoint["id"]), method) in attempted_keys:
                continue
            signals = _risk_signals(endpoint, method)
            score = 0.1 + sum({
                "privileged path": 0.5,
                "alternate protocol or resolver": 0.45,
                "alternate or background execution": 0.3,
                "state-changing operation": 0.3,
                "security-sensitive binding": 0.35,
            }[signal] for signal in signals)
            leads.append({
                "endpoint": endpoint["id"],
                "method": method,
                "path_template": endpoint["path_template"],
                "priority": round(min(1.0, score), 3),
                "risk_signals": signals or ["source-derived surface"],
                "source_refs": source_refs,
                "claim_type": "INFERRED",
                "finding_evidence": False,
                "experiment_objective": (
                    "Establish runtime reachability, then compare the precise actor, resource, "
                    "operation, version, permissions, and interface invariant."
                ),
            })
    return sorted(leads, key=lambda row: (-row["priority"], row["path_template"],
                                          row["method"]))[:limit]
