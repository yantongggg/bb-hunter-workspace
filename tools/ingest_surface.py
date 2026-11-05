#!/usr/bin/env python3
"""Extract endpoint and parameter *names* from local JS, HAR, or OpenAPI. Never stores secret values."""
from __future__ import annotations

import argparse
import json
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 8 * 1024 * 1024
PATH_RE = re.compile(r"""['"`](/[A-Za-z0-9_\-./{}:$~]+)['"`]""")
URL_RE = re.compile(r"""https?://[A-Za-z0-9._:-]+(/[A-Za-z0-9_\-./{}:~]*)?""")
FETCH_RE = re.compile(
    r"""(?:fetch|axios\.(?:get|post|put|patch|delete)|XMLHttpRequest)\s*\(\s*['"`]([^'"`]+)['"`]""",
    re.I,
)
PREFIX_ASSIGN_RE = re.compile(
    r'''\b([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*["'`]([A-Za-z0-9_-]+/)["'`]'''
)
OBJECT_ASSIGN_RE = re.compile(
    r'''\b([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*\{([^{}]{1,65536})\}''',
    re.S,
)
ROUTE_ENTRY_RE = re.compile(
    r'''\b([A-Z][A-Z0-9_]{1,})\s*:\s*["'`]([^"'`\r\n]{1,600})["'`]'''
)
ROUTE_USE_RE = re.compile(
    r'''\b([A-Za-z_$][A-Za-z0-9_$]*)\s*\+\s*([A-Za-z_$][A-Za-z0-9_$]*)\.([A-Z][A-Z0-9_]{1,})'''
)
PARAM_RE = re.compile(
    r"\b(userId|accountId|orgId|organizationId|tenantId|shopId|orderId|invoiceId|fileId|documentId|"
    r"customerId|profileId|memberId|role|isAdmin|redirect_uri|client_id|clientId|api[_-]?key)\b",
    re.I,
)
KIND_RES = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "aws_access_key_id"),
    (re.compile(r"sk_live_[0-9a-zA-Z]{20,}"), "stripe_live_key"),
    (re.compile(r"sk_test_[0-9a-zA-Z]{20,}"), "stripe_test_key"),
    (re.compile(r"ghp_[A-Za-z0-9]{20,}"), "github_pat"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private_key_block"),
]


def rel_path(url: str) -> str | None:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme and parsed.netloc:
        path = parsed.path or "/"
        return path
    if url.startswith("/"):
        return urllib.parse.urlsplit(url).path
    return None


def interesting_path(path: str) -> bool:
    lowered = path.lower()
    needles = (
        "/api",
        "/v1",
        "/v2",
        "/v3",
        "/graphql",
        "/admin",
        "/internal",
        "/export",
        "/webhook",
        "/oauth",
        "/auth",
        "/graphql",
        "/rest",
        "/rpc",
    )
    return any(n in lowered for n in needles)


def relative_api_path(value: str) -> str | None:
    """Return a safe slash-prefixed API-looking route constant."""
    candidate = value.replace("\\/", "/").split("?", 1)[0].strip()
    if candidate.startswith(("http://", "https://", "//")):
        return None
    candidate = "/" + candidate.lstrip("/")
    if "\\" in candidate or ".." in candidate.split("/"):
        return None
    if not re.fullmatch(r"/[A-Za-z0-9_\-./{}:$~<>]+", candidate):
        return None
    return candidate if interesting_path(candidate) else None


def route_constant_paths(text: str) -> set[str]:
    """Resolve minified `prefix + ROUTES.KEY` expressions without executing JS."""
    prefixes = {name: value for name, value in PREFIX_ASSIGN_RE.findall(text)}
    route_maps: dict[str, dict[str, str]] = {}
    standalone_by_map: dict[str, set[str]] = {}
    for match in OBJECT_ASSIGN_RE.finditer(text):
        name, body = match.groups()
        entries: dict[str, str] = {}
        standalone: set[str] = set()
        for key, value in ROUTE_ENTRY_RE.findall(body):
            path = relative_api_path(value)
            if path:
                entries[key] = value
                standalone.add(path)
        if entries:
            route_maps[name] = entries
            standalone_by_map[name] = standalone
    resolved: set[str] = set()
    prefixed_maps: set[str] = set()
    for prefix_name, routes_name, key in ROUTE_USE_RE.findall(text):
        prefix = prefixes.get(prefix_name)
        route = route_maps.get(routes_name, {}).get(key)
        if prefix is None or route is None:
            continue
        prefixed_maps.add(routes_name)
        combined = relative_api_path(prefix.rstrip("/") + "/" + route.lstrip("/"))
        if combined:
            resolved.add(combined)
    for name, paths in standalone_by_map.items():
        if name not in prefixed_maps:
            resolved.update(paths)
    return resolved


def scan_text(text: str, source: str) -> dict:
    paths = route_constant_paths(text)
    for match in PATH_RE.finditer(text):
        path = match.group(1)
        if interesting_path(path):
            paths.add(path.split("?")[0])
    for match in FETCH_RE.finditer(text):
        path = rel_path(match.group(1))
        if path:
            paths.add(path.split("?")[0])
    for match in URL_RE.finditer(text):
        path = rel_path(match.group(0))
        if path and interesting_path(path):
            paths.add(path.split("?")[0])
    params = sorted({m.group(1) for m in PARAM_RE.finditer(text)})
    secret_kinds = []
    for regex, kind in KIND_RES:
        for match in regex.finditer(text):
            line = text[: match.start()].count("\n") + 1
            secret_kinds.append({"kind": kind, "source": source, "line": line})
            break
    return {
        "paths": sorted(paths),
        "param_names": params,
        "secret_kinds": secret_kinds,
        "graphql_mentions": bool(re.search(r"\b(graphql|/graphql)\b", text, re.I)),
    }


