"""Draft case JSON from a hypothesis. Does not execute HTTP."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .core import target_dir
from .hypothesis import load_hypothesis

CATEGORY_ASSERT = {
    "id_swap": {"status": [403, 404]},
    "method_swap": {"status": [403, 404, 405]},
    "bfla_privileged": {"status": [401, 403, 404]},
    "tenant_isolation": {"status": [403, 404]},
    "skip_step": {"status": [400, 403, 409]},
    "stale_quote": {"status": [400, 403, 409]},
    "race_idempotency": {"status": [200, 201, 409]},
    "ssrf_webhook": {"status": [400, 403]},
    "oauth_redirect": {"status": [400, 403]},
    "mass_assignment": {"status": [400, 403]},
}


def draft_case(platform: str, target: str, hypothesis_id: str) -> dict[str, Any]:
    hyp = load_hypothesis(platform, target, hypothesis_id)
    path = (hyp.get("target_context") or {}).get("endpoint") or "/REPLACE_RESOURCE/${BB_TEST_OTHER_OBJECT_ID}"
    method = (hyp.get("target_context") or {}).get("method") or "GET"
    if hyp.get("delta") in {"method_swap"}:
        method = "PATCH"
    if hyp.get("delta") in {"skip_step", "stale_quote", "race_idempotency", "mass_assignment", "ssrf_webhook"}:
        method = "POST"
    case = {
        "id": hypothesis_id.replace("H-", "CASE-"),
        "title": hyp.get("title") or hypothesis_id,
        "category": hyp.get("category") or "other",
        "actor": "self-owned-account-b",
        "actor_ref": "B",
        "preconditions": "Self-owned A/B fixtures. One delta versus a recorded baseline. Edit the path before execute.",
        "invariant": hyp.get("expected_behavior") or "Security invariant from the hypothesis.",
        "hypothesis_id": hypothesis_id,
        "request": {
            "method": method,
            "path": path if str(path).startswith("/") else "/REPLACE_RESOURCE/${BB_TEST_OTHER_OBJECT_ID}",
            "headers": {"Authorization": "Bearer ${ACTOR_TOKEN}"},
            "body": None,
        },
        "assert": CATEGORY_ASSERT.get(hyp.get("delta") or "", {"status": [401, 403, 404]}),
    }
    if hyp.get("delta") == "race_idempotency":
        case["race"] = True
        case["category"] = "race-state-hunter"
    return case


def write_draft_case(platform: str, target: str, hypothesis_id: str) -> Path:
    case = draft_case(platform, target, hypothesis_id)
    directory = target_dir(platform, target) / "cases"
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory / (hypothesis_id + ".json")
    if dest.exists():
        raise FileExistsError(str(dest))
    dest.write_text(json.dumps(case, indent=2) + "\n", encoding="utf-8")
    return dest
