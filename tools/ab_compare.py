#!/usr/bin/env python3
"""Same request as actor A then actor B. Compares status, hashes, and JSON key names."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
from pathlib import Path

import libbb

ROOT = Path(__file__).resolve().parents[1]


def run_as(base: str, case: dict, config: dict, token_env: str, timeout: float, platform: str, target: str) -> dict:
    if token_env not in os.environ:
        raise ValueError("Missing environment variable: " + token_env)
    extra = {"ACTOR_TOKEN": os.environ[token_env], "BB_TEST_TOKEN": os.environ[token_env]}
    extra.update(libbb.actor_extra(config, case.get("actor_ref")))
    extra["ACTOR_TOKEN"] = os.environ[token_env]
    extra["BB_TEST_TOKEN"] = os.environ[token_env]
    step = libbb.steps_of(case)[0]
    req = libbb.expand(step["request"], extra)
    libbb.require_actor_credential(req.get("headers") or {}, os.environ[token_env])
    method = str(req.get("method", "GET")).upper()
    from bbintel.scope import require_authorized_execution
    require_authorized_execution(platform, target, base, lab=bool(config.get("lab")), path=req["path"])
    exchange = libbb.http_exchange(base, method, req["path"], req.get("headers") or {}, req.get("body"), timeout,
                                   platform=platform, target=target, lab=bool(config.get("lab")))
    return {
        "status": exchange["status"],
        "response_bytes_capped": exchange["response_bytes_capped"],
        "response_sha256": exchange["response_sha256"],
        "response_header_names": exchange["response_header_names"],
        "top_level_keys": libbb.top_level_keys(exchange["text"]),
        "method": method,
        "path": libbb.check_path(req["path"]).path,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare one case as two local actor tokens")
    parser.add_argument("--platform", choices=("bugcrowd", "yeswehack", "hackerone", "lab"), required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--token-env-a", default="BB_TOKEN_A")
    parser.add_argument("--token-env-b", default="BB_TOKEN_B")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--timeout", type=float, default=12)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", args.target):
        parser.error("Invalid target slug")
    if args.token_env_a == args.token_env_b:
        parser.error("Actors must use different environment variables")
    directory = ROOT / "platforms" / args.platform / args.target
    case_path = directory / "cases" / args.case
    if case_path.parent.resolve() != (directory / "cases").resolve() or not case_path.is_file():
        parser.error("Case must be a .json file immediately inside cases/")
    case = json.loads(case_path.read_text(encoding="utf-8"))
    if len(libbb.steps_of(case)) != 1:
        parser.error("A/B compare accepts a single-step case; use run_cases.py for multi-step")
    config = json.loads((directory / "target.json").read_text(encoding="utf-8"))
    base = str(config.get("base_url", "")).rstrip("/")
    step = libbb.steps_of(case)[0]
    print(
        f"Target: {args.platform}/{args.target}; mode: {'EXECUTE' if args.execute else 'DRY-RUN'}; "
        f"{step['request'].get('method')} {step['request'].get('path')}; {args.token_env_a} vs {args.token_env_b}"
    )
    if not args.execute:
        print("No HTTP requests sent. Add --execute after both tokens are in the local environment.")
        return
    from bbintel.scope import require_authorized_execution
    static_path = str(step["request"].get("path") or "")
    if "${" not in static_path:
        try:
            require_authorized_execution(args.platform, args.target, base, lab=bool(config.get("lab")), path=static_path)
        except ValueError as exc:
            parser.error(str(exc))
    if args.token_env_a not in os.environ or args.token_env_b not in os.environ:
        parser.error("Both actor credentials must be configured")
    if os.environ[args.token_env_a] == os.environ[args.token_env_b]:
        parser.error("Actor credentials must differ")
    a = run_as(base, case, config, args.token_env_a, args.timeout, args.platform, args.target)
    b = run_as(base, case, config, args.token_env_b, args.timeout, args.platform, args.target)
    keys_a, keys_b = set(a["top_level_keys"]), set(b["top_level_keys"])
    diff = {
        "identical_hash": a["response_sha256"] == b["response_sha256"],
        "status_a": a["status"],
        "status_b": b["status"],
        "bytes_a": a["response_bytes_capped"],
        "bytes_b": b["response_bytes_capped"],
        "keys_only_a": sorted(keys_a - keys_b),
        "keys_only_b": sorted(keys_b - keys_a),
        "shared_keys": sorted(keys_a & keys_b),
    }
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S-UTC")
    out = directory / "runs" / (stamp + "-ab")
    out.mkdir(parents=True, exist_ok=False)
    payload = {
        "case_file": case_path.name,
        "case_id": case.get("id", case_path.stem),
        "token_env_a": args.token_env_a,
        "token_env_b": args.token_env_b,
        "a": a,
        "b": b,
        "diff": diff,
        "note": "A matching 200 is not a finding. Confirm the object belongs to the other owned fixture and that sensitive fields or a durable effect crossed the ownership boundary.",
    }
    (out / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# A/B " + stamp,
        "",
        f"Case: {case_path.name} {a['method']} {a['path']}",
        f"A `{args.token_env_a}` HTTP {a['status']} {a['response_bytes_capped']}B sha256={a['response_sha256'][:16]}…",
        f"B `{args.token_env_b}` HTTP {b['status']} {b['response_bytes_capped']}B sha256={b['response_sha256'][:16]}…",
        f"Identical body hash: {diff['identical_hash']}",
        f"Keys only in A: {diff['keys_only_a'] or '—'}",
        f"Keys only in B: {diff['keys_only_b'] or '—'}",
        "",
        "A matching 200 is not a finding. Confirm object ownership, field sensitivity, and persisted effect.",
        "No raw HTTP bodies or credentials stored.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Saved:", out.relative_to(ROOT))
    print(f"A HTTP {a['status']} / B HTTP {b['status']} / identical_hash={diff['identical_hash']}")


if __name__ == "__main__":
    main()
