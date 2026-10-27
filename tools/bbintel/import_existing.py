"""Import existing cases and runs into research/ without modifying historical files."""
from __future__ import annotations

from typing import Any

from .core import read_json, target_dir, utc_now
from .hypothesis import empty_hypothesis, list_hypotheses, save_hypothesis
from .memory import rebuild_memory
from .model import build_model, save_model
from .scope import from_local_config, load_scope


def import_target(platform: str, target: str) -> dict[str, Any]:
    directory = target_dir(platform, target)
    if not (directory / "target.json").is_file():
        raise FileNotFoundError(platform + "/" + target)
    model = build_model(platform, target)
    model_path = save_model(model)
    scope = load_scope(platform, target)
    scope_source = "existing"
    if not scope:
        from_local_config(platform, target)
        scope_source = "seeded_from_target_json"
    created = _hypotheses_from_cases(platform, target, directory)
    memory = rebuild_memory(platform, target)
    return {
        "model": str(model_path),
        "endpoints": len(model.get("endpoints") or []),
        "objects": len(model.get("objects") or []),
        "hypotheses_from_cases": created,
        "scope": scope_source,
        "memory_entries": len(memory.get("entries") or []),
        "note": "Existing README, cases, runs, and reports were not modified.",
    }


def _hypotheses_from_cases(platform: str, target: str, directory) -> int:
    existing = {(h.get("title"), h.get("notes")) for h in list_hypotheses(platform, target)}
    cases_dir = directory / "cases"
    if not cases_dir.is_dir():
        return 0
    created = 0
    used = [h["id"] for h in list_hypotheses(platform, target)]
    from .core import next_id

    for path in sorted(cases_dir.glob("*.json")):
        case = read_json(path)
        title = case.get("title") or path.stem
        key = (title, "Imported from case " + path.name)
        if key in existing:
            continue
        ident = next_id(used, "H")
        used.append(ident)
        hyp = empty_hypothesis(platform, target, ident)
        hyp["title"] = title
        hyp["category"] = case.get("category") or "other"
        hyp["expected_behavior"] = case.get("invariant") or ""
        hyp["status"] = "untested"
        hyp["notes"] = "Imported from case " + path.name
        hyp["target_context"] = {"case_file": path.name, "actor": case.get("actor")}
        hyp["delta"] = _delta_from_category(str(case.get("category") or ""), path.name)
        hyp["in_scope"] = True
        save_hypothesis(hyp)
        created += 1
        existing.add(key)
    return created


def _delta_from_category(category: str, filename: str) -> str:
    name = filename.lower()
    if "method" in name:
        return "method_swap"
    if "nested" in name:
        return "nested_parent"
    if "export" in name:
        return "export_alternate"
    if "mass" in name:
        return "mass_assignment"
    if "oauth" in name:
        return "oauth_redirect"
    if "graphql" in name or "node" in name:
        return "graphql_node"
    if "ssrf" in name or "webhook" in name:
        return "ssrf_webhook"
    if "race" in name or "idempotency" in name:
        return "race_idempotency"
    if "skip" in name:
        return "skip_step"
    if "quote" in name:
        return "stale_quote"
    mapping = {
        "api-authz-hunter": "id_swap",
        "business-logic-hunter": "skip_step",
        "race-state-hunter": "race_idempotency",
        "graphql-api-hunter": "graphql_node",
        "ssrf-callback-hunter": "ssrf_webhook",
        "api-auth-session": "oauth_redirect",
        "api-input-contract": "mass_assignment",
    }
    return mapping.get(category, "id_swap")
