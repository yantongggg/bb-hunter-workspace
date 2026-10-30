#!/usr/bin/env python3
"""Shared HTTPS helpers for sequential, race, and A/B runners. Stdlib only."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

VARS = re.compile(r"[$][{]([A-Z][A-Za-z0-9_]*)[}]")
METHODS = {"GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"}
MAX_BODY = 1024 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def interpolate(value: str, extra: dict[str, str] | None = None) -> str:
    extra = extra or {}

    def subst(match: re.Match[str]) -> str:
        key = match.group(1)
        if key in extra:
            return str(extra[key])
        if key not in os.environ:
            raise ValueError("Missing environment variable: " + key)
        return os.environ[key]

    return VARS.sub(subst, value)


def expand(obj: Any, extra: dict[str, str] | None = None) -> Any:
    if isinstance(obj, str):
        return interpolate(obj, extra)
    if isinstance(obj, list):
        return [expand(x, extra) for x in obj]
    if isinstance(obj, dict):
        return {k: expand(v, extra) for k, v in obj.items()}
    return obj


def check_path(path: str) -> urllib.parse.SplitResult:
    parsed = urllib.parse.urlsplit(path)
    if not path.startswith("/") or path.startswith("//") or parsed.scheme or parsed.netloc or "\\" in path:
        raise ValueError("Case path must be same-host relative /path")
    return parsed


LAB_HOSTS = {"127.0.0.1", "localhost"}


def require_https_base(base: str) -> urllib.parse.SplitResult:
    parsed = urllib.parse.urlsplit(base)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("base_url must be a clean https:// host or path")
    return parsed


def require_base(base: str, lab: bool = False) -> urllib.parse.SplitResult:
    """HTTPS for live programs. Local lab targets may use http://127.0.0.1."""
    if not lab:
        return require_https_base(base)
    parsed = urllib.parse.urlsplit(base)
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in LAB_HOSTS:
        raise ValueError("lab base_url must be http(s)://127.0.0.1 or localhost")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("base_url must be a clean host or path")
    return parsed


def same_origin(base: str, url: str) -> bool:
    a, b = urllib.parse.urlsplit(base), urllib.parse.urlsplit(url)
    return (a.scheme.lower(), a.hostname, a.port) == (b.scheme.lower(), b.hostname, b.port)


def json_at(obj: Any, path: str) -> Any:
    if not path or path[0] in ".[":
        raise KeyError(path)
    cur = obj
    i = 0
    n = len(path)
    while i < n:
        if path[i] == ".":
            i += 1
            if i >= n or path[i] in ".[":
                raise KeyError(path)
            continue
        if path[i] == "[":
            end = path.find("]", i)
            if end < 0 or not isinstance(cur, list):
                raise KeyError(path)
            cur = cur[int(path[i + 1 : end])]
            i = end + 1
            continue
        start = i
        while i < n and path[i] not in ".[":
            i += 1
        key = path[start:i]
        if not isinstance(cur, dict) or key not in cur:
            raise KeyError(path)
        cur = cur[key]
    return cur


