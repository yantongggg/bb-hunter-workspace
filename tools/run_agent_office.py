#!/usr/bin/env python3
"""One Agent Office tick. Launchd starts the next tick; this process exits."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol
from urllib.request import Request, build_opener
from urllib.parse import urlsplit

from office_gate import delivery_gate

ROOT = Path(__file__).resolve().parents[1]
STATE = Path.home() / ".local/share/research-observatory"
OFFICE = STATE / "office.json"
MISSION = STATE / "office-mission.json"
TITLES = {"scout": "Scout", "hunter": "Hunter", "library": "Library", "reviewer": "Reviewer"}
MOODS = {"run", "found", "report", "sleep"}


def official_policy_url(url: str, platform: str) -> bool:
    from bbintel.scope import _public_https
    hosts = {"bugcrowd": "bugcrowd.com", "hackerone": "hackerone.com"}
    path = urlsplit(url).path
    valid_path = (path.startswith("/engagements/") if platform == "bugcrowd"
                  else bool(path.strip("/")) and "/" not in path.strip("/"))
    return bool(_public_https(url) and urlsplit(url).hostname == hosts.get(platform)
                and valid_path)


def stamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".office-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(value, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.chmod(name, 0o600)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


class Ports(Protocol):
    def scout(self, mission: dict) -> dict | None: ...
    def record_scope(self, candidate: dict) -> None: ...
    def library(self, mission: dict, candidate: dict | None) -> dict | None: ...
    def scope_exists(self, candidate: dict) -> bool: ...
    def hunter(self, candidate: dict) -> dict | None: ...
    def review(self, package: dict) -> dict | None: ...
    def screenshot_check(self, package: dict) -> bool: ...


def tick(mission: dict, ports: Ports, output: Path = OFFICE) -> dict:
    """Route one pass and write only the dashboard projection after each handoff."""
    desks = {key: {"id": key, "title": title, "mood": "sleep", "line": "Idle", "at": stamp()}
             for key, title in TITLES.items()}

    def note(lane: str, mood: str, line: str) -> None:
        if mood not in MOODS:
            raise ValueError("Invalid desk mood")
        desks[lane] = {"id": lane, "title": TITLES[lane], "mood": mood,
                       "line": str(line).replace("\n", " ")[:240], "at": stamp()}
        atomic_json(output, {"schema": "research-observatory.office.v1",
                             "desks": [desks[key] for key in TITLES]})

    note("scout", "sleep", "Reading public program policy")
    scout_blocker = ""
    try:
        candidate = ports.scout(mission)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        candidate = None
        scout_blocker = "Policy read blocked: " + type(exc).__name__
        note("scout", "sleep", scout_blocker)
    eligible = bool(candidate and candidate.get("hosts") and not candidate.get("ambiguous")
                    and candidate.get("policy_url") and candidate.get("policy_excerpt"))
    if eligible:
        try:
            ports.record_scope(candidate)
            note("scout", "sleep", "Recorded explicit official scope for " + candidate["program"])
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            eligible = False
            note("scout", "sleep", "Scope record blocked: " + type(exc).__name__)
    else:
        ambiguity = (candidate or {}).get("ambiguous") or []
        note("scout", "sleep", scout_blocker or
             ("Policy ambiguous: " + str(ambiguity[0]) if ambiguity else
              "Policy has no explicit host list; Hunter blocked"))

    note("library", "sleep", "Checking one dated source")
    try:
        source = ports.library(mission, candidate)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        source = None
        note("library", "sleep", "Source check blocked: " + type(exc).__name__)
    if source and source.get("url") and source.get("published") and source.get("layer") == "layer1-sources":
        note("library", "sleep", "Layer 1 source noted: " + source["url"])
    else:
        note("library", "sleep", "No qualified dated source this tick")

    if not eligible or not ports.scope_exists(candidate):
        note("hunter", "sleep", "No recorded unambiguous scope for active program")
        note("reviewer", "sleep", "No candidate package to review")
        return {"candidate": None, "package": None, "gate": None}

    note("hunter", "sleep", "Claude Sonnet selecting a bounded BB Hunter case")
    package = ports.hunter(candidate)
    if not package:
        note("hunter", "sleep", "No evidence package from BB Hunter this tick")
        note("reviewer", "sleep", "No candidate package to review")
        return {"candidate": candidate, "package": None, "gate": None}

    # A candidate is not a displayed finding until the evidence requirements pass.
    proof = package.get("evidence") or {}
    has_proof = all(proof.get(key) for key in
                    ("replayable_poc", "baseline", "negative_control", "linked_effect")) \
                    and proof.get("evidence_gate_passed") is True
    note("hunter", "sleep", "Evidence package handed to independent review" if has_proof
         else "Candidate lacks complete linked evidence")
    if not has_proof:
        note("reviewer", "sleep", "Waiting for PoC, baseline, control and linked effect")
        return {"candidate": candidate, "package": package, "gate": None}

    note("reviewer", "sleep", "DeepSeek V4 Pro checking sanitized text evidence")
    review = ports.review(package)
    if review:
        package["review"] = review
    image = (package.get("visual") or {}).get("screenshot") or {}
    if image.get("artifact_ref"):
        image["claude_check_passed"] = ports.screenshot_check(package)
    decision = delivery_gate(package, mission)
    mood = ("report" if package.get("report_ref") else
            "found" if review and proof.get("evidence_gate_passed") is True else "sleep")
    line = ("Package passed delivery gate; submission client not installed" if decision.allow
            else "Delivery held: " + ", ".join(decision.missing))
    note("reviewer", mood, line)
    return {"candidate": candidate, "package": package, "gate": decision}


class ProductionPorts:
    """Adapters use existing CLI boundaries. Missing inputs produce no live request."""

    def _claude(self, prompt: str, *, tools: str = "", schema: dict | None = None) -> dict:
        command = ["claude", "-p", prompt, "--model", "sonnet", "--output-format", "json",
                   "--no-session-persistence", "--tools", tools]
        if tools:
            command += ["--allowedTools", tools]
        if schema:
            command += ["--json-schema", json.dumps(schema)]
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True,
                                timeout=180, check=True)
        envelope = json.loads(result.stdout)
        if isinstance(envelope.get("structured_output"), dict) and not envelope.get("is_error"):
            return envelope["structured_output"]
        if envelope.get("is_error") or not isinstance(envelope.get("result"), str):
            raise ValueError("Claude did not return a usable result")
        answer = envelope["result"].strip()
        if answer.startswith("```"):
            answer = answer.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        return json.loads(answer)

    def scout(self, mission: dict) -> dict | None:
        from bbintel.scope import _public_https
        urls = mission.get("public_policy_urls") or []
        if not isinstance(urls, list) or not all(isinstance(url, str) and _public_https(url) for url in urls):
            return None
        candidate = self._claude(
            "Screen up to five public Bugcrowd or HackerOne bounty programs. Start with the supplied "
            "policy URLs when present; if a page shows only login links, search another official "
            "public program brief. Do not stop the whole search because one page is inaccessible. "
            "Use only official program pages, never company marketing pages as scope proof. "
            "Select one explicit, unambiguous "
            "program. Return JSON with platform, program, policy_url, policy_excerpt, "
            "hosts (exact host strings), exclusions (array), ambiguous (array), and optional source_note "
            "with a public URL and publication date. If no policy has explicit hosts, return empty hosts "
            "and a specific ambiguity. No test requests and no authentication. Starting URLs: "
            + json.dumps(urls), tools="WebFetch,WebSearch", schema={
                "type": "object", "properties": {
                    "platform": {"type": "string", "enum": ["bugcrowd", "hackerone"]},
                    "program": {"type": "string", "pattern": "^[a-z0-9][a-z0-9-]{1,62}$"},
                    "policy_url": {"type": "string"}, "policy_excerpt": {"type": "string"},
                    "hosts": {"type": "array", "items": {"type": "string"}},
                    "exclusions": {"type": "array", "items": {"type": "string"}},
                    "ambiguous": {"type": "array", "items": {"type": "string"}},
                    "source_note": {"type": "object", "properties": {
                        "title": {"type": "string"}, "url": {"type": "string"},
                        "published": {"type": "string"}},
                        "required": ["title", "url", "published"],
                        "additionalProperties": False},
                }, "required": ["platform", "program", "policy_url", "policy_excerpt",
                               "hosts", "exclusions", "ambiguous"],
                "additionalProperties": False,
            })
        return candidate if official_policy_url(str(candidate.get("policy_url") or ""),
                                                str(candidate.get("platform") or "")) else None

    def record_scope(self, candidate: dict) -> None:
        from bbintel.scope import _PolicyRedirect, _public_https
        if candidate.get("platform") not in {"bugcrowd", "hackerone"}:
            raise ValueError("Unsupported discovery platform")
        url = candidate["policy_url"]
        if not official_policy_url(url, candidate["platform"]):
            raise ValueError("Policy URL must be an official public program page")
        opener = build_opener(_PolicyRedirect())
        with opener.open(Request(url, headers={"Accept": "text/html,text/plain"}), timeout=20) as response:
            raw = response.read(20001)
        if len(raw) > 20000:
            raise ValueError("Policy too long to record safely")
        policy_text = raw.decode("utf-8", errors="replace")
        if not all(re.fullmatch(r"[A-Za-z0-9.-]+", host) and host.lower() in policy_text.lower()
                   for host in candidate["hosts"]):
            raise ValueError("Model host list is not explicit in fetched policy")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".md") as brief:
            brief.write(policy_text)
            brief.flush()
            command = [sys.executable, str(ROOT / "tools/bbctl.py"), "scope", "record",
                       "--platform", candidate["platform"], "--target", candidate["program"],
                       "--program-url", candidate["policy_url"], "--from-file", brief.name]
            for host in candidate["hosts"]:
                command += ["--host", host]
            subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
            exclusions = candidate.get("exclusions") or []
            if exclusions:
                from bbintel.scope import record_scope
                record_scope(candidate["platform"], candidate["program"], {
                    "out_of_scope": [{"kind": "host", "value": item} for item in exclusions
                                     if isinstance(item, str)],
                })

    def library(self, mission: dict, candidate: dict | None) -> dict | None:
        from bbintel.deepseek_reviewer import DeepSeekClient
        from bbintel.ingest import ingest_source
        from bbintel.scope import _public_https
        if not candidate:
            return None
        lead = candidate.get("source_note") or {}
        if not (isinstance(lead, dict) and _public_https(str(lead.get("url") or ""))
                and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(lead.get("published") or ""))):
            return None
        client = DeepSeekClient(model="deepseek-v4-pro")
        answer = client._request([
            {"role": "system", "content": "Return one JSON source note only. Preserve the supplied URL and date. No claims of verification."},
            {"role": "user", "content": "Assess relevance of this unverified public source to "
             + candidate["program"] + ": " + json.dumps(lead)},
        ], max_tokens=1200, json_output=True)
        source = json.loads(answer["content"])
        if (source.get("url") == lead["url"] and source.get("published") == lead["published"]
                and source.get("title")):
            ingest_source(source["title"], source["url"], published=source["published"])
            return {**source, "layer": "layer1-sources"}
        return None

    def scope_exists(self, candidate: dict) -> bool:
        from bbintel.scope import load_scope
        scope = load_scope(candidate["platform"], candidate["program"])
        return bool(scope and scope.get("retrieval_status") == "recorded"
                    and scope.get("in_scope") and not scope.get("ambiguous"))

    def hunter(self, candidate: dict) -> dict | None:
        from bbintel.core import target_dir
        directory = target_dir(candidate["platform"], candidate["program"])
        package_path = directory / "research/office-package.json"
        if package_path.is_file():
            package = json.loads(package_path.read_text(encoding="utf-8"))
            if (package.get("target") or {}).get("program") == candidate["program"]:
                return package
        cases = sorted((directory / "cases").glob("*.json"))
        if not cases:
            return None
        choice = self._claude("Choose one existing case filename for a bounded experiment. "
                              "Return JSON {\"case\": \"filename.json\"}. Options: "
                              + json.dumps([path.name for path in cases]), schema={
                                  "type": "object", "properties": {"case": {"type": "string"}},
                                  "required": ["case"], "additionalProperties": False,
                              })
        if choice.get("case") not in {path.name for path in cases}:
            return None
        # Existing executor applies its own per-request scope and identity checks.
        subprocess.run([sys.executable, str(ROOT / "tools/run_cases.py"), "--platform",
                        candidate["platform"], "--target", candidate["program"],
                        "--case", choice["case"], "--execute"], cwd=ROOT,
                       check=True, capture_output=True, text=True)
        # The executor's result is an observation. Another evidence process must
        # assemble a package; never invent one from the command's exit status.
        return None

    def review(self, package: dict) -> dict | None:
        from bbintel.deepseek_reviewer import DeepSeekClient
        identity = package.get("hypothesis") or {}
        receipt = package.get("synthetic_receipt")
        if not receipt or not all(identity.get(key) for key in ("platform", "target", "id")):
            return None
        command = [sys.executable, str(ROOT / "tools/bbctl.py"), "deepseek",
                   "review-hypothesis", "--platform", identity["platform"],
                   "--target", identity["target"], "--hypothesis", identity["id"],
                   "--synthetic-receipt", receipt, "--approve-external-transfer"]
        result = subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
        response = json.loads(result.stdout)
        review = response.get("review") or {}
        policy = package.get("policy") or {}
        target = package.get("target") or {}
        severity_answer = DeepSeekClient(model="deepseek-v4-pro")._request([
            {"role": "system", "content": "Independently assess this candidate under the named program's own severity scale. Return JSON with severity P0, P1, P2, P3, P4 or unknown. No tools or images."},
            {"role": "user", "content": json.dumps({
                "program": target.get("program"), "policy_record": policy.get("record_id"),
                "bug_class": target.get("bug_class"), "claim": package.get("claim"),
                "impact": package.get("impact"),
                "adversarial_review": (review.get("assessment") or {}).get("summary"),
            })},
        ], max_tokens=600, json_output=True)
        assessed = json.loads(severity_answer["content"])
        bug_class = target.get("bug_class")
        class_allowed = (bug_class in (policy.get("allowed") or {}).get("bug_class", ())
                         and bug_class not in (policy.get("excluded") or {}).get("bug_class", ()))
        return {"receipt_id": response.get("saved"), "independent": True,
                "reviewer_id": "deepseek-v4-pro", "hunter_id": "claude-sonnet",
                "severity": assessed.get("severity"),
                "program_scale": target.get("program"),
                "program_class_allowed": bool(class_allowed)}

    def screenshot_check(self, package: dict) -> bool:
        image = ((package.get("visual") or {}).get("screenshot") or {}).get("artifact_ref")
        if not image or not Path(image).is_file():
            return False
        result = self._claude("Inspect this local redacted image and the written claim. "
                              "Return JSON {\"supports_claim\": true/false}. Image: " + image
                              + " Claim: " + str(package.get("claim") or ""), tools="Read", schema={
                                  "type": "object", "properties": {"supports_claim": {"type": "boolean"}},
                                  "required": ["supports_claim"], "additionalProperties": False,
                              })
        return result.get("supports_claim") is True


def main() -> None:
    mission = json.loads(MISSION.read_text(encoding="utf-8")) if MISSION.is_file() else {
        "submit_external": False, "submit_programs": [], "public_policy_urls": []}
    tick(mission, ProductionPorts())


if __name__ == "__main__":
    main()
