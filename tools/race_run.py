#!/usr/bin/env python3
"""Bounded concurrent replay of one race-safe case. No raw bodies saved."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import libbb

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay one case concurrently against an owned fixture")
    parser.add_argument("--platform", choices=("bugcrowd", "yeswehack", "hackerone", "lab"), required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--repeat", type=int, default=8)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--timeout", type=float, default=12)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", args.target):
        parser.error("Invalid target slug")
    if not 2 <= args.workers <= 12:
        parser.error("workers must be 2..12")
    if not 2 <= args.repeat <= 20:
        parser.error("repeat must be 2..20")
    if not 1 <= args.timeout <= 30:
        parser.error("Timeout must be 1..30")
    directory = ROOT / "platforms" / args.platform / args.target
    case_path = directory / "cases" / args.case
    if case_path.parent.resolve() != (directory / "cases").resolve() or not case_path.is_file():
        parser.error("Case must be a .json file immediately inside cases/")
    case = json.loads(case_path.read_text(encoding="utf-8"))
    if case.get("category") != "race-state-hunter" and not case.get("race"):
        parser.error("Refuse to race a case unless category is race-state-hunter or race=true")
    if len(libbb.steps_of(case)) != 1:
        parser.error("Race runner accepts a single-step case only")
    config = json.loads((directory / "target.json").read_text(encoding="utf-8"))
    base = str(config.get("base_url", "")).rstrip("/")
    step = libbb.steps_of(case)[0]
    method = str(step["request"].get("method", "GET")).upper()
    path = str(step["request"].get("path", ""))
    libbb.check_path(path)
    print(
        f"Target: {args.platform}/{args.target}; mode: {'EXECUTE' if args.execute else 'DRY-RUN'}; "
        f"{method} {path}; workers={args.workers} repeat={args.repeat}"
    )
    if not args.execute:
        print("No HTTP requests sent. Add --execute after configuring an owned fixture.")
        return
    from bbintel.scope import require_authorized_execution
    extra = libbb.actor_extra(config, step.get("actor_ref") or case.get("actor_ref"))
    req = libbb.expand(step["request"], extra)
    method = str(req.get("method", "GET")).upper()
    path = req["path"]
    try:
        require_authorized_execution(args.platform, args.target, base, lab=bool(config.get("lab")), path=path)
    except ValueError as exc:
        parser.error(str(exc))
    headers = req.get("headers") or {}
    if step.get("actor_ref") or case.get("actor_ref"):
        libbb.require_actor_credential(headers, extra["ACTOR_TOKEN"])
    body = req.get("body")

    def once(_: int) -> dict:
        exchange = libbb.http_exchange(base, method, path, headers, body, args.timeout,
                                       platform=args.platform, target=args.target, lab=bool(config.get("lab")))
        return {
            "status": exchange["status"],
            "response_sha256": exchange["response_sha256"],
            "response_bytes_capped": exchange["response_bytes_capped"],
            "top_level_keys": libbb.top_level_keys(exchange["text"]),
        }

    rows = []
    errors = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(once, i) for i in range(args.repeat)]
        for fut in as_completed(futures):
            try:
                rows.append(fut.result())
            except Exception:
                errors += 1
    statuses = Counter(r["status"] for r in rows)
    hashes = Counter(r["response_sha256"] for r in rows)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S-UTC")
    out = directory / "runs" / (stamp + "-race")
    out.mkdir(parents=True, exist_ok=False)
    summary = {
        "case_file": case_path.name,
        "case_id": case.get("id", case_path.stem),
        "method": method,
        "path": libbb.check_path(path).path,
        "workers": args.workers,
        "repeat": args.repeat,
        "ok": len(rows),
        "errors": errors,
        "status_histogram": dict(statuses),
        "distinct_body_hashes": len(hashes),
        "utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "note": "Multiple HTTP 200s are not a finding. Inspect owned-fixture persisted state.",
    }
    (out / "results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Race " + stamp,
        "",
        f"Target: {args.platform}/{args.target}",
        f"Case: {case_path.name} {method} {libbb.check_path(path).path}",
        f"Workers: {args.workers}; repeat: {args.repeat}; ok: {len(rows)}; errors: {errors}",
        f"Status histogram: {dict(statuses)}",
        f"Distinct body hashes: {len(hashes)}",
        "",
        "Multiple HTTP 200s are not a finding. Compare the owned fixture's final persisted state (ledger, remaining credits, object status) before claiming a race.",
        "No raw HTTP bodies or credentials stored.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Saved:", out.relative_to(ROOT))
    print("Status histogram:", dict(statuses), "distinct hashes:", len(hashes), "errors:", errors)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
