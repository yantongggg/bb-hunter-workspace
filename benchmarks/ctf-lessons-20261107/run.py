#!/usr/bin/env python3
"""Run the exposed CTF lessons regression and render a local report."""

from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.ctf_evidence_gate import ProbeState, classify_evidence, probe_decision


CASES_PATH = pathlib.Path(__file__).with_name("cases.json")
OUTPUT_DIR = ROOT / "artifacts" / "ctf-lessons-20261107"
COMMAND = "python3 benchmarks/ctf-lessons-20261107/run.py"


def _git_revision() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _evaluate(case: dict[str, object]) -> tuple[str, str]:
    if case["kind"] == "evidence":
        return classify_evidence(case["evidence"])
    state = ProbeState(**case.get("state", {}))
    return probe_decision(state, str(case["action"]))


def _render(report: dict[str, object]) -> str:
    rows = []
    for result in report["results"]:
        current_class = "pass" if result["current_pass"] else "fail"
        legacy_class = "pass" if result["legacy_pass"] else "fail"
        rows.append(
            "<tr>"
            f"<td>{html.escape(result['id'])}</td>"
            f"<td>{html.escape(result['expected'])}</td>"
            f"<td class='{legacy_class}'>{html.escape(result['legacy_output'])}</td>"
            f"<td class='{current_class}'>{html.escape(result['current_output'])}</td>"
            f"<td>{html.escape(result['reason'])}</td>"
            "</tr>"
        )
    summary = report["summary"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CTF Lessons Regression</title>
<style>
body {{ background:#0b1020; color:#e7ecf5; font:15px/1.5 system-ui,sans-serif; margin:0; }}
main {{ max-width:1100px; margin:0 auto; padding:40px 24px; }}
h1 {{ margin:0 0 6px; }} .muted {{ color:#a8b3c7; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:14px; margin:26px 0; }}
.card {{ background:#151d31; border:1px solid #293653; border-radius:12px; padding:18px; }}
.value {{ font-size:30px; font-weight:750; }}
table {{ border-collapse:collapse; width:100%; background:#11192b; }}
th,td {{ border-bottom:1px solid #293653; padding:11px; text-align:left; vertical-align:top; }}
th {{ color:#a8b3c7; }} .pass {{ color:#72df9b; }} .fail {{ color:#ff7c83; }}
code {{ color:#d8b4fe; }} .warning {{ border-left:4px solid #f7bf55; padding:10px 14px; background:#211c17; }}
</style>
</head>
<body><main>
<h1>CTF lessons regression</h1>
<p class="muted">Exposed regression fixture · CSCTF 2026 learning snapshot · {html.escape(report['generated_utc'])}</p>
<p class="warning">This is a replay of known mistakes, not a blind model benchmark. It measures whether the new deterministic gates prevent the same mistakes.</p>
<section class="cards">
  <div class="card"><div class="muted">Legacy replay</div><div class="value">{summary['legacy_passed']}/{summary['total']}</div></div>
  <div class="card"><div class="muted">Evidence gate</div><div class="value">{summary['current_passed']}/{summary['total']}</div></div>
  <div class="card"><div class="muted">Regression delta</div><div class="value">+{summary['delta_percentage_points']:.1f} pp</div></div>
</section>
<table><thead><tr><th>Case</th><th>Expected</th><th>Legacy replay</th><th>Current</th><th>Reason</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<p class="muted">Command: <code>{COMMAND}</code><br>Revision: <code>{html.escape(report['git_revision'])}</code> (working tree may contain local changes)</p>
</main></body></html>"""


def main() -> int:
    fixture = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    results = []
    for case in fixture["cases"]:
        output, reason = _evaluate(case)
        expected = case["expected"]
        legacy_output = case["legacy_output"]
        results.append({
            "id": case["id"],
            "expected": expected,
            "legacy_output": legacy_output,
            "legacy_pass": legacy_output == expected,
            "current_output": output,
            "current_pass": output == expected,
            "reason": reason,
        })

    total = len(results)
    legacy_passed = sum(row["legacy_pass"] for row in results)
    current_passed = sum(row["current_pass"] for row in results)
    report = {
        "schema": "bbintel.ctf-regression-report.v1",
        "benchmark_id": fixture["benchmark_id"],
        "classification": fixture["classification"],
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "git_revision": _git_revision(),
        "command": COMMAND,
        "warning": fixture["warning"],
        "summary": {
            "total": total,
            "legacy_passed": legacy_passed,
            "current_passed": current_passed,
            "legacy_rate": legacy_passed / total,
            "current_rate": current_passed / total,
            "delta_percentage_points": 100 * (current_passed - legacy_passed) / total,
        },
        "results": results,
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (OUTPUT_DIR / "index.html").write_text(_render(report), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    return 0 if current_passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())

