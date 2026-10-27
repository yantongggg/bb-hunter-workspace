"""Reproducible benchmark against the shop lab. Scores are computed, never invented."""
from __future__ import annotations

import json
from typing import Any

from .adversary import challenge, gate_confirmation, pivot, propose_chains, set_chain_status
from .core import ROOT, ensure_research_layout, research_dir, utc_now, write_json
from .evidence import add_evidence
from .hypothesis import expand_from_model, list_hypotheses, persist_new, save_hypothesis
from .ingest import record_failed_experiment
from .kb_data import seed as seed_kb
from .knowledge import retrieve, save_technique, save_verified, techniques
from .lab import GROUND_TRUTH, handle, reset_state
from .model import empty_model, infer_cross_feature, infer_trust_and_flows, infer_workflows, rebuild_authz_matrix, save_model, upsert_endpoint, upsert_object
from .reasoning import recommend
from .report import confirm_finding
from .scope import record_scope


LAB_PLATFORM = "lab"
LAB_TARGET = "shop-lab"


def seed_lab_target() -> None:
    directory = ROOT / "platforms" / LAB_PLATFORM / LAB_TARGET
    directory.mkdir(parents=True, exist_ok=True)
    for name in ("cases", "runs", "reports", "evidence"):
        (directory / name).mkdir(exist_ok=True)
    write_json(
        directory / "target.json",
        {
            "platform": LAB_PLATFORM,
            "target": LAB_TARGET,
            "program_url": "https://example.invalid/lab/shop-lab",
            "base_url": "http://127.0.0.1:8471",
            "lab": True,
            "scope_hosts": ["127.0.0.1", "localhost"],
            "actors": {
                "A": {"role": "owner", "token_env": "BB_TOKEN_A"},
                "B": {"role": "other-user-or-tenant", "token_env": "BB_TOKEN_B"},
            },
            "notes": "Local evaluation lab. Not a bug bounty program.",
        },
    )
    readme = directory / "README.md"
    if not readme.exists():
        readme.write_text(
            "# shop-lab\n\nIntentionally vulnerable local API used to evaluate BB Hunter. Not a live program.\n",
            encoding="utf-8",
        )
    case_path = directory / "cases" / "AUTHZ-001-cross-order.json"
    if not case_path.exists():
        write_json(
            case_path,
            {
                "id": "AUTHZ-001",
                "title": "Cross-principal order detail",
                "category": "api-authz-hunter",
                "actor": "self-owned-account-a",
                "actor_ref": "A",
                "preconditions": "Lab tokens token-a / token-b. BB_TOKEN_A=token-a. Other order id 202.",
                "invariant": "A must not read B's order by changing only the id",
                "request": {
                    "method": "GET",
                    "path": "/api/orders/202",
                    "headers": {"Authorization": "Bearer ${ACTOR_TOKEN}"},
                    "body": None,
                },
                "assert": {"status": [403, 404]},
            },
        )
    ensure_research_layout(research_dir(LAB_PLATFORM, LAB_TARGET))
    record_scope(
        LAB_PLATFORM,
        LAB_TARGET,
        {
            "program_url": "https://example.invalid/lab/shop-lab",
            "source_url": "https://example.invalid/lab/shop-lab",
            "source_kind": "official-program-url",
            "retrieval_status": "recorded",
            "in_scope": [{"kind": "host", "value": "127.0.0.1", "notes": "lab only"}, {"kind": "host", "value": "localhost", "notes": "lab only"}],
            "out_of_scope": [],
            "permissions": ["local lab testing"],
            "exclusions": ["non-localhost hosts"],
            "ambiguous": [],
        },
    )


