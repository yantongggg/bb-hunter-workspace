#!/usr/bin/env python3
"""Risk-based merge gate for BB Hunter pull requests. See docs/MERGE_POLICY.md.

    python3 tools/merge_gate.py enforcement      # can GitHub itself enforce the gates?
    python3 tools/merge_gate.py check 22         # verdict only, no writes
    python3 tools/merge_gate.py merge 22         # operator-run: re-check, tag rollback, merge exact head, verify main

Unattended merging is refused while GitHub cannot enforce required checks on main.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

REPO = "yantongggg/bb-hunter-workspace"
CI_WORKFLOW = "CI"

# Fail closed: LOW only when every changed path is here. Deleting a test is never LOW.
LOW_RISK = ("docs/*", "artifacts/*", "benchmarks/*", "tests/*", "README.md")
# Docs that agents follow as authority are never LOW, even under docs/.
AUTHORITY_DOCS = ("docs/MERGE_POLICY.md", "docs/HUNTING_PLAYBOOK.md", "docs/RESEARCH_ENGINE.md",
                  "docs/SATOKI2_INTEGRATION_BOUNDARY.md")

# Explains why the operator must approve; the decision itself is the allowlist above.
OPERATOR_AREAS = {
    "merge gates / CI / agent rules": (".github/*", "tools/merge_gate.py", "AGENTS.md",
                                       "CLAUDE.md", "SOURCE_OF_TRUTH.md", ".agents/*", *AUTHORITY_DOCS),
    "scope, identity, authorization": ("tools/bbintel/scope.py", "tools/bbintel/auth_context.py",
                                        "tools/identity.py", "tools/new_target.py"),
    "execution and transport": ("tools/bbintel/experiment.py", "tools/bbintel/lab.py",
                                "tools/bbintel/*runtime*.py", "tools/bbintel/satoki_bridge.py",
                                "tools/run_*.py", "tools/race_run.py", "tools/*boundary*.py",
                                "tools/*probe*.py", "tools/ctf_lane.py"),
    "evidence, validation, findings, submissions": ("tools/bbintel/evidence.py", "*validation*",
                                                    "tools/bbintel/report.py", "tools/bbintel/knowledge.py",
                                                    "knowledge/*", "platforms/*"),
    "core planner": ("tools/bbintel/web_research.py", "tools/bbintel/agent_runner.py",
                     "tools/bbintel/model*.py", "tools/bbintel/investigator.py",
                     "tools/bbintel/reasoning.py", "tools/bbintel/session.py", "tools/bbintel/core.py",
                     "tools/bbctl.py"),
    "research exchange": ("collaboration/*", "tools/bbintel/*exchange*.py",
                          "tools/bbintel/partnership.py", "tools/bbintel/collaboration.py"),
}

VERIFICATION = re.compile(
    r"^MERGE-GATE-VERIFICATION\s+sha=(?P<sha>[0-9a-f]{40})\s+reviewer=(?P<reviewer>\S+)\s+"
    r"author=(?P<author>\S+)\s+verdict=(?P<verdict>GO|NO-GO)\s+critical_open=(?P<critical>\d+)\s*$",
    re.MULTILINE)
BAD_CONCLUSIONS = {"FAILURE", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE", "ERROR"}


def classify(files: list[dict]) -> dict:
    """files: [{'path': str, 'status': 'added'|'modified'|'removed'|'renamed'}]."""
    reasons: dict[str, list[str]] = {}
    for row in files:
        path, status = row["path"], row.get("status", "modified")
        low = (any(fnmatch.fnmatch(path, pattern) for pattern in LOW_RISK)
               and path not in AUTHORITY_DOCS)
        if low and not (path.startswith("tests/") and status == "removed"):
            continue
        area = next((name for name, patterns in OPERATOR_AREAS.items()
                     if any(fnmatch.fnmatch(path, p) for p in patterns)), "other code or config")
        if path.startswith("tests/") and status == "removed":
            area = "removes a regression test"
        reasons.setdefault(area, []).append(path)
    return {"tier": "OPERATOR" if reasons else "LOW", "reasons": reasons}


def author_agent(head_ref: str, body: str) -> str | None:
    declared = re.search(r"^Author-Agent:\s*(\S+)\s*$", body or "", re.MULTILINE)
    if declared:
        return declared.group(1).casefold()
    prefix = head_ref.split("/", 1)[0].casefold()
    return prefix if prefix in {"codex", "claude", "xixi"} else None


def verification(texts: list[str], head_sha: str, author: str | None) -> tuple[bool, str]:
    rows = [m.groupdict() for text in texts for m in VERIFICATION.finditer(text or "")]
    rows = [r for r in rows if r["sha"] == head_sha]
    if not rows:
        return False, "no independent verification bound to the exact head SHA"
    row = rows[-1]
    if row["reviewer"].casefold() == row["author"].casefold():
        return False, "verification is self-approval (reviewer == author)"
    if author and row["author"].casefold() != author:
        return False, f"verification names author {row['author']} but PR author agent is {author}"
    if author and row["reviewer"].casefold() == author:
        return False, "verification reviewer is the PR author agent"
    if row["verdict"] != "GO":
        return False, "latest verification verdict is NO-GO"
    if int(row["critical"]):
        return False, f"{row['critical']} unresolved critical finding(s)"
    return True, f"independent GO by {row['reviewer']} on {head_sha[:12]}"


def ci_status(checks: list[dict]) -> tuple[bool, str]:
    if not checks:
        return False, "no CI ran on this head"
    pending = [c for c in checks if (c.get("status") or "COMPLETED") != "COMPLETED" or c.get("state") == "PENDING"]
    failed = [c.get("name") or c.get("context") for c in checks
              if (c.get("conclusion") or c.get("state") or "").upper() in BAD_CONCLUSIONS]
    if failed:
        return False, "failing checks: " + ", ".join(sorted(set(map(str, failed))))
    if pending:
        return False, "checks still running"
    required = [c for c in checks if c.get("workflowName") == CI_WORKFLOW and c.get("conclusion") == "SUCCESS"]
    if not required:
        return False, f"required '{CI_WORKFLOW}' workflow has not passed on this head"
    return True, "required CI passed; no failing checks"


def evaluate(pr: dict, files: list[dict], comments: list[str]) -> dict:
    risk = classify(files)
    gates = {}
    gates["open_and_ready"] = (pr["state"] == "OPEN" and not pr["isDraft"],
                               "open, ready for review" if not pr["isDraft"] else "still Draft")
    gates["targets_main"] = (pr["baseRefName"] == "main",
                             "targets main" if pr["baseRefName"] == "main"
                             else f"stacked on {pr['baseRefName']}; merge or retarget that first")
    gates["no_conflicts"] = (pr["mergeable"] == "MERGEABLE", str(pr["mergeable"]).lower())
    gates["ci"] = ci_status(pr.get("statusCheckRollup") or [])
    author = author_agent(pr["headRefName"], pr.get("body", ""))
    gates["independent_verification"] = verification([pr.get("body", ""), *comments],
                                                     pr["headRefOid"], author)
    ready = all(ok for ok, _ in gates.values())
    return {"pr": pr["number"], "head": pr["headRefOid"], "author_agent": author,
            "risk": risk, "gates": {k: {"ok": ok, "detail": d} for k, (ok, d) in gates.items()},
            "mergeable_now": ready, "needs_operator": risk["tier"] == "OPERATOR"}


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def fetch(number: int) -> tuple[dict, list[dict], list[str]]:
    pr = json.loads(gh("pr", "view", str(number), "--repo", REPO, "--json",
                       "number,state,isDraft,baseRefName,headRefName,headRefOid,mergeable,body,statusCheckRollup"))
    files = [{"path": f["filename"], "status": f["status"]} for page in json.loads(
        gh("api", "--paginate", "--slurp", f"repos/{REPO}/pulls/{number}/files")) for f in page]
    comments = [c["body"] for page in json.loads(
        gh("api", "--paginate", "--slurp", f"repos/{REPO}/issues/{number}/comments")) for c in page]
    return pr, files, comments


def enforcement() -> dict:
    result = subprocess.run(["gh", "api", f"repos/{REPO}/branches/main/protection"],
                            capture_output=True, text=True)
    if result.returncode:
        return {"enforced": False, "detail": (result.stdout + result.stderr).strip()[:200]}
    checks = (json.loads(result.stdout).get("required_status_checks") or {}).get("contexts") or []
    return {"enforced": bool(checks), "detail": f"required checks: {checks}"}


def verify_main(sha: str) -> bool:
    with tempfile.TemporaryDirectory(prefix="bb-main-verify-") as tmp:
        subprocess.run(["git", "clone", "-q", f"https://github.com/{REPO}.git", tmp], check=True)
        subprocess.run(["git", "-C", tmp, "checkout", "-q", sha], check=True)
        run = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=tmp,
                             env={**os.environ, "PYTHONPATH": "tools"},
                             capture_output=True, text=True)
        print(run.stderr.strip().splitlines()[-1] if run.stderr.strip() else "no test output")
        return run.returncode == 0


def merge(number: int, operator_approved: bool, unattended: bool) -> int:
    if unattended and not enforcement()["enforced"]:
        print("REFUSED: GitHub cannot enforce required checks on main; unattended merge is not allowed.")
        return 2
    report = evaluate(*fetch(number))
    print(json.dumps(report, indent=2))
    if not report["mergeable_now"]:
        print("REFUSED: gates not satisfied.")
        return 1
    if report["needs_operator"] and (unattended or not operator_approved):
        print("REFUSED: OPERATOR-tier change; rerun with --operator-approved after reviewing the reasons.")
        return 1
    main_before = json.loads(gh("api", f"repos/{REPO}/branches/main"))["commit"]["sha"]
    tag = f"rollback/pre-pr-{number}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    gh("api", f"repos/{REPO}/git/refs", "-f", f"ref=refs/tags/{tag}", "-f", f"sha={main_before}")
    gh("pr", "merge", str(number), "--repo", REPO, "--merge", "--match-head-commit", report["head"])
    main_after = json.loads(gh("api", f"repos/{REPO}/branches/main"))["commit"]["sha"]
    print(f"merged #{number}: main {main_before[:12]} -> {main_after[:12]}; rollback tag {tag}")
    if verify_main(main_after):
        print("POST-MERGE: full regression suite passed on new main.")
        return 0
    print(f"POST-MERGE FAILED. Roll back through a supervised PR: git revert -m 1 {main_after}  "
          f"(prior stable main is tagged {tag}).")
    return 3


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("enforcement")
    check = sub.add_parser("check")
    check.add_argument("number", type=int)
    run = sub.add_parser("merge")
    run.add_argument("number", type=int)
    run.add_argument("--operator-approved", action="store_true")
    run.add_argument("--unattended", action="store_true")
    args = parser.parse_args()
    if args.action == "enforcement":
        print(json.dumps(enforcement(), indent=2))
        return 0
    if args.action == "check":
        report = evaluate(*fetch(args.number))
        print(json.dumps(report, indent=2))
        return 0 if report["mergeable_now"] else 1
    return merge(args.number, args.operator_approved, args.unattended)


if __name__ == "__main__":
    sys.exit(main())
