#!/usr/bin/env python3
"""BB Hunter research intelligence CLI. Stdlib only. No HTTP unless a subcommand says so."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bbintel.adversary import challenge, gate_confirmation, list_chains, pivot, propose_chains, record_observation, set_chain_status
from bbintel.cases import write_draft_case
from bbintel.core import PLATFORMS, read_json, require_platform, require_slug, research_dir
from bbintel.dashboard import overview, render_text, target_metrics
from bbintel.deepseek_reviewer import (
    DEFAULT_MODEL,
    DeepSeekClient,
    default_hypothesis_review_path,
    hypothesis_review_bundle,
    load_review_bundle,
    matching_hypothesis_review,
    save_review,
    setup_key_interactive,
    validate_synthetic_receipt,
)
from bbintel.deepseek_automation import (
    automation_paths,
    automation_status,
    bootstrap_automation,
    install_automation,
    macos_notify,
    run_from_config,
    run_sweep,
    uninstall_automation,
)
from bbintel.evaluate import run_benchmark
from bbintel.evidence import add_evidence, for_hypothesis, merge_for_gate
from bbintel.hypothesis import (expand_from_model, list_hypotheses, load_hypothesis,
                                persist_new, route_research_queue, search_hypotheses)
from bbintel.import_existing import import_target
from bbintel.ingest import classify_source, extract_technique_stub, ingest_source, mark_reproduced, mark_validated, record_failed_experiment, review_and_promote
from bbintel.investigator import run_lab
from bbintel.kb_data import seed as seed_kb
from bbintel.knowledge import retrieve, stats as knowledge_stats
from bbintel.memory import rebuild_memory, search_memory
from bbintel.model import build_model, load_model, save_model
from bbintel.reasoning import recommend, record_effectiveness
from bbintel.report import confirm_finding, list_findings
from bbintel.review_queue import notify_pending, preflight
from bbintel.review_server import serve
from bbintel.visual_evidence import add_visual, list_visual
from bbintel.scope import check_base_url, fetch_and_record, from_local_config, load_scope, record_scope
from bbintel.session import advance, resume, set_role, start_session


def _json(obj: object) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def _pt(ns: argparse.Namespace) -> tuple[str, str]:
    return require_platform(ns.platform), require_slug(ns.target, "target")


def main() -> None:
    parser = argparse.ArgumentParser(description="BB Hunter research intelligence")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Real metrics from files on disk")
    p_target = sub.add_parser("target-status")
    p_target.add_argument("--platform", required=True, choices=PLATFORMS)
    p_target.add_argument("--target", required=True)

    p_coverage = sub.add_parser("coverage", help="Inspect source-to-runtime closure coverage")
    p_coverage.add_argument("--platform", required=True, choices=PLATFORMS)
    p_coverage.add_argument("--target", required=True)
    p_coverage.add_argument("--gaps", action="store_true", help="Show only open proof gaps")

    p_investigate = sub.add_parser("investigate-lab", help="Resume bounded owned-resource lab investigation")
    p_investigate.add_argument("--target", required=True)
    p_investigate.add_argument("--max-probes", type=int, default=8)
    p_investigate.add_argument("--planner", choices=("deterministic", "codex"), default="deterministic")
    p_investigate.add_argument("--validate", action="store_true", help="Run lab controls and evidence gate")

    p_binary = sub.add_parser("binary-inspect", help="Inspect an authorized local CTF ELF")
    p_binary.add_argument("--path", required=True, type=Path)
    p_binary.add_argument("--function")

    p_reason = sub.add_parser("reason", help="Vendor-agnostic effort recommendation")
    p_reason.add_argument("--task", required=True)
    p_reason.add_argument("--signal", action="append", default=[])
    p_reason.add_argument("--profile", choices=("low", "moderate", "high", "very_high", "maximum"))
    p_reason.add_argument("--outcome")
    p_reason.add_argument("--deeper-helped", choices=("yes", "no", "unknown"))

    p_deepseek = sub.add_parser("deepseek", help="Independent DeepSeek adversarial reviewer")
    deepseek_sub = p_deepseek.add_subparsers(dest="deepseek_cmd", required=True)
    deepseek_sub.add_parser("setup-key", help="Securely prompt into macOS Keychain")
    ping = deepseek_sub.add_parser("ping", help="Harmless API connectivity test")
    ping.add_argument("--model", default=DEFAULT_MODEL)
    ping.add_argument("--timeout", type=float, default=60.0)
    balance = deepseek_sub.add_parser("balance", help="Check API balance availability without inference")
    balance.add_argument("--model", default=DEFAULT_MODEL)
    balance.add_argument("--timeout", type=float, default=60.0)
    review_file = deepseek_sub.add_parser("review-file", help="Review an explicit sanitized JSON bundle")
    review_file.add_argument("--from-file", type=Path, required=True)
    review_file.add_argument("--output", type=Path, required=True)
    review_file.add_argument("--model", default=DEFAULT_MODEL)
    review_file.add_argument("--timeout", type=float, default=300.0)
    review_hypothesis = deepseek_sub.add_parser(
        "review-hypothesis", help="Review one canonical hypothesis after the synthetic gate"
    )
    review_hypothesis.add_argument("--platform", required=True, choices=PLATFORMS)
    review_hypothesis.add_argument("--target", required=True)
    review_hypothesis.add_argument("--hypothesis", required=True)
    review_hypothesis.add_argument("--synthetic-receipt", type=Path, required=True)
    review_hypothesis.add_argument("--approve-external-transfer", action="store_true")
    review_hypothesis.add_argument("--model", default=DEFAULT_MODEL)
    review_hypothesis.add_argument("--timeout", type=float, default=300.0)
    review_hypothesis.add_argument("--force", action="store_true", help="Create a fresh advisory review")
    sweep = deepseek_sub.add_parser("sweep", help="Review all changed or stale mature candidates once")
    sweep.add_argument("--synthetic-receipt", type=Path, required=True)
    sweep.add_argument("--approve-external-transfer", action="store_true")
    sweep.add_argument("--model", default=DEFAULT_MODEL)
    sweep.add_argument("--timeout", type=float, default=300.0)
    sweep.add_argument("--force", action="store_true")
    automation_run = deepseek_sub.add_parser("automation-run", help=argparse.SUPPRESS)
    automation_run.add_argument("--config", type=Path, required=True)
    automation = deepseek_sub.add_parser("automation", help="Manage the native macOS background reviewer")
    automation_sub = automation.add_subparsers(dest="automation_cmd", required=True)
    automation_bootstrap = automation_sub.add_parser("bootstrap")
    automation_bootstrap.add_argument("--interval", type=int, default=300)
    automation_bootstrap.add_argument("--model", default=DEFAULT_MODEL)
    automation_bootstrap.add_argument("--timeout", type=float, default=300.0)
    automation_bootstrap.add_argument("--approve-external-transfer", action="store_true")
    automation_install = automation_sub.add_parser("install")
    automation_install.add_argument("--synthetic-receipt", type=Path, required=True)
    automation_install.add_argument("--interval", type=int, default=300)
    automation_install.add_argument("--model", default=DEFAULT_MODEL)
    automation_install.add_argument("--approve-external-transfer", action="store_true")
    automation_sub.add_parser("status")
    automation_sub.add_parser("uninstall")

    p_scope = sub.add_parser("scope")
    scope_sub = p_scope.add_subparsers(dest="scope_cmd", required=True)
    for name in ("show", "from-config"):
        sp = scope_sub.add_parser(name)
        sp.add_argument("--platform", required=True, choices=PLATFORMS)
        sp.add_argument("--target", required=True)
    rec = scope_sub.add_parser("record")
    rec.add_argument("--platform", required=True, choices=PLATFORMS)
    rec.add_argument("--target", required=True)
    rec.add_argument("--from-file", type=Path)
    rec.add_argument("--program-url", default="")
    rec.add_argument("--host", action="append", default=[])
    fetch = scope_sub.add_parser("fetch")
    fetch.add_argument("--platform", required=True, choices=PLATFORMS)
    fetch.add_argument("--target", required=True)
    fetch.add_argument("--url")
    chk = scope_sub.add_parser("check")
    chk.add_argument("--platform", required=True, choices=PLATFORMS)
    chk.add_argument("--target", required=True)
    chk.add_argument("--host", required=True)

    p_model = sub.add_parser("model")
    model_sub = p_model.add_subparsers(dest="model_cmd", required=True)
    for name in ("build", "show"):
        sp = model_sub.add_parser(name)
        sp.add_argument("--platform", required=True, choices=PLATFORMS)
        sp.add_argument("--target", required=True)

    p_h = sub.add_parser("hypotheses")
    h_sub = p_h.add_subparsers(dest="h_cmd", required=True)
    for name in ("expand", "list"):
        sp = h_sub.add_parser(name)
        sp.add_argument("--platform", required=True, choices=PLATFORMS)
        sp.add_argument("--target", required=True)
    queue = h_sub.add_parser("queue")
    queue.add_argument("--platform", required=True, choices=PLATFORMS)
    queue.add_argument("--target", required=True)
    queue.add_argument("--active-limit", type=int, default=5)
    queue.add_argument("--exploration-slots", type=int)
    queue.add_argument("--request-budget", type=int, default=10)
    show = h_sub.add_parser("show")
    show.add_argument("--platform", required=True, choices=PLATFORMS)
    show.add_argument("--target", required=True)
    show.add_argument("--id", required=True)
    ch = h_sub.add_parser("challenge")
    ch.add_argument("--platform", required=True, choices=PLATFORMS)
    ch.add_argument("--target", required=True)
    ch.add_argument("--id", required=True)
    obs = h_sub.add_parser("observe")
    obs.add_argument("--platform", required=True, choices=PLATFORMS)
    obs.add_argument("--target", required=True)
    obs.add_argument("--id", required=True)
    obs.add_argument("--summary", required=True)
    obs.add_argument("--actual", default="")
    obs.add_argument("--supports", action="store_true")
    obs.add_argument("--contradicts", action="store_true")
    obs.add_argument("--matches-fp", action="store_true")
    pv = h_sub.add_parser("pivot")
    pv.add_argument("--platform", required=True, choices=PLATFORMS)
    pv.add_argument("--target", required=True)
    pv.add_argument("--id", required=True)
    sr = h_sub.add_parser("search")
    sr.add_argument("--platform", required=True, choices=PLATFORMS)
    sr.add_argument("--target", required=True)
    sr.add_argument("--query", required=True)

    p_c = sub.add_parser("chains")
    c_sub = p_c.add_subparsers(dest="c_cmd", required=True)
    for name in ("propose", "list"):
        sp = c_sub.add_parser(name)
        sp.add_argument("--platform", required=True, choices=PLATFORMS)
        sp.add_argument("--target", required=True)
    cs = c_sub.add_parser("set-status")
    cs.add_argument("--platform", required=True, choices=PLATFORMS)
    cs.add_argument("--target", required=True)
    cs.add_argument("--id", required=True)
    cs.add_argument("--status", required=True, choices=("hypothetical", "partially_validated", "reproduced"))
    cs.add_argument("--demonstrated-impact", default="")

    p_s = sub.add_parser("session")
    s_sub = p_s.add_subparsers(dest="s_cmd", required=True)
    for name in ("start", "resume", "advance"):
        sp = s_sub.add_parser(name)
        sp.add_argument("--platform", required=True, choices=PLATFORMS)
        sp.add_argument("--target", required=True)
        if name == "advance":
            sp.add_argument("--force", action="store_true")
    role = s_sub.add_parser("role")
    role.add_argument("--platform", required=True, choices=PLATFORMS)
    role.add_argument("--target", required=True)
    role.add_argument("--role", required=True, choices=("researcher", "skeptic", "validator"))
    role.add_argument("--status", required=True)
    role.add_argument("--notes", default="")

    p_e = sub.add_parser("evidence")
    e_sub = p_e.add_subparsers(dest="e_cmd", required=True)
    addp = e_sub.add_parser("add")
    addp.add_argument("--platform", required=True, choices=PLATFORMS)
    addp.add_argument("--target", required=True)
    addp.add_argument("--hypothesis", required=True)
    addp.add_argument("--from-file", type=Path, required=True)
    gate = e_sub.add_parser("gate")
    gate.add_argument("--platform", required=True, choices=PLATFORMS)
    gate.add_argument("--target", required=True)
    gate.add_argument("--hypothesis", required=True)

    p_f = sub.add_parser("finding")
    f_sub = p_f.add_subparsers(dest="f_cmd", required=True)
    conf = f_sub.add_parser("confirm")
    conf.add_argument("--platform", required=True, choices=PLATFORMS)
    conf.add_argument("--target", required=True)
    conf.add_argument("--hypothesis", required=True)
    conf.add_argument("--demonstrated-impact", default="")
    fl = f_sub.add_parser("list")
    fl.add_argument("--platform", required=True, choices=PLATFORMS)
    fl.add_argument("--target", required=True)
    pre = f_sub.add_parser("preflight")
    pre.add_argument("--platform", required=True, choices=PLATFORMS)
    pre.add_argument("--target", required=True)
    pre.add_argument("--finding", required=True)
    srv = f_sub.add_parser("serve", help="Run the accept/drop review dashboard")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8765)
    srv.add_argument("--workspace", type=Path, default=None, help="checkout whose platforms/ data to review (default: this one)")
    srv.add_argument("--allow-host", action="append", default=[], help="extra Host header value, e.g. mac.tailnet.ts.net:8765")

    p_v = sub.add_parser("visual")
    v_sub = p_v.add_subparsers(dest="v_cmd", required=True)
    va = v_sub.add_parser("add", help="Attach a screenshot or recording to a hypothesis")
    va.add_argument("--platform", required=True, choices=PLATFORMS)
    va.add_argument("--target", required=True)
    va.add_argument("--hypothesis", required=True)
    va.add_argument("--file", type=Path, required=True)
    va.add_argument("--step", required=True, help="reproduction step this capture shows")
    va.add_argument("--caption", default="")
    va.add_argument("--redacted-reviewed", action="store_true", help="confirm tokens, cookies and PII are redacted")
    vl = v_sub.add_parser("list")
    vl.add_argument("--platform", required=True, choices=PLATFORMS)
    vl.add_argument("--target", required=True)
    vl.add_argument("--hypothesis", default="")

    p_k = sub.add_parser("knowledge")
    k_sub = p_k.add_subparsers(dest="k_cmd", required=True)
    k_sub.add_parser("seed")
    k_sub.add_parser("stats")
    kr = k_sub.add_parser("retrieve")
    kr.add_argument("--query", required=True)
    kr.add_argument("--tech", action="append", default=[])
    kr.add_argument("--behavior", action="append", default=[])
    ks = k_sub.add_parser("ingest-source")
    ks.add_argument("--title", required=True)
    ks.add_argument("--url", required=True)
    ks.add_argument("--kind", default="publication")
    ks.add_argument("--published", default="")
    kc = k_sub.add_parser("classify")
    kc.add_argument("--id", required=True)
    kc.add_argument("--classification", required=True)
    kc.add_argument("--applicability", default="")
    ke = k_sub.add_parser("extract")
    ke.add_argument("--source", required=True)
    ke.add_argument("--from-file", type=Path, required=True)
    kf = k_sub.add_parser("fail")
    kf.add_argument("--id", required=True)
    kf.add_argument("--title", required=True)
    kf.add_argument("--reason", required=True)

    p_m = sub.add_parser("memory")
    m_sub = p_m.add_subparsers(dest="m_cmd", required=True)
    for name in ("rebuild", "search"):
        sp = m_sub.add_parser(name)
        sp.add_argument("--platform", required=True, choices=PLATFORMS)
        sp.add_argument("--target", required=True)
        if name == "search":
            sp.add_argument("--query", required=True)

    p_i = sub.add_parser("import-target")
    p_i.add_argument("--platform", required=True, choices=PLATFORMS)
    p_i.add_argument("--target", required=True)

    p_case = sub.add_parser("case-from-hypothesis")
    p_case.add_argument("--platform", required=True, choices=PLATFORMS)
    p_case.add_argument("--target", required=True)
    p_case.add_argument("--id", required=True)

    sub.add_parser("evaluate", help="Run the shop-lab benchmark")

    args = parser.parse_args()
    try:
        _dispatch(args)
    except (ValueError, RuntimeError, FileNotFoundError, FileExistsError) as exc:
        print("error:", exc, file=sys.stderr)
        sys.exit(2)


def _dispatch(args: argparse.Namespace) -> None:
    if args.cmd == "status":
        print(render_text(overview()))
        return
    if args.cmd == "target-status":
        _json(target_metrics(*_pt(args)))
        return
    if args.cmd == "coverage":
        platform, target = _pt(args)
        coverage = read_json(research_dir(platform, target) / "coverage.json")
        _json(coverage.get("gaps", []) if args.gaps else coverage)
        return
    if args.cmd == "investigate-lab":
        if args.planner == "codex":
            from bbintel.agent_runner import CodexPlanner
            planner = CodexPlanner()
        else:
            planner = None
        state = run_lab("lab", require_slug(args.target, "target"), max_probes=args.max_probes,
                        planner=planner, validate=args.validate)
        _json({"phase": state["phase"], "observations": len(state["observations"]),
               "candidates": state["candidates"], "dead_ends": state["dead_ends"],
               "probes_this_invocation": state.get("probes_this_invocation", 0),
               "decisions": state.get("decisions", []),
               "hypothesis_revisions": state.get("hypothesis_revisions", []),
               "planner_invocations": state.get("planner_invocations", []),
               "validation_results": state.get("validation_results", {})})
        return
    if args.cmd == "binary-inspect":
        from bbintel.binary_research import inspect_elf, inspect_function
        _json(inspect_function(args.path, args.function) if args.function else inspect_elf(args.path))
        return
    if args.cmd == "reason":
        rec = recommend(args.task, args.signal, args.profile)
        if args.outcome:
            helped = None if args.deeper_helped in {None, "unknown"} else args.deeper_helped == "yes"
            rec = record_effectiveness(rec, args.outcome, helped)
        _json(rec)
        return
    if args.cmd == "deepseek":
        if args.deepseek_cmd == "setup-key":
            _json(setup_key_interactive())
            return
        if args.deepseek_cmd == "automation":
            if args.automation_cmd == "bootstrap":
                client = DeepSeekClient(model=args.model, timeout=args.timeout)
                _json(bootstrap_automation(
                    workspace=Path(__file__).resolve().parents[1],
                    client=client,
                    interval_seconds=args.interval,
                    approve_external_transfer=args.approve_external_transfer,
                ))
            elif args.automation_cmd == "install":
                _json(install_automation(
                    workspace=Path(__file__).resolve().parents[1],
                    synthetic_receipt=args.synthetic_receipt,
                    interval_seconds=args.interval,
                    model=args.model,
                    approve_external_transfer=args.approve_external_transfer,
                ))
            elif args.automation_cmd == "status":
                _json(automation_status())
            else:
                _json(uninstall_automation())
            return
        if args.deepseek_cmd == "automation-run":
            _json(run_from_config(args.config))
            return
        client = DeepSeekClient(model=args.model, timeout=args.timeout)
        if args.deepseek_cmd == "ping":
            _json(client.ping())
            return
        if args.deepseek_cmd == "balance":
            _json(client.balance())
            return
        if args.deepseek_cmd == "review-file":
            bundle = load_review_bundle(args.from_file)
            review = client.review(bundle)
            path = save_review(args.output, review)
            _json({"saved": str(path), "review": review})
            return
        if args.deepseek_cmd == "sweep":
            if not args.approve_external_transfer:
                raise ValueError(
                    "sweep sends sanitized candidate data to DeepSeek; "
                    "pass --approve-external-transfer"
                )
            validate_synthetic_receipt(args.synthetic_receipt, expected_model=client.model)
            state_path = automation_paths(Path.home())["state"]
            _json(run_sweep(
                Path(__file__).resolve().parents[1],
                state_path=state_path,
                client=client,
                notify=macos_notify,
                synthetic_receipt=args.synthetic_receipt,
                force=args.force,
            ))
            return
        if not args.approve_external_transfer:
            raise ValueError(
                "review-hypothesis sends sanitized candidate data to DeepSeek; "
                "pass --approve-external-transfer after reviewing that boundary"
            )
        validate_synthetic_receipt(args.synthetic_receipt, expected_model=client.model)
        platform, target = _pt(args)
        bundle = hypothesis_review_bundle(platform, target, args.hypothesis)
        existing = None if args.force else matching_hypothesis_review(
            platform,
            target,
            args.hypothesis,
            bundle,
            expected_model=client.model,
        )
        if existing:
            path, review = existing
            _json({"saved": str(path), "skipped": True, "reason": "matching-input-review-exists", "review": review})
            return
        review = client.review(bundle)
        path = save_review(
            default_hypothesis_review_path(platform, target, args.hypothesis), review
        )
        _json({"saved": str(path), "review": review})
        return
    if args.cmd == "scope":
        platform, target = _pt(args)
        if args.scope_cmd == "show":
            _json(load_scope(platform, target) or {"retrieval_status": "missing"})
        elif args.scope_cmd == "from-config":
            _json(from_local_config(platform, target))
        elif args.scope_cmd == "record":
            payload: dict = {"program_url": args.program_url, "source_kind": "manual-record", "retrieval_status": "recorded"}
            if args.from_file:
                payload["raw_excerpt"] = args.from_file.read_text(encoding="utf-8")[:20000]
                payload["source_kind"] = "official-brief-file"
            payload["in_scope"] = [{"kind": "host", "value": h, "notes": "from CLI"} for h in args.host]
            _json(record_scope(platform, target, payload))
        elif args.scope_cmd == "fetch":
            _json(fetch_and_record(platform, target, args.url))
        elif args.scope_cmd == "check":
            _json(check_base_url(platform, target, "https://" + args.host + "/"))
        return
    if args.cmd == "model":
        platform, target = _pt(args)
        if args.model_cmd == "build":
            model = build_model(platform, target)
            save_model(model)
            _json({"endpoints": len(model["endpoints"]), "objects": len(model["objects"]), "workflows": len(model.get("workflows") or [])})
        else:
            _json(load_model(platform, target))
        return
    if args.cmd == "hypotheses":
        platform, target = _pt(args)
        if args.h_cmd == "expand":
            seed_kb()
            model = load_model(platform, target)
            if not model.get("endpoints"):
                model = build_model(platform, target)
                save_model(model)
            generated = expand_from_model(model)
            persist_new(model, generated)
            _json({"created": len(generated), "ids": [h["id"] for h in generated]})
        elif args.h_cmd == "list":
            rows = list_hypotheses(platform, target)
            _json([{"id": h["id"], "title": h.get("title"), "status": h.get("status"),
                    "score": h.get("score"), "delta": h.get("delta"),
                    "research_lane": h.get("research_lane"),
                    "applicability": (h.get("applicability") or {}).get("status")}
                   for h in rows])
        elif args.h_cmd == "queue":
            model = load_model(platform, target)
            _json(route_research_queue(
                list_hypotheses(platform, target), model=model,
                active_limit=args.active_limit,
                exploration_slots=args.exploration_slots,
                request_budget=args.request_budget))
        elif args.h_cmd == "show":
            _json(load_hypothesis(platform, target, args.id))
        elif args.h_cmd == "challenge":
            _json(challenge(load_hypothesis(platform, target, args.id)))
        elif args.h_cmd == "observe":
            hyp = load_hypothesis(platform, target, args.id)
            _json(record_observation(hyp, {"summary": args.summary, "actual": args.actual, "supports": args.supports, "contradicts": args.contradicts, "matches_fp": args.matches_fp}))
        elif args.h_cmd == "pivot":
            hyp = load_hypothesis(platform, target, args.id)
            _json(pivot(hyp, list_hypotheses(platform, target)))
        elif args.h_cmd == "search":
            _json([{"id": h["id"], "title": h.get("title"), "status": h.get("status")} for h in search_hypotheses(platform, target, args.query)])
        return
    if args.cmd == "chains":
        platform, target = _pt(args)
        if args.c_cmd == "propose":
            _json(propose_chains(platform, target))
        elif args.c_cmd == "list":
            _json(list_chains(platform, target))
        else:
            _json(set_chain_status(platform, target, args.id, args.status, args.demonstrated_impact))
        return
    if args.cmd == "session":
        platform, target = _pt(args)
        if args.s_cmd == "start":
            _json(start_session(platform, target))
        elif args.s_cmd == "resume":
            _json(resume(platform, target))
        elif args.s_cmd == "advance":
            _json(advance(platform, target, force=args.force))
        else:
            _json(set_role(platform, target, args.role, args.status, args.notes))
        return
    if args.cmd == "evidence":
        platform, target = _pt(args)
        if args.e_cmd == "add":
            payload = json.loads(args.from_file.read_text(encoding="utf-8"))
            payload["hypothesis_id"] = args.hypothesis
            _json(add_evidence(platform, target, payload))
        else:
            hyp = load_hypothesis(platform, target, args.hypothesis)
            merged = merge_for_gate(for_hypothesis(platform, target, args.hypothesis))
            _json(gate_confirmation(hyp, merged))
        return
    if args.cmd == "finding":
        if args.f_cmd == "serve":
            serve(args.host, args.port, tuple(args.allow_host), args.workspace)
            return
        platform, target = _pt(args)
        if args.f_cmd == "confirm":
            result = confirm_finding(platform, target, args.hypothesis, args.demonstrated_impact)
            if result.get("finding"):
                result["notification"] = notify_pending(result["finding"])
            _json(result)
        elif args.f_cmd == "preflight":
            _json(preflight(platform, target, args.finding))
        else:
            _json(list_findings(platform, target))
        return
    if args.cmd == "visual":
        platform, target = _pt(args)
        if args.v_cmd == "add":
            _json(add_visual(platform, target, args.hypothesis, args.file, args.step, args.caption, args.redacted_reviewed))
        else:
            _json(list_visual(platform, target, args.hypothesis))
        return
    if args.cmd == "knowledge":
        if args.k_cmd == "seed":
            _json(seed_kb())
        elif args.k_cmd == "stats":
            _json(knowledge_stats())
        elif args.k_cmd == "retrieve":
            hits = retrieve(args.query, technologies=args.tech, behaviors=args.behavior)
            _json([{"id": h.get("id"), "title": h.get("title"), "verification_status": h.get("verification_status"), "treat_as_ground_truth": h.get("treat_as_ground_truth"), "score": h.get("retrieval_score")} for h in hits])
        elif args.k_cmd == "ingest-source":
            _json(ingest_source(args.title, args.url, kind=args.kind, published=args.published))
        elif args.k_cmd == "classify":
            apps = [part.strip() for part in args.applicability.split(",") if part.strip()]
            _json(classify_source(args.id, args.classification, apps))
        elif args.k_cmd == "extract":
            tech = json.loads(args.from_file.read_text(encoding="utf-8"))
            _json(extract_technique_stub(args.source, tech))
        elif args.k_cmd == "fail":
            _json(record_failed_experiment(args.id, args.title, args.reason))
        return
    if args.cmd == "memory":
        platform, target = _pt(args)
        if args.m_cmd == "rebuild":
            _json({"entries": len(rebuild_memory(platform, target).get("entries") or [])})
        else:
            _json(search_memory(platform, target, args.query))
        return
    if args.cmd == "import-target":
        _json(import_target(*_pt(args)))
        return
    if args.cmd == "case-from-hypothesis":
        path = write_draft_case(args.platform, args.target, args.id)
        print(path)
        return
    if args.cmd == "evaluate":
        _json(run_benchmark())
        return
    raise ValueError("unhandled command")


if __name__ == "__main__":
    main()
