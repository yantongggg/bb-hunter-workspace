#!/usr/bin/env python3
"""Sequential HTTPS test runner. No network unless --execute. No raw bodies saved."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shlex
import sys
from pathlib import Path

import libbb

ROOT = Path(__file__).resolve().parents[1]


def cases_at(directory: Path, selected: str | None):
    paths = [directory / selected] if selected else sorted(directory.glob("*.json"))
    if not paths:
        raise ValueError("No case files")
    for fp in paths:
        if not fp.is_file() or fp.parent.resolve() != directory.resolve() or fp.suffix != ".json":
            raise ValueError("Case must be a .json file immediately inside cases/")
        data = json.loads(fp.read_text(encoding="utf-8"))
        for step in libbb.steps_of(data):
            req = step.get("request") or {}
            method = str(req.get("method", "GET")).upper()
            if method not in libbb.METHODS:
                raise ValueError("Unsupported HTTP method")
            libbb.check_path(str(req.get("path", "")))
        yield fp, data


def run_case(base: str, config: dict, case: dict, timeout: float, platform: str, target: str,
             credential_groups: dict[str, str] | None = None) -> dict:
    credential_groups = credential_groups if credential_groups is not None else {}
    extra: dict[str, str] = {}
    extra.update(libbb.actor_extra(config, case.get("actor_ref")))
    step_rows = []
    last = {
        "status": None,
        "duration_ms": 0,
        "response_bytes_capped": 0,
        "response_sha256": None,
        "response_header_names": [],
        "assertions": {},
        "json_paths": {},
        "extract": {},
    }
    for step in libbb.steps_of(case):
        actor_ref = step.get("actor_ref") or case.get("actor_ref")
        extra.update(libbb.actor_extra(config, actor_ref))
        req = libbb.expand(step["request"], extra)
        method = str(req.get("method", "GET")).upper()
        path = req["path"]
        from bbintel.scope import require_authorized_execution
        require_authorized_execution(platform, target, base, lab=bool(config.get("lab")), path=path)
        headers = req.get("headers") or {}
        credential_group = ""
        if actor_ref:
            token = extra["ACTOR_TOKEN"]
            libbb.require_actor_credential(headers, token)
            credential_group = credential_groups.setdefault(token, "credential-" + str(len(credential_groups) + 1))
        body = req.get("body")
        exchange = libbb.http_exchange(base, method, path, headers, body, timeout, platform=platform, target=target, lab=bool(config.get("lab")))
        assertion = step.get("assert") if "assert" in step else case.get("assert", {})
        checks = libbb.evaluate_assert(assertion or {}, exchange["status"], exchange["text"])
        paths = {}
        for path_name in list((assertion or {}).get("json_exists", [])) + list((assertion or {}).get("json_absent", [])) + list(
            (assertion or {}).get("json_type", {}) or {}
        ) + list((assertion or {}).get("json_equals", {}) or {}):
            paths[path_name] = libbb.json_probe(exchange["text"], path_name)
        extract_meta = {}
        if step.get("extract"):
            extract_meta = libbb.extract_into(exchange["text"], step["extract"], extra)
        verdict = "PASS" if checks and all(checks.values()) else ("FAIL" if checks else "OBSERVED")
        row = {
            "step": step.get("id", "request"),
            "actor_ref": step.get("actor_ref") or case.get("actor_ref") or "",
            "credential_group": credential_group,
            "auth_header_present": libbb.has_auth_header(headers),
            "method": method,
            "path": libbb.check_path(path).path,
            "status": exchange["status"],
            "duration_ms": exchange["duration_ms"],
            "response_bytes_capped": exchange["response_bytes_capped"],
            "response_sha256": exchange["response_sha256"],
            "response_header_names": exchange["response_header_names"],
            "assertions": checks,
            "json_paths": paths,
            "extract": {k: {"path": v["path"], "exists": v["exists"], "type": v["type"]} for k, v in extract_meta.items()},
            "top_level_keys": libbb.top_level_keys(exchange["text"]),
            "verdict": verdict,
        }
        step_rows.append(row)
        last = row
        if verdict == "FAIL":
            break
    last = dict(last)
    last["steps"] = step_rows
    last["verdict"] = (
        "FAIL"
        if any(s["verdict"] == "FAIL" for s in step_rows)
        else ("PASS" if any(s["verdict"] == "PASS" for s in step_rows) and all(s["verdict"] in {"PASS", "OBSERVED"} for s in step_rows) else last["verdict"])
    )
    if all(s["verdict"] == "OBSERVED" for s in step_rows):
        last["verdict"] = "OBSERVED"
    return last


def main() -> None:
    parser = argparse.ArgumentParser(description="Dry run, then replay saved HTTPS test cases")
    parser.add_argument("--platform", choices=("bugcrowd", "yeswehack", "hackerone", "lab"), required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--case")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--timeout", type=float, default=12)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", args.target):
        parser.error("Invalid target slug")
    if not 1 <= args.timeout <= 120:
        parser.error("Timeout must be 1..120")
    directory = ROOT / "platforms" / args.platform / args.target
    cfgfile = directory / "target.json"
    if not cfgfile.is_file():
        parser.error("Missing target.json")
    config = json.loads(cfgfile.read_text(encoding="utf-8"))
    base = str(config.get("base_url", "")).rstrip("/")
    lab = bool(config.get("lab"))
    if lab and args.platform != "lab":
        parser.error("lab:true is only valid on --platform lab")
    items = list(cases_at(directory / "cases", args.case))
    if args.execute:
        from bbintel.scope import require_authorized_execution
        for _, case in items:
            first_path = str(libbb.steps_of(case)[0]["request"].get("path", ""))
            if "${" not in first_path:
                try:
                    require_authorized_execution(args.platform, args.target, base, lab=lab, path=first_path)
                except ValueError as exc:
                    parser.error(str(exc))
    print(f"Target: {args.platform}/{args.target}; mode: {'EXECUTE' if args.execute else 'DRY-RUN'}; cases: {len(items)}")
    for fp, data in items:
        first = libbb.steps_of(data)[0]
        parsed = libbb.check_path(str(first["request"].get("path", "")))
        method = str(first["request"].get("method", "GET")).upper()
        extra = f" +{len(libbb.steps_of(data)) - 1} steps" if len(libbb.steps_of(data)) > 1 else ""
        print(f"  {fp.name}: {method} {parsed.path} ({data.get('category', 'other')}){extra}")
    if not args.execute:
        print("No HTTP requests sent. Add --execute after configuring target and fixtures.")
        return
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S-UTC")
    out = directory / "runs" / stamp
    out.mkdir(parents=True, exist_ok=False)
    cmd = "python3 tools/run_cases.py --platform " + shlex.quote(args.platform) + " --target " + shlex.quote(args.target)
    if args.case:
        cmd += " --case " + shlex.quote(args.case)
    cmd += " --execute --timeout " + str(args.timeout)
    (out / "command.sh").write_text(
        '#!/usr/bin/env bash\nset -euo pipefail\ncd "$(git rev-parse --show-toplevel)"\n' + cmd + "\n",
        encoding="utf-8",
    )
    (out / "command.sh").chmod(0o755)
    results = []
    credential_groups: dict[str, str] = {}
    with (out / "results.jsonl").open("w", encoding="utf-8") as fd:
        for fp, data in items:
            row = {
                "case_file": fp.name,
                "case_id": data.get("id", fp.stem),
                "base_url": base,
                "title": data.get("title", ""),
                "actor": data.get("actor", ""),
                "method": str(libbb.steps_of(data)[0]["request"].get("method", "GET")).upper(),
                "path": libbb.check_path(str(libbb.steps_of(data)[0]["request"].get("path", ""))).path,
                "utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "verdict": "ERROR",
            }
            try:
                row.update(run_case(base, config, data, args.timeout, args.platform, args.target, credential_groups))
            except Exception as exc:
                row["error_type"] = type(exc).__name__
                print(f"{fp.name}: ERROR ({type(exc).__name__})")
            else:
                print(f"{fp.name}: {row['verdict']} HTTP {row.get('status', '-')}")
            fd.write(json.dumps(row, ensure_ascii=False) + "\n")
            results.append(row)
    counts = {v: sum(r["verdict"] == v for r in results) for v in ("PASS", "FAIL", "OBSERVED", "ERROR")}
    lines = [
        "# Run " + stamp,
        "",
        "Target: " + args.platform + "/" + args.target,
        "Cases: " + str(len(results)),
        "Summary: " + str(counts),
        "No raw HTTP bodies or credentials stored.",
        "",
        "| Case | Method / Path | HTTP | Verdict |",
        "|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            "| {case_id} | {method} {path} | {status} | {verdict} |".format(
                status=r.get("status", "-"),
                **{k: r[k] for k in ("case_id", "method", "path", "verdict")},
            )
        )
    lines.extend(
        [
            "",
            "Replay with command.sh (supply any local credential variables again).",
            "PASS/FAIL alone does not confirm a vulnerability.",
        ]
    )
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Saved:", out.relative_to(ROOT))
    if counts["FAIL"] or counts["ERROR"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
