"""Program-specific scope and rules of engagement. Official policy is the authority."""
from __future__ import annotations

from pathlib import Path
from fnmatch import fnmatchcase
import ipaddress
from typing import Any
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import SCHEMA_SCOPE
from .core import ensure_research_layout, read_json, research_dir, sha256_text, target_dir, utc_now, write_json

LOGIN_MARKERS = (b"log in", b"login", b"sign in", b"signin", b"authenticate")


def _public_https(url: str) -> bool:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return False
    if parsed.hostname == "localhost" or parsed.hostname.endswith(".localhost"):
        return False
    try:
        address = ipaddress.ip_address(parsed.hostname)
        return address.is_global
    except ValueError:
        return True


class _PolicyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _public_https(newurl):
            raise ValueError("Policy redirect must remain on public HTTPS")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def scope_path(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "scope.json"


def load_scope(platform: str, target: str) -> dict[str, Any] | None:
    path = scope_path(platform, target)
    if not path.is_file():
        return None
    return read_json(path)


def empty_scope(platform: str, target: str, program_url: str = "") -> dict[str, Any]:
    return {
        "schema": SCHEMA_SCOPE,
        "platform": platform,
        "target": target,
        "program_url": program_url,
        "retrieved_utc": "",
        "source_url": program_url,
        "source_kind": "unrecorded",
        "retrieval_status": "missing",
        "source_hash": "",
        "in_scope": [],
        "out_of_scope": [],
        "permissions": [],
        "exclusions": [],
        "rate_limits": [],
        "known_issues": [],
        "ambiguous": [],
        "notes": "Official program rules are the authority. Local files must reflect them, not replace them.",
    }


def record_scope(platform: str, target: str, payload: dict[str, Any]) -> dict[str, Any]:
    current = load_scope(platform, target) or empty_scope(platform, target, payload.get("program_url") or "")
    for key in (
        "program_url",
        "source_url",
        "source_kind",
        "in_scope",
        "out_of_scope",
        "permissions",
        "exclusions",
        "rate_limits",
        "known_issues",
        "ambiguous",
        "notes",
        "raw_excerpt",
    ):
        if key in payload:
            current[key] = payload[key]
    current["schema"] = SCHEMA_SCOPE
    current["platform"] = platform
    current["target"] = target
    current["retrieved_utc"] = utc_now()
    current["retrieval_status"] = payload.get("retrieval_status") or "recorded"
    excerpt = current.get("raw_excerpt") or json_stable(current)
    current["source_hash"] = sha256_text(excerpt)
    write_json(scope_path(platform, target), current)
    return current


def json_stable(obj: dict[str, Any]) -> str:
    import json

    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def fetch_program_page(url: str, timeout: float = 20) -> dict[str, Any]:
    if not _public_https(url):
        raise ValueError("program URL must be public HTTPS")
    request = Request(url, headers={"User-Agent": "BB-Hunter-Workspace/scope-snapshot"})
    with build_opener(_PolicyRedirect).open(request, timeout=timeout) as resp:
        raw = resp.read(2 * 1024 * 1024)
        status = resp.status
        final_url = resp.geturl()
    lowered = raw.lower()
    login_walled = any(marker in lowered for marker in LOGIN_MARKERS) and b"in-scope" not in lowered and b"in scope" not in lowered
    return {
        "http_status": status,
        "final_url": final_url,
        "body_sha256": sha256_text(raw.decode("utf-8", errors="replace")),
        "bytes": len(raw),
        "login_walled": login_walled,
        "text_preview": raw.decode("utf-8", errors="replace")[:4000],
    }


def fetch_and_record(platform: str, target: str, url: str | None = None) -> dict[str, Any]:
    config = read_json(target_dir(platform, target) / "target.json")
    url = url or config.get("program_url") or ""
    if not url:
        raise ValueError("No program_url on target.json; pass --url or record from a saved brief")
    snapshot = fetch_program_page(url)
    payload = empty_scope(platform, target, url)
    payload["source_url"] = snapshot["final_url"]
    payload["source_kind"] = "official-program-url"
    payload["raw_excerpt"] = snapshot["text_preview"]
    if snapshot["login_walled"]:
        payload["retrieval_status"] = "login_required"
        payload["ambiguous"] = [
            {
                "item": "Full program policy is behind authentication",
                "resolution": "Save the signed-in brief locally and run scope record --from-file",
            }
        ]
        payload["notes"] = "Public fetch did not yield an authoritative in-scope list. Do not invent hosts."
    else:
        payload["retrieval_status"] = "fetched_public"
        payload["notes"] = "Public page snapshot stored. Parse in-scope hosts from the official text; do not add extras."
    payload["fetch_meta"] = {k: snapshot[k] for k in ("http_status", "final_url", "body_sha256", "bytes", "login_walled")}
    return record_scope(platform, target, payload)


def from_local_config(platform: str, target: str) -> dict[str, Any]:
    """Seed from target.json scope_hosts, labeled as local/unofficial."""
    config = read_json(target_dir(platform, target) / "target.json")
    hosts = config.get("scope_hosts") or []
    payload = empty_scope(platform, target, str(config.get("program_url") or ""))
    payload["source_kind"] = "local-target-json"
    payload["retrieval_status"] = "local_config_unverified"
    payload["in_scope"] = [{"kind": "host", "value": host, "notes": "Copied from target.json; not an official snapshot"} for host in hosts]
    payload["notes"] = "These hosts came from local target.json. Replace with an official program snapshot before expanding testing."
    return record_scope(platform, target, payload)


def host_verdict(scope: dict[str, Any], host: str) -> dict[str, Any]:
    host = host.lower().rstrip(".")
    in_scope = [str(item.get("value") or "").lower() for item in scope.get("in_scope") or [] if item.get("kind") in {"host", "wildcard", "url"}]
    out = [str(item.get("value") or "").lower() for item in scope.get("out_of_scope") or []]
    if any(_host_match(host, pattern) for pattern in out):
        return {"verdict": "deny", "reason": "Host is listed out of scope in the recorded policy."}
    if any(_host_match(host, pattern) for pattern in in_scope):
        if scope.get("retrieval_status") in {"missing", "local_config_unverified", "login_required"}:
            return {
                "verdict": "ambiguous",
                "reason": "Host matches a local list, but official policy is not recorded. Resolve before affected testing.",
            }
        return {"verdict": "allow", "reason": "Host matches recorded official in-scope entries."}
    if scope.get("ambiguous"):
        return {"verdict": "ambiguous", "reason": "Unresolved policy items exist. Resolve before affected testing."}
    if not in_scope:
        return {"verdict": "ambiguous", "reason": "No in-scope hosts recorded."}
    return {"verdict": "deny", "reason": "Host is not in the recorded in-scope list."}


def _host_match(host: str, pattern: str) -> bool:
    pattern = pattern.lower()
    if pattern.startswith("https://") or pattern.startswith("http://"):
        pattern = urlsplit(pattern).hostname or pattern
    if pattern.startswith("*."):
        suffix = pattern[1:]
        return host.endswith(suffix) and host != pattern[2:]
    return host == pattern


def check_base_url(platform: str, target: str, base_url: str, path: str = "/") -> dict[str, Any]:
    scope = load_scope(platform, target)
    host = urlsplit(base_url).hostname or ""
    if not scope:
        return {"verdict": "unscoped", "reason": "No scope.json. Record official policy before expanding testing.", "host": host}
    full = base_url.rstrip("/") + (path if path.startswith("/") else "/" + path)
    rules = scope.get("out_of_scope") or []
    if any(item.get("kind") == "url" and fnmatchcase(full, str(item.get("value") or "")) for item in rules):
        verdict = {"verdict": "deny", "reason": "Request URL matches a recorded exclusion."}
    else:
        url_rules = [item for item in scope.get("in_scope") or [] if item.get("kind") == "url"]
        url_allowed = any(fnmatchcase(full, str(item.get("value") or "")) for item in url_rules)
        host_rules = [item for item in scope.get("in_scope") or [] if item.get("kind") != "url"]
        host_verdict_result = host_verdict({**scope, "in_scope": host_rules}, host) if host_rules else {"verdict": "deny", "reason": "No matching host entry."}
        host_excluded = any(_host_match(host, str(item.get("value") or "")) for item in rules if item.get("kind") != "url")
        if host_excluded:
            verdict = {"verdict": "deny", "reason": "Host is listed out of scope in the recorded policy."}
        elif url_allowed and scope.get("retrieval_status") not in {"missing", "local_config_unverified", "login_required"}:
            verdict = {"verdict": "allow", "reason": "Request URL matches recorded official in-scope URL."}
        elif url_rules and not host_rules:
            verdict = {"verdict": "deny", "reason": "Request URL is not in the recorded in-scope list."}
        else:
            verdict = host_verdict_result
    verdict["host"] = host
    verdict["scope_retrieved_utc"] = scope.get("retrieved_utc")
    verdict["source_kind"] = scope.get("source_kind")
    return verdict


def require_authorized_execution(platform: str, target: str, base_url: str, *, lab: bool = False, path: str = "/") -> dict[str, Any]:
    """Fail closed before any target request, using the recorded program policy."""
    import libbb

    if lab != (platform == "lab"):
        raise ValueError("lab mode must match the lab platform")
    libbb.require_base(base_url, lab=lab)
    recorded = load_scope(platform, target)
    verdict = check_base_url(platform, target, base_url, path)
    if verdict["verdict"] != "allow":
        raise ValueError("Execution scope is not authorized: " + verdict["reason"])
    if not lab and (recorded or {}).get("source_kind") not in {"official-program-url", "official-brief-file"}:
        raise ValueError("Execution requires a recorded official program policy")
    if not lab:
        if not _public_https(str((recorded or {}).get("source_url") or "")):
            raise ValueError("Execution requires a public HTTPS policy source")
        excerpt = str((recorded or {}).get("raw_excerpt") or "")
        if not excerpt or sha256_text(excerpt) != recorded.get("source_hash"):
            raise ValueError("Execution requires an intact official policy excerpt")
        request_url = base_url.rstrip("/") + (path if path.startswith("/") else "/" + path)
        request_host = urlsplit(base_url).hostname or ""
        if not any(
            str(item.get("value") or "").lower() in excerpt.lower() and
            (fnmatchcase(request_url, str(item.get("value") or "")) if item.get("kind") == "url"
             else _host_match(request_host, str(item.get("value") or "")))
            for item in recorded.get("in_scope") or []
        ):
            raise ValueError("Recorded in-scope entry is not traceable to the policy excerpt")
    return verdict


def detect_update(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    changed = previous.get("source_hash") and previous.get("source_hash") != current.get("source_hash")
    return {
        "changed": bool(changed),
        "previous_utc": previous.get("retrieved_utc"),
        "current_utc": current.get("retrieved_utc"),
        "previous_hash": previous.get("source_hash"),
        "current_hash": current.get("source_hash"),
    }