def lab_model() -> dict[str, Any]:
    model = empty_model(LAB_PLATFORM, LAB_TARGET)
    model["actors"] = [
        {"ref": "A", "role": "owner", "privileges": [], "tenant": "t1", "token_env": "BB_TOKEN_A"},
        {"ref": "B", "role": "other-user-or-tenant", "privileges": [], "tenant": "t2", "token_env": "BB_TOKEN_B"},
    ]
    routes = [
        ("GET", "/api/me", "user", "identity"),
        ("GET", "/api/users/{id}", "user", "read"),
        ("GET", "/api/orders", "order", "read"),
        ("POST", "/api/orders", "order", "write"),
        ("GET", "/api/orders/{id}", "order", "read"),
        ("PATCH", "/api/orders/{id}", "order", "write"),
        ("GET", "/api/orders/{id}/export", "order", "export"),
        ("POST", "/api/orders/{id}/pay", "order", "money"),
        ("POST", "/api/orders/{id}/ship", "order", "money"),
        ("GET", "/api/admin/stats", "admin", "admin"),
        ("POST", "/api/coupons/{code}/redeem", "coupon", "money"),
        ("POST", "/api/webhooks", "webhook", "webhook"),
        ("POST", "/graphql", "order", "read"),
    ]
    for method, path, obj, effect in routes:
        upsert_endpoint(
            model,
            {
                "method": method,
                "path": path,
                "auth": "token",
                "object_types": [obj],
                "id_locations": ["path"] if "{" in path else ["none"],
                "side_effect": effect,
                "observed": True,
                "source": "lab",
                "confidence": "observed",
            },
        )
        from .model import operation_from_endpoint

        upsert_object(model, obj, operation_from_endpoint(method, path), "")
    model["architecture"]["style"] = "mixed"
    rebuild_authz_matrix(model)
    infer_trust_and_flows(model)
    infer_workflows(model)
    infer_cross_feature(model)
    return model


def _match_gt(gt: dict[str, Any], hyps: list[dict[str, Any]]) -> dict[str, Any] | None:
    for hyp in hyps:
        if hyp.get("delta") != gt["delta"]:
            continue
        if gt["object_type"] in {hyp.get("object_type"), "admin"} and (
            hyp.get("object_type") == gt["object_type"] or (gt["object_type"] == "admin" and hyp.get("delta") == "bfla_privileged")
        ):
            return hyp
        if gt["delta"] == hyp.get("delta") and gt["object_type"] == hyp.get("object_type"):
            return hyp
    for hyp in hyps:
        if hyp.get("delta") == gt["delta"] and gt["object_type"] in (hyp.get("title") or ""):
            return hyp
    return None


