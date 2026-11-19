"""Local, sanitized Scout inventory. No browser session material is stored."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

POCKET = Path.home() / ".local/share/research-observatory/scout-pocket.json"
LISTINGS = POCKET.with_name("scout-listings.json")
FIELDS = {"platform", "program", "policy_url", "policy_excerpt", "hosts", "exclusions",
          "ambiguous", "requirements", "bounty_max_usd", "launched_utc", "competition",
          "competition_source", "duplicate_check", "duplicate_source", "captured_utc",
          "source_mode", "source_note", "readiness"}


def _official(url: str, platform: str) -> bool:
    parsed = urlsplit(url)
    host = {"bugcrowd": "bugcrowd.com", "hackerone": "hackerone.com"}.get(platform)
    path = parsed.path.strip("/")
    return (parsed.scheme == "https" and parsed.hostname == host and not parsed.username
            and not parsed.password and bool(path) and
            (path.startswith("engagements/") if platform == "bugcrowd" else "/" not in path))


def validate(row: dict) -> dict:
    if not isinstance(row, dict) or set(row) - FIELDS:
        raise ValueError("Pocket entry has unsupported fields")
    platform, program = row.get("platform"), row.get("program")
    if not isinstance(program, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", program):
        raise ValueError("Invalid program slug")
    if not _official(str(row.get("policy_url") or ""), platform):
        raise ValueError("Official policy URL required")
    if row.get("source_mode") != "authenticated_browser":
        raise ValueError("Pocket capture must come from authenticated browser reading")
    excerpt = row.get("policy_excerpt")
    hosts = row.get("hosts")
    if not isinstance(excerpt, str) or not excerpt or len(excerpt) > 100000:
        raise ValueError("Policy snapshot up to 100000 characters required")
    readiness = row.get("readiness", "ready")
    if readiness not in {"ready", "blocked"}:
        raise ValueError("Readiness must be ready or blocked")
    if not isinstance(hosts, list) or len(hosts) > 100 or (readiness == "ready" and not hosts):
        raise ValueError("Explicit host list required for ready program")
    if any(not isinstance(host, str) or not re.fullmatch(r"(?:\*\.)?[A-Za-z0-9.-]+", host)
           or host.lower() not in excerpt.lower() for host in hosts):
        raise ValueError("Every host must appear in official policy excerpt")
    for key in ("exclusions", "ambiguous", "requirements"):
        if not isinstance(row.get(key), list) or any(not isinstance(x, str) for x in row[key]):
            raise ValueError(f"{key} must be a string list")
    if row.get("ambiguous") and readiness == "ready":
        raise ValueError("Ambiguous policy cannot enter ready pocket")
    if readiness == "ready" and ("Loading resources" in excerpt or
                                 "This engagement has been paused" in excerpt):
        raise ValueError("Ready program needs fully loaded active policy")
    if readiness == "blocked" and not row.get("ambiguous"):
        raise ValueError("Blocked program needs a specific blocker")
    if row.get("competition") not in {"low", "medium", "high", "unknown"}:
        raise ValueError("Competition must be sourced or unknown")
    if row["competition"] != "unknown" and not row.get("competition_source"):
        raise ValueError("Competition signal needs a source")
    if row.get("duplicate_check") not in {"no_visible_match", "visible_match", "unknown"}:
        raise ValueError("Duplicate check must describe visible evidence")
    if row["duplicate_check"] != "unknown" and not row.get("duplicate_source"):
        raise ValueError("Duplicate signal needs a source")
    if not isinstance(row.get("bounty_max_usd"), (int, float)) or row["bounty_max_usd"] < 0:
        raise ValueError("Bounty maximum must be numeric")
    for key in ("captured_utc", "launched_utc"):
        if row.get(key):
            datetime.fromisoformat(str(row[key]).replace("Z", "+00:00"))
    if not row.get("captured_utc"):
        raise ValueError("Capture time required")
    if "source_note" in row:
        note = row["source_note"]
        if not isinstance(note, dict) or set(note) != {"title", "url", "published"}:
            raise ValueError("Source note must contain title, URL and date only")
    return {key: row[key] for key in FIELDS if key in row}


def read(path: Path = POCKET) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != "bbintel.scout_pocket.v1" or not isinstance(data.get("programs"), list):
        raise ValueError("Invalid pocket file")
    return data["programs"]


def ingest(rows: list[dict], path: Path = POCKET) -> int:
    from run_agent_office import atomic_json
    saved = {(r["platform"], r["program"]): r for r in read(path)}
    for row in rows:
        clean = validate(row)
        saved[(clean["platform"], clean["program"])] = clean
    atomic_json(path, {"schema": "bbintel.scout_pocket.v1", "programs": list(saved.values())})
    return len(saved)


def ingest_listings(rows: list[dict], path: Path = LISTINGS) -> int:
    """Preserve all visible paid-program cards as a screening queue, not scope."""
    from run_agent_office import atomic_json
    clean = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - {"name", "href", "card", "page"}:
            raise ValueError("Unsupported listing fields")
        href = row.get("href")
        if not isinstance(href, str) or not re.fullmatch(r"/engagements/[A-Za-z0-9][A-Za-z0-9-]{1,62}", href):
            raise ValueError("Invalid official listing link")
        if href in seen:
            continue
        if not isinstance(row.get("page"), int) or row["page"] < 1:
            raise ValueError("Listing page required")
        if not isinstance(row.get("card"), str) or len(row["card"]) > 2000:
            raise ValueError("Short card text required")
        seen.add(href)
        clean.append({"name": str(row.get("name") or "")[:200], "href": href,
                      "card": row["card"], "page": row["page"]})
    atomic_json(path, {"schema": "bbintel.scout_listings.v1",
                       "source": "https://bugcrowd.com/engagements-us",
                       "captured_utc": datetime.now(timezone.utc).isoformat(),
                       "programs": clean})
    return len(clean)


def ranked(path: Path = POCKET, *, include_blocked: bool = False) -> list[dict]:
    rows = read(path)
    if not include_blocked:
        rows = [r for r in rows if r.get("readiness", "ready") == "ready"]
    def score(row: dict) -> tuple:
        launched = row.get("launched_utc") or ""
        competition = {"low": 2, "medium": 1, "high": 0, "unknown": 0}.get(row.get("competition"), 0)
        duplicate = 0 if row.get("duplicate_check") == "visible_match" else 1
        return (duplicate, competition, float(row.get("bounty_max_usd") or 0), launched)
    return sorted(rows, key=score, reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Store sanitized official program briefs from a signed-in browser")
    parser.add_argument("command", choices=("ingest", "ingest-listings", "list", "next"))
    parser.add_argument("--from-file", type=Path)
    parser.add_argument("--pocket", type=Path, default=POCKET)
    args = parser.parse_args()
    if args.command == "ingest":
        if not args.from_file:
            parser.error("ingest requires --from-file")
        payload = json.loads(args.from_file.read_text(encoding="utf-8"))
        rows = payload if isinstance(payload, list) else payload.get("programs")
        if not isinstance(rows, list):
            raise ValueError("Expected a list of programs")
        print(json.dumps({"saved": ingest(rows, args.pocket)}))
    elif args.command == "ingest-listings":
        if not args.from_file:
            parser.error("ingest-listings requires --from-file")
        payload = json.loads(args.from_file.read_text(encoding="utf-8"))
        rows = payload if isinstance(payload, list) else payload.get("programs")
        if not isinstance(rows, list):
            raise ValueError("Expected a list of cards")
        print(json.dumps({"saved": ingest_listings(rows, LISTINGS)}))
    elif args.command == "list":
        print(json.dumps([{"platform": r["platform"], "program": r["program"],
                           "readiness": r.get("readiness", "ready"),
                           "bounty_max_usd": r.get("bounty_max_usd"),
                           "competition": r.get("competition"), "captured_utc": r.get("captured_utc")}
                          for r in ranked(args.pocket, include_blocked=True)], indent=2))
    else:
        print(json.dumps((ranked(args.pocket) or [None])[0]))


if __name__ == "__main__":
    main()