def ingest_js(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    found = scan_text(text, str(path.name))
    found["source_type"] = "javascript"
    found["source"] = path.name
    return found


def ingest_html(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    found = scan_text(text, str(path.name))
    found["source_type"] = "html"
    found["source"] = path.name
    return found


def ingest_har(path: Path) -> dict:
    source_path = path
    data = json.loads(source_path.read_text(encoding="utf-8"))
    entries = (((data.get("log") or {}).get("entries")) or [])
    paths = []
    methods = {}
    param_names = set()
    for entry in entries:
        request = entry.get("request") or {}
        url = request.get("url") or ""
        parsed = urllib.parse.urlsplit(url)
        route = parsed.path or "/"
        method = str(request.get("method", "GET")).upper()
        paths.append(route)
        methods.setdefault(route, set()).add(method)
        for item in request.get("queryString") or []:
            if item.get("name"):
                param_names.add(item["name"])
        post = request.get("postData") or {}
        if post.get("text") and (post.get("mimeType") or "").startswith("application/json"):
            try:
                body = json.loads(post["text"])
            except json.JSONDecodeError:
                body = None
            if isinstance(body, dict):
                param_names.update(str(k) for k in body.keys())
    return {
        "source_type": "har",
        "source": source_path.name,
        "paths": sorted(set(paths)),
        "methods": {k: sorted(v) for k, v in sorted(methods.items())},
        "param_names": sorted(param_names),
        "secret_kinds": [],
        "graphql_mentions": any("/graphql" in p.lower() for p in paths),
        "entry_count": len(entries),
    }


def ingest_openapi(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    paths = data.get("paths") or {}
    methods = {}
    for route, ops in paths.items():
        if not isinstance(ops, dict):
            continue
        methods[route] = sorted(k.upper() for k in ops.keys() if k.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"})
    return {
        "source_type": "openapi",
        "source": path.name,
        "paths": sorted(paths.keys()),
        "methods": methods,
        "param_names": [],
        "secret_kinds": [],
        "graphql_mentions": any("graphql" in p.lower() for p in paths),
    }


def merge(results: list[dict]) -> dict:
    paths = sorted({p for item in results for p in item.get("paths", [])})
    params = sorted({p for item in results for p in item.get("param_names", [])})
    secrets = [s for item in results for s in item.get("secret_kinds", [])]
    methods: dict[str, set[str]] = {}
    for item in results:
        for route, verbs in (item.get("methods") or {}).items():
            methods.setdefault(route, set()).update(verbs)
    return {
        "sources": [item.get("source") for item in results],
        "paths": paths,
        "methods": {k: sorted(v) for k, v in sorted(methods.items())},
        "param_names": params,
        "secret_kinds": secrets,
        "graphql_mentions": any(item.get("graphql_mentions") for item in results),
        "note": "Paths and parameter names only. Secret values are never stored; secret_kinds lists detections by kind and line.",
    }


def render_markdown(merged: dict) -> str:
    lines = [
        "# Surface ingest",
        "",
        "Sources: " + ", ".join(merged["sources"]),
        "",
        "## Paths",
        "",
    ]
    for path in merged["paths"]:
        verbs = ",".join(merged["methods"].get(path, []))
        suffix = f" ({verbs})" if verbs else ""
        lines.append(f"- `{path}`{suffix}")
    if not merged["paths"]:
        lines.append("- none extracted")
    lines.extend(["", "## Parameter names", ""])
    lines.append(", ".join(f"`{p}`" for p in merged["param_names"]) or "none")
    lines.extend(["", "## Secret kinds (values discarded)", ""])
    if merged["secret_kinds"]:
        for item in merged["secret_kinds"]:
            lines.append(f"- {item['kind']} in `{item['source']}` line {item['line']}")
    else:
        lines.append("- none")
    lines.extend(
        [
            "",
            "Treat extracted paths as hypotheses until observed on an in-scope host.",
            "Do not copy this file into git if it contains out-of-scope host names you want to keep private; path strings alone are usually fine.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Local JS/HAR/OpenAPI surface extraction")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, help="Write merged JSON (markdown sibling .md if omitted suffix)")
    args = parser.parse_args()
    results = []
    for path in args.files:
        if not path.is_file():
            parser.error("Not a file: " + str(path))
        if path.stat().st_size > MAX_FILE:
            parser.error("File too large: " + path.name)
        suffix = path.suffix.lower()
        if suffix in {".js", ".mjs", ".cjs", ".ts", ".tsx"}:
            results.append(ingest_js(path))
        elif suffix in {".html", ".htm"}:
            results.append(ingest_html(path))
        elif suffix == ".har":
            results.append(ingest_har(path))
        elif suffix == ".json":
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                parser.error("Invalid JSON: " + path.name)
                return
            if isinstance(payload, dict) and "paths" in payload and ("openapi" in payload or "swagger" in payload):
                results.append(ingest_openapi(path))
            elif isinstance(payload, dict) and (payload.get("log") or {}).get("entries") is not None:
                results.append(ingest_har(path))
            else:
                results.append(scan_text(path.read_text(encoding="utf-8", errors="replace"), path.name) | {"source_type": "json-text", "source": path.name})
        else:
            results.append(ingest_js(path))
    merged = merge(results)
    text_md = render_markdown(merged)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        md = args.out.with_suffix(".md")
        md.write_text(text_md, encoding="utf-8")
        print("Wrote", args.out)
        print("Wrote", md)
    else:
        print(text_md)


if __name__ == "__main__":
    main()