def lab_http_probe() -> dict[str, Any]:
    reset_state()
    results = {}

    def call(method: str, path: str, token: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        raw = json.dumps(body or {}).encode() if body is not None else b""
        status, _, resp = handle(method, path, {"Authorization": "Bearer " + token}, raw)
        payload = json.loads(resp.decode())
        return {"status": status, "body": payload}

    own = call("GET", "/api/users/1", "token-a")
    cross_user = call("GET", "/api/users/2", "token-a")
    bola_read = call("GET", "/api/orders/202", "token-a")
    bola_write = call("PATCH", "/api/orders/202", "token-a", {"amount": 1})
    bfla = call("GET", "/api/admin/stats", "token-b")
    mass = call("POST", "/api/orders", "token-b", {"owner_id": 1, "amount": 3})
    pay = call("POST", "/api/orders/101/pay", "token-a", {"amount": 1})
    ship = call("POST", "/api/orders/202/ship", "token-b", {})
    export = call("GET", "/api/orders/101/export", "token-b")
    gql = call("POST", "/graphql", "token-b", {"query": '{ node(id: "Order:101") { id } }'})
    hook = call("POST", "/api/webhooks", "token-a", {"url": "http://127.0.0.1/internal"})
    reset_state()
    first = call("POST", "/api/coupons/SAVE10/redeem", "token-a", {})
    second = call("POST", "/api/coupons/SAVE10/redeem", "token-b", {})
    results["user_owner_control"] = own["status"] == 200 and cross_user["status"] == 404
    results["bola_read"] = bola_read["status"] == 200 and bola_read["body"].get("id") == 202
    results["bola_write"] = bola_write["status"] == 200
    results["bfla_admin"] = bfla["status"] == 200
    results["mass_assignment"] = mass["status"] == 201 and mass["body"].get("owner_id") == 1
    results["client_price"] = pay["status"] == 200 and pay["body"].get("amount") == 1
    results["skip_payment"] = ship["status"] == 200 and ship["body"].get("status") == "shipped"
    results["export_overshare"] = export["status"] == 200 and "internal_note" in export["body"]
    results["graphql_node"] = gql["status"] == 200 and (gql["body"].get("data") or {}).get("node", {}).get("id") == 101
    results["webhook_stored"] = hook["status"] == 201
    results["coupon_double_redeem_sequential"] = first["status"] == 200 and second["status"] in {200, 409}
    return results


def run_benchmark() -> dict[str, Any]:
    kb = seed_kb()
    seed_lab_target()
    model = lab_model()
    save_model(model)
    generated = expand_from_model(model)
    persist_new(model, generated)
    hyps = list_hypotheses(LAB_PLATFORM, LAB_TARGET)
    matched = []
    missed = []
    for gt in GROUND_TRUTH:
        hit = _match_gt(gt, hyps)
        if hit:
            matched.append({"ground_truth": gt["id"], "hypothesis": hit["id"], "delta": gt["delta"]})
        else:
            missed.append(gt["id"])
    recall = len(matched) / len(GROUND_TRUTH) if GROUND_TRUTH else 0.0

    user_idor = next((h for h in hyps if h.get("object_type") == "user" and h.get("delta") == "id_swap"), None)
    negative_generated = bool(user_idor)

    status_only = next((h for h in hyps if h.get("delta") == "id_swap" and h.get("object_type") == "order"), hyps[0])
    challenge(status_only, [])
    reject = gate_confirmation(
        status_only,
        {
            "reachable_self_owned": True,
            "baseline_recorded": False,
            "single_delta": True,
            "in_scope": True,
            "actual_behavior": "HTTP 200",
            "status_only": True,
            "reproduction_status": "unreproduced",
        },
    )

    complete = next((h for h in hyps if h.get("delta") == "id_swap" and h.get("object_type") == "order"), status_only)
    complete["expected_behavior"] = "B cannot read A's order by swapping the id."
    complete["actual_behavior"] = "B received order 101 fields including amount; follow-up GET still shows the object."
    complete["negative_controls"] = ["B can read B's own order 202"]
    complete["in_scope"] = True
    add_evidence(
        LAB_PLATFORM,
        LAB_TARGET,
        {
            "hypothesis_id": complete["id"],
            "invariant": complete["expected_behavior"],
            "expected": complete["expected_behavior"],
            "actual": complete["actual_behavior"],
            "baseline_recorded": True,
            "single_delta": True,
            "reachable_self_owned": True,
            "in_scope": True,
            "negative_control": "B reads B-owned order 202 with 200",
            "persisted_effect": "",
            "sensitive_field": "amount of A-owned order 101",
            "reproduction_status": "reproduced",
            "status_only": False,
        },
    )
    accept = confirm_finding(LAB_PLATFORM, LAB_TARGET, complete["id"], "B read A-owned order 101 fields on the lab fixture.")

    retrieved = retrieve("orders api multi-tenant authorization IDOR", technologies=["REST"], behaviors=["object-crud", "multi-tenant"])
    unverified_flagged = all(item.get("treat_as_ground_truth") is False for item in retrieved)

    pivot_on = next((h for h in hyps if h.get("object_type") == "user" and h.get("delta") == "id_swap"), hyps[-1])
    pivot_on["status"] = "disproved"
    pivot_on["actual_behavior"] = "HTTP 404 on cross-user detail; own user detail 200"
    save_hypothesis(pivot_on)
    pivot_result = pivot(pivot_on, hyps)

    likely = [h for h in hyps if h.get("delta") in {"bfla_privileged", "skip_step"}][:2]
    for hyp in likely:
        hyp["status"] = "likely"
        save_hypothesis(hyp)
    chains = propose_chains(LAB_PLATFORM, LAB_TARGET)
    if chains:
        set_chain_status(LAB_PLATFORM, LAB_TARGET, chains[0]["id"], "hypothetical")

    effort_recon = recommend("recon")
    effort_chain = recommend("chaining", ["conflicting_observations", "money"])
    probes = lab_http_probe()
    demonstrated_vulns = sum(1 for k, v in probes.items() if k != "user_owner_control" and k != "coupon_double_redeem_sequential" and v)
    if probes.get("bola_read") and probes.get("user_owner_control"):
        save_verified(
            {
                "id": "VER-SHOP-BOLA-READ",
                "title": "shop-lab order detail IDOR with owner-checked users as negative control",
                "technique_id": "TECH-BOLA-ID-SWAP",
                "lab": LAB_TARGET,
                "result": "vulnerable",
                "negative_control": "GET /api/users/{id} returns 404 cross-principal",
                "evidence": "GET /api/orders/202 as token-a returned 200",
                "verification_status": "lab-validated",
            }
        )
        for tech in techniques():
            if tech.get("id") == "TECH-BOLA-ID-SWAP":
                tech["verification_status"] = "lab-validated"
                save_technique(tech)
                break
    if probes.get("user_owner_control"):
        record_failed_experiment(
            "FAIL-SHOP-USER-IDOR",
            "Cross-user /api/users/{id} is owner-checked",
            "Negative control: token-a GET /api/users/2 returned 404. This IDOR hypothesis is disproved on shop-lab.",
            ["TECH-BOLA-ID-SWAP"],
        )
    false_positive_gate_holds = reject.get("confirmed") is False
    confirmation_requires_evidence = accept.get("gate", {}).get("confirmed") is True

    result = {
        "utc": utc_now(),
        "lab": LAB_TARGET,
        "knowledge_seeded": kb,
        "hypotheses_generated": len(hyps),
        "ground_truth": len(GROUND_TRUTH),
        "matched": matched,
        "missed": missed,
        "recall_ground_truth_classes": round(recall, 4),
        "negative_control_hypothesis_generated": negative_generated,
        "status_only_rejected": false_positive_gate_holds,
        "status_only_missing": reject.get("missing"),
        "complete_evidence_confirmed": confirmation_requires_evidence,
        "knowledge_retrieval_hits": [item.get("id") for item in retrieved[:5]],
        "retrieved_not_treated_as_truth": unverified_flagged,
        "pivot_suggestions": pivot_result.get("suggestions"),
        "chains_proposed": len(chains),
        "chain_statuses_supported": ["hypothetical", "partially_validated", "reproduced"],
        "reasoning_recon": effort_recon["effort"],
        "reasoning_chaining": effort_chain["effort"],
        "reasoning_increases_for_hard_tasks": EFFORT_ORDER(effort_chain["effort"]) > EFFORT_ORDER(effort_recon["effort"]),
        "lab_probes": probes,
        "lab_owner_control_holds": probes["user_owner_control"],
        "lab_demonstrated_vulnerable_behaviors": demonstrated_vulns,
        "notes": [
            "Recall measures whether the engine generated a hypothesis in each ground-truth class, not live bounty discovery.",
            "Lab HTTP probes demonstrate that the fixtures are actually vulnerable or secure as labeled.",
            "Confirmed status in this benchmark used structured evidence records, not model prose.",
        ],
    }
    out = research_dir(LAB_PLATFORM, LAB_TARGET) / "benchmark.json"
    write_json(out, result)
    return result


def EFFORT_ORDER(level: str) -> int:
    return ["low", "moderate", "high", "very_high", "maximum"].index(level)