def try_json(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def json_probe(text: str, path: str) -> dict[str, Any]:
    data = try_json(text)
    if data is None:
        return {"exists": False, "type": None, "length": None}
    try:
        value = json_at(data, path)
    except (KeyError, IndexError, TypeError, ValueError):
        return {"exists": False, "type": None, "length": None}
    kind = type(value).__name__
    if value is None:
        kind = "null"
    length = len(value) if isinstance(value, (str, list, dict, bytes)) else None
    return {"exists": True, "type": kind, "length": length}


def top_level_keys(text: str) -> list[str]:
    data = try_json(text)
    if isinstance(data, dict):
        return sorted(str(k) for k in data.keys())
    return []


def evaluate_assert(assertion: dict[str, Any], status: int, text: str) -> dict[str, bool]:
    checks: dict[str, bool] = {}
    if "status" in assertion:
        target = assertion["status"]
        checks["status"] = status in target if isinstance(target, list) else status == target
    for snippet in assertion.get("body_contains", []):
        digest = hashlib.sha256(snippet.encode()).hexdigest()[:12]
        checks["contains_sha256:" + digest] = snippet in text
    for snippet in assertion.get("body_not_contains", []):
        digest = hashlib.sha256(snippet.encode()).hexdigest()[:12]
        checks["not_contains_sha256:" + digest] = snippet not in text
    for path in assertion.get("json_exists", []):
        checks["json_exists:" + path] = json_probe(text, path)["exists"]
    for path in assertion.get("json_absent", []):
        checks["json_absent:" + path] = not json_probe(text, path)["exists"]
    for path, expected in (assertion.get("json_type") or {}).items():
        checks["json_type:" + path] = json_probe(text, path)["type"] == expected
    for path, expected in (assertion.get("json_equals") or {}).items():
        data = try_json(text)
        try:
            checks["json_equals:" + path] = json_at(data, path) == expected
        except (KeyError, IndexError, TypeError, ValueError):
            checks["json_equals:" + path] = False
    return checks


def request_headers(headers: Any) -> dict[str, str]:
    if not isinstance(headers, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in headers.items()):
        raise ValueError("Headers must be string:string")
    if any(k.lower() == "host" for k in headers):
        raise ValueError("Host override not allowed")
    return headers


def encode_body(obj: Any, headers: dict[str, str]) -> bytes | None:
    if obj is None:
        return None
    if isinstance(obj, str):
        return obj.encode("utf-8")
    body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    if not any(k.lower() == "content-type" for k in headers):
        headers["Content-Type"] = "application/json"
    return body


def http_exchange(base: str, method: str, path: str, headers: dict[str, str], body_obj: Any, timeout: float,
                  *, platform: str, target: str, lab: bool = False,
                  max_response_bytes: int = MAX_BODY) -> dict[str, Any]:
    from bbintel.scope import require_authorized_execution
    require_authorized_execution(platform, target, base, lab=lab, path=path)
    check_path(path)
    if not isinstance(max_response_bytes, int) or not 1 <= max_response_bytes <= 8 * 1024 * 1024:
        raise ValueError("Response cap must be 1 byte to 8 MiB")
    url = base.rstrip("/") + path
    if not same_origin(base, url):
        raise ValueError("Request URL leaves configured origin")
    headers = request_headers(dict(headers))
    body = encode_body(body_obj, headers)
    request = urllib.request.Request(url, headers=headers, data=body, method=method)
    client = urllib.request.build_opener(NoRedirect)
    start = time.monotonic()
    header_names: list[str] = []
    try:
        with client.open(request, timeout=timeout) as resp:
            status = resp.status
            raw = resp.read(max_response_bytes)
            header_names = sorted({k.lower() for k in resp.headers.keys()})
    except urllib.error.HTTPError as err:
        status = err.code
        raw = err.read(max_response_bytes)
        header_names = sorted({k.lower() for k in (err.headers.keys() if err.headers else [])})
    ms = round((time.monotonic() - start) * 1000)
    text = raw.decode("utf-8", errors="replace")
    return {
        "status": status,
        "duration_ms": ms,
        "response_bytes_capped": len(raw),
        "response_sha256": hashlib.sha256(raw).hexdigest(),
        "response_header_names": header_names,
        "text": text,
    }


def actor_extra(config: dict[str, Any], actor_ref: str | None) -> dict[str, str]:
    if not actor_ref:
        return {}
    actors = config.get("actors") or {}
    spec = actors.get(actor_ref)
    if not isinstance(spec, dict):
        raise ValueError("Unknown actor_ref: " + actor_ref)
    token_env = spec.get("token_env")
    if not token_env:
        raise ValueError("actors." + actor_ref + " missing token_env")
    if token_env not in os.environ:
        raise ValueError("Missing environment variable: " + token_env)
    return {"ACTOR_TOKEN": os.environ[token_env]}


AUTH_HEADER_NAMES = ("authorization", "cookie", "api-key", "api_key", "token", "secret")


def has_auth_header(headers: dict[str, str]) -> bool:
    return any(any(part in name.lower() for part in AUTH_HEADER_NAMES) for name in headers)


def require_actor_credential(headers: dict[str, str], token: str) -> None:
    """Ensure the selected actor's token is actually sent in an auth header."""
    for name, value in headers.items():
        if any(part in name.lower() for part in AUTH_HEADER_NAMES) and token in re.split(r"[\s;,=]+", value):
            return
    raise ValueError("actor_ref credential is not present in request authentication headers")


def steps_of(case: dict[str, Any]) -> list[dict[str, Any]]:
    if case.get("steps"):
        if not isinstance(case["steps"], list) or not case["steps"]:
            raise ValueError("steps must be a non-empty list")
        return case["steps"]
    return [
        {
            "id": case.get("id", "request"),
            "request": case["request"],
            "assert": case.get("assert", {}),
            "extract": case.get("extract") or {},
            "actor_ref": case.get("actor_ref"),
        }
    ]


def extract_into(text: str, mapping: dict[str, str], bucket: dict[str, str]) -> dict[str, dict[str, Any]]:
    probes: dict[str, dict[str, Any]] = {}
    for name, path in (mapping or {}).items():
        if not re.fullmatch(r"[A-Z][A-Za-z0-9_]*", name):
            raise ValueError("extract name must be A-Z then alnum/underscore: " + name)
        probe = json_probe(text, path)
        probes[name] = {"path": path, **probe}
        if not probe["exists"]:
            raise ValueError("extract failed for " + name)
        data = try_json(text)
        value = json_at(data, path)
        if isinstance(value, (dict, list)):
            raise ValueError("extract must be a scalar: " + name)
        bucket[name] = str(value)
    return probes
