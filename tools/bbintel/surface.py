"""Surface Catalog learned from static artifacts and same-origin observations."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable

import libbb


MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_ENDPOINTS = 160
METHODS = {"GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"}
ACCESS_INTENTS = {"owner_only", "authenticated_shared", "public", "unknown"}
_SLOT = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
_TEMPLATE = re.compile(r"[$][{]([A-Za-z][A-Za-z0-9_]*)[}]")
_COLON_SLOT = re.compile(r"(?<=/):([A-Za-z][A-Za-z0-9_]*)(?=/|$)")
_ANGLE_SLOT = re.compile(r"<([A-Za-z][A-Za-z0-9_]*)>")
_QUOTED = re.compile(r'''[\"'`]([^\"'`\r\n]{1,400})[\"'`]''')
_AXIOS = re.compile(
    r'''(?:axios\s*\.\s*)?(get|post|put|patch|delete|head|options)\s*\(\s*[\"'`]([^\"'`]+)[\"'`]''',
    re.I,
)
_FETCH = re.compile(r'''fetch\s*\(\s*[\"'`]([^\"'`]+)[\"'`](?:\s*,\s*\{(.{0,500}?)\})?''', re.I | re.S)
_METHOD_IN_OPTIONS = re.compile(r'''method\s*:\s*[\"'`](GET|HEAD|OPTIONS|POST|PUT|PATCH|DELETE)[\"'`]''', re.I)
_SECRET_NAME = re.compile(r"token|secret|password|cookie|authorization|api[_-]?key", re.I)
_ROUTE_USE = re.compile(
    r'''\b([A-Za-z_$][A-Za-z0-9_$]*)\+([A-Za-z_$][A-Za-z0-9_$]*)\.([A-Z][A-Z0-9_]{1,})'''
)
_BODY_OBJECT = re.compile(r'''body\s*:\s*JSON\.stringify\s*\(\s*\{(.{0,1600}?)\}\s*\)''', re.I | re.S)
_OBJECT_KEY = re.compile(r'''(?:^|,)\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*:''')
_QUERY_NAME = re.compile(r'''[?&]([A-Za-z][A-Za-z0-9_]{0,63})=''')


def _interesting(path: str) -> bool:
    lower = path.lower()
    if any(part in lower for part in (
        "/api", "/v1", "/v2", "/v3", "/graphql", "/admin", "/internal",
        "/export", "/webhook", "/oauth", "/auth", "/rest", "/rpc",
    )):
        return True
    # Versioned and service-style APIs must not disappear merely because their
    # vocabulary was absent from the original shortlist. Static assets remain
    # excluded; paths still pass same-origin and normalization checks elsewhere.
    return bool(re.search(r"(?:^|/)v[0-9]+(?:/|$)", lower) or
                re.search(r"(?:^|/)(?:service|gateway|backend)(?:/|$)", lower))


def _clean_name(name: str) -> str | None:
    name = urllib.parse.unquote(str(name)).strip()
    return name if _SLOT.fullmatch(name) and not _SECRET_NAME.search(name) else None


def normalize_template(raw: str) -> tuple[str, list[str], list[str]] | None:
    """Return same-origin path template, path slots, and query parameter names."""
    if not isinstance(raw, str) or not raw or len(raw) > 600:
        return None
    candidate = raw.replace("\\/", "/")
    parsed = urllib.parse.urlsplit(candidate)
    if parsed.scheme or parsed.netloc:
        candidate = parsed.path or "/"
        query = parsed.query
    else:
        query = parsed.query
        candidate = parsed.path
    if not candidate.startswith("/") or candidate.startswith("//") or "\\" in candidate or ".." in candidate.split("/"):
        return None
    candidate = _TEMPLATE.sub(lambda m: "{" + m.group(1) + "}", candidate)
    candidate = _COLON_SLOT.sub(lambda m: "{" + m.group(1) + "}", candidate)
    candidate = _ANGLE_SLOT.sub(lambda m: "{" + m.group(1) + "}", candidate)
    slots = []
    for name in re.findall(r"[{]([^{}]+)[}]", candidate):
        clean = _clean_name(name)
        if clean is None:
            return None
        slots.append(clean)
    if "{" in candidate.replace("{{", "") and not slots:
        return None
    params = []
    for name, _ in urllib.parse.parse_qsl(query, keep_blank_values=True):
        clean = _clean_name(name)
        if clean:
            params.append(clean)
    return candidate, sorted(set(slots)), sorted(set(params))


def _endpoint_id(path: str) -> str:
    return "ep-" + hashlib.sha256(path.encode()).hexdigest()[:12]


class SurfaceCatalog:
    """Merge source adapters into a bounded executor allowlist."""

    def __init__(self) -> None:
        self._rows: dict[str, dict[str, Any]] = {}
        self.source_summaries: list[dict[str, Any]] = []

    def add(self, raw_path: str, *, methods: Iterable[str] = (), source: str,
            source_type: str, confidence: str = "inferred", query_params: Iterable[str] = (),
            body_fields: Iterable[str] = ()) -> dict[str, Any] | None:
        normalized = normalize_template(raw_path)
        if normalized is None:
            return None
        path, path_slots, query_from_path = normalized
        if not _interesting(path):
            return None
        endpoint_id = _endpoint_id(path)
        if endpoint_id not in self._rows and len(self._rows) >= MAX_ENDPOINTS:
            raise ValueError("Surface Catalog endpoint limit exceeded")
        verbs = {str(method).upper() for method in methods if str(method).upper() in METHODS}
        query = {name for name in (*query_from_path, *query_params) if _clean_name(name)}
        body = {name for name in body_fields if _clean_name(name)}
        row = self._rows.setdefault(endpoint_id, {
            "id": endpoint_id, "path_template": path, "methods": set(),
            "path_slots": path_slots, "query_slots": set(), "body_slots": set(),
            "sources": [], "confidence": "inferred", "observations": [],
            "access_intent": "unknown", "access_intent_evidence": [],
            "access_intent_conflict": False,
        })
        row["methods"].update(verbs)
        row["query_slots"].update(query)
        row["body_slots"].update(body)
        provenance = {"source": str(source)[:240], "type": source_type,
                      "confidence": confidence}
        if provenance not in row["sources"]:
            row["sources"].append(provenance)
        if confidence == "observed":
            row["confidence"] = "observed"
        return row

    def classify_access_intent(self, path_template: str, *, intent: str,
                               source: str, evidence_kind: str, lab: bool = False) -> None:
        normalized = normalize_template(path_template)
        if normalized is None or intent not in ACCESS_INTENTS or intent == "unknown":
            raise ValueError("Invalid access-intent classification")
        endpoint_id = _endpoint_id(normalized[0])
        if endpoint_id not in self._rows:
            raise ValueError("Access intent references an undiscovered endpoint")
        if evidence_kind not in {"operator_policy", "openapi_security", "fixture_oracle"}:
            raise ValueError("Access intent requires independent policy evidence")
        if evidence_kind == "fixture_oracle" and not lab:
            raise ValueError("Fixture-oracle access intent is allowed only for local lab evaluation")
        source_text = str(source).strip()
        if not source_text:
            raise ValueError("Access intent evidence requires a non-empty source")
        row = self._rows[endpoint_id]
        evidence = {"kind": evidence_kind, "source": source_text[:240]}
        if row["access_intent_conflict"] or row["access_intent"] not in {"unknown", intent}:
            row["access_intent"] = "unknown"
            row["access_intent_conflict"] = True
            row["access_intent_evidence"].append({**evidence, "conflict": True})
            return
        row["access_intent"] = intent
        if evidence not in row["access_intent_evidence"]:
            row["access_intent_evidence"].append(evidence)

    def mark_observed(self, endpoint_id: str, method: str, status: int, actor: str) -> None:
        row = self._rows.get(endpoint_id)
        if row is None:
            raise ValueError("Unknown endpoint")
        method = method.upper()
        if method not in METHODS:
            raise ValueError("Unsupported method")
        row["methods"].add(method)
        row["confidence"] = "observed"
        row["observations"].append({"method": method, "status": int(status), "actor": actor})

    def get(self, endpoint_id: str) -> dict[str, Any]:
        if endpoint_id not in self._rows:
            raise ValueError("Unknown Surface Catalog endpoint")
        return self._public_row(self._rows[endpoint_id])

    @staticmethod
    def _public_row(row: dict[str, Any]) -> dict[str, Any]:
        return {**row, "methods": sorted(row["methods"]) or ["GET"],
                "query_slots": sorted(row["query_slots"]),
                "body_slots": sorted(row["body_slots"]),
                "sources": list(row["sources"]), "observations": list(row["observations"])}

    def endpoints(self) -> list[dict[str, Any]]:
        return [self._public_row(row) for row in sorted(self._rows.values(), key=lambda item: item["path_template"])]

    def prompt_view(self, limit: int = 80) -> list[dict[str, Any]]:
        rows = []
        for row in self.endpoints()[:limit]:
            rows.append({key: row[key] for key in (
                "id", "path_template", "methods", "path_slots", "query_slots",
                "body_slots", "confidence", "observations",
            )})
        return rows

    def binding_hints(self) -> list[dict[str, str]]:
        """Return safe, source-derived response names that may become bindings.

        Route and query slots are executor allowlist material, not target answers.
        Supplying them to the Observation Graph lets an opaque scalar become a
        reusable reference only when first-party surface evidence shows where it
        can be used. Body fields are deliberately excluded: a writable field is
        not evidence that a response scalar identifies a resource.
        """
        hints: set[tuple[str, str]] = set()
        for row in self.endpoints():
            for name in row["path_slots"]:
                hints.add((name, "path"))
            for name in row["query_slots"]:
                hints.add((name, "query"))
        return [{"name": name, "location": location}
                for name, location in sorted(hints)]

    def to_dict(self) -> dict[str, Any]:
        return {"schema": "bbintel.surface_catalog.v1", "endpoints": self.endpoints(),
                "sources": self.source_summaries}

    def restore_checkpoint(self, value: dict[str, Any]) -> None:
        """Restore the bounded catalog state recorded beside a bridge session."""
        if (not isinstance(value, dict) or
                value.get("schema") != "bbintel.surface_catalog.v1" or
                not isinstance(value.get("endpoints"), list) or
                len(value["endpoints"]) > MAX_ENDPOINTS):
            raise ValueError("Invalid Surface Catalog checkpoint")
        restored: dict[str, dict[str, Any]] = {}
        for public in value["endpoints"]:
            if not isinstance(public, dict):
                raise ValueError("Invalid Surface Catalog endpoint checkpoint")
            normalized = normalize_template(str(public.get("path_template") or ""))
            if normalized is None or _endpoint_id(normalized[0]) != public.get("id"):
                raise ValueError("Surface Catalog checkpoint endpoint identity mismatch")
            row = {
                "id": public["id"], "path_template": normalized[0],
                "methods": set(public.get("methods") or []),
                "path_slots": list(normalized[1]),
                "query_slots": set(public.get("query_slots") or []),
                "body_slots": set(public.get("body_slots") or []),
                "sources": list(public.get("sources") or []),
                "confidence": str(public.get("confidence") or "inferred"),
                "observations": list(public.get("observations") or []),
                "access_intent": str(public.get("access_intent") or "unknown"),
                "access_intent_evidence": list(public.get("access_intent_evidence") or []),
                "access_intent_conflict": bool(public.get("access_intent_conflict")),
            }
            if (not row["methods"] <= METHODS or
                    not row["query_slots"] <= set(_clean_name(name) for name in row["query_slots"]) or
                    not row["body_slots"] <= set(_clean_name(name) for name in row["body_slots"])):
                raise ValueError("Surface Catalog checkpoint contains unsafe slots")
            restored[row["id"]] = row
        self._rows = restored
        self.source_summaries = list(value.get("sources") or [])


class _HTMLAssets(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.scripts: list[str] = []
        self.inline: list[str] = []
        self._inside_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "script":
            return
        self._inside_script = True
        source = dict(attrs).get("src")
        if source:
            self.scripts.append(source)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script":
            self._inside_script = False

    def handle_data(self, data: str) -> None:
        if self._inside_script and data.strip():
            self.inline.append(data)


def ingest_javascript_text(text: str, source: str, catalog: SurfaceCatalog) -> dict[str, Any]:
    added: set[str] = set()
    # Resolve common minified-client constants such as
    # prefix="identity/", routes={GET_USER:"api/v2/user/dashboard"},
    # followed by client.get(prefix+routes.GET_USER).
    constants = {match.group(1): match.group(2) for match in re.finditer(
        r'''(?:^|[;,])(?:const|let|var)?\s*([A-Za-z_$][A-Za-z0-9_$]*)=[\"']([^\"']{1,160})[\"']''', text)}
    properties = {match.group(1): match.group(2) for match in re.finditer(
        r'''\b([A-Z][A-Z0-9_]{1,})\s*:\s*[\"']([^\"']{1,240})[\"']''', text)}
    direct_methods: dict[tuple[str, str, str], set[str]] = {}
    route_body_fields: dict[tuple[str, str, str], set[str]] = {}
    route_query_fields: dict[tuple[str, str, str], set[str]] = {}
    # Associate minified first-party fetch options with their symbolic route.
    # The bounded function window deliberately handles only flat JSON bodies;
    # nested/request-specific values remain unknown instead of being guessed.
    for match in _ROUTE_USE.finditer(text):
        route_key = match.groups()
        window = text[match.end():match.end() + 3000]
        boundaries = [index for marker in ("function*", "function ")
                      if (index := window.find(marker)) >= 0]
        if boundaries:
            window = window[:min(boundaries)]
        method_match = _METHOD_IN_OPTIONS.search(window)
        if method_match:
            direct_methods.setdefault(route_key, set()).add(method_match.group(1).upper())
        body_match = _BODY_OBJECT.search(window)
        if body_match:
            fields = {_clean_name(name) for name in _OBJECT_KEY.findall(body_match.group(1))}
            route_body_fields.setdefault(route_key, set()).update(name for name in fields if name)
        query = {_clean_name(name) for name in _QUERY_NAME.findall(window)}
        route_query_fields.setdefault(route_key, set()).update(name for name in query if name)
    for match in re.finditer(
            r'''(?:\.|\b)(get|post|put|patch|delete|head|options)\s*\(\s*([A-Za-z_$][A-Za-z0-9_$]*)\+([A-Za-z_$][A-Za-z0-9_$]*)\.([A-Z][A-Z0-9_]{1,})''',
            text, re.I):
        direct_methods.setdefault((match.group(2), match.group(3), match.group(4)), set()).add(match.group(1).upper())
    for match in re.finditer(
            r'''(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)=([A-Za-z_$][A-Za-z0-9_$]*)\+([A-Za-z_$][A-Za-z0-9_$]*)\.([A-Z][A-Z0-9_]{1,}).{0,1000}?fetch\(\1,\{.{0,500}?method:[\"'](GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)[\"']''',
            text, re.I | re.S):
        direct_methods.setdefault((match.group(2), match.group(3), match.group(4)), set()).add(match.group(5).upper())
    for match in re.finditer(
            r'''\b([A-Za-z_$][A-Za-z0-9_$]*)\+([A-Za-z_$][A-Za-z0-9_$]*)\.([A-Z][A-Z0-9_]{1,})''', text):
        prefix, obj, key = match.groups()
        if prefix not in constants or key not in properties:
            continue
        raw = "/" + constants[prefix].strip("/") + "/" + properties[key].lstrip("/")
        route_key = (prefix, obj, key)
        row = catalog.add(
            raw, methods=direct_methods.get(route_key, ()), source=source,
            source_type="javascript", confidence="inferred",
            query_params=route_query_fields.get(route_key, ()),
            body_fields=route_body_fields.get(route_key, ()),
        )
        if row:
            added.add(row["id"])
    for match in _AXIOS.finditer(text):
        row = catalog.add(match.group(2), methods=[match.group(1)], source=source,
                          source_type="javascript", confidence="inferred")
        if row:
            added.add(row["id"])
    for match in _FETCH.finditer(text):
        option_match = _METHOD_IN_OPTIONS.search(match.group(2) or "")
        method = option_match.group(1) if option_match else "GET"
        row = catalog.add(match.group(1), methods=[method], source=source,
                          source_type="javascript", confidence="inferred")
        if row:
            added.add(row["id"])
    for match in _QUOTED.finditer(text):
        raw = match.group(1)
        if "/" not in raw:
            continue
        row = catalog.add(raw, source=source, source_type="javascript", confidence="inferred")
        if row:
            added.add(row["id"])
    summary = {"source": source, "type": "javascript", "endpoint_count": len(added)}
    catalog.source_summaries.append(summary)
    return summary


def ingest_html_text(text: str, source: str, catalog: SurfaceCatalog) -> tuple[dict[str, Any], list[str]]:
    parser = _HTMLAssets()
    parser.feed(text)
    before = len(catalog.endpoints())
    for index, inline in enumerate(parser.inline[:20]):
        ingest_javascript_text(inline, f"{source}#inline-{index + 1}", catalog)
    summary = {"source": source, "type": "html", "endpoint_count": len(catalog.endpoints()) - before,
               "script_count": len(parser.scripts)}
    catalog.source_summaries.append(summary)
    return summary, parser.scripts[:20]


def ingest_har_data(data: dict[str, Any], source: str, catalog: SurfaceCatalog) -> dict[str, Any]:
    entries = (((data.get("log") or {}).get("entries")) or [])
    added: set[str] = set()
    for entry in entries[:2000]:
        request = entry.get("request") or {}
        raw_url = str(request.get("url") or "")
        query = [str(item.get("name")) for item in request.get("queryString") or [] if item.get("name")]
        body_fields: list[str] = []
        post = request.get("postData") or {}
        if str(post.get("mimeType") or "").startswith("application/json") and post.get("text"):
            try:
                body = json.loads(post["text"])
            except (TypeError, ValueError):
                body = None
            if isinstance(body, dict):
                body_fields = [str(key) for key in body]
        row = catalog.add(raw_url, methods=[request.get("method", "GET")], source=source,
                          source_type="har", confidence="observed", query_params=query,
                          body_fields=body_fields)
        if row:
            added.add(row["id"])
    summary = {"source": source, "type": "har", "endpoint_count": len(added),
               "entry_count": len(entries)}
    catalog.source_summaries.append(summary)
    return summary


def _schema_fields(schema: Any) -> list[str]:
    if not isinstance(schema, dict):
        return []
    properties = schema.get("properties") or {}
    return [str(name) for name in properties if _clean_name(str(name))]


def ingest_openapi_data(data: dict[str, Any], source: str, catalog: SurfaceCatalog) -> dict[str, Any]:
    paths = data.get("paths") or {}
    added: set[str] = set()
    for route, path_item in list(paths.items())[:1000]:
        if not isinstance(path_item, dict):
            continue
        inherited = path_item.get("parameters") or []
        for method, operation in path_item.items():
            upper = str(method).upper()
            if upper not in METHODS or not isinstance(operation, dict):
                continue
            query: list[str] = []
            for param in [*inherited, *(operation.get("parameters") or [])]:
                if isinstance(param, dict) and param.get("in") == "query" and param.get("name"):
                    query.append(str(param["name"]))
            body: list[str] = []
            content = ((operation.get("requestBody") or {}).get("content") or {})
            for media in content.values():
                body.extend(_schema_fields((media or {}).get("schema")))
            row = catalog.add(str(route), methods=[upper], source=source, source_type="openapi",
                              confidence="inferred", query_params=query, body_fields=body)
            if row:
                added.add(row["id"])
    summary = {"source": source, "type": "openapi", "endpoint_count": len(added)}
    catalog.source_summaries.append(summary)
    return summary


def ingest_file(path: Path, catalog: SurfaceCatalog) -> dict[str, Any]:
    if not path.is_file() or path.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("Surface source is missing or too large: " + path.name)
    suffix = path.suffix.lower()
    if suffix in {".js", ".mjs", ".cjs", ".ts", ".tsx"}:
        return ingest_javascript_text(path.read_text(encoding="utf-8", errors="replace"), path.name, catalog)
    if suffix in {".html", ".htm"}:
        return ingest_html_text(path.read_text(encoding="utf-8", errors="replace"), path.name, catalog)[0]
    if suffix == ".har":
        return ingest_har_data(json.loads(path.read_text(encoding="utf-8")), path.name, catalog)
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "openapi" in data and "paths" in data:
            return ingest_openapi_data(data, path.name, catalog)
        if isinstance(data, dict) and "log" in data:
            return ingest_har_data(data, path.name, catalog)
    raise ValueError("Unsupported Surface Catalog source: " + path.name)


def discover_live(base: str, *, platform: str, target: str, lab: bool,
                  entry_paths: Iterable[str] = ("/",), auth_headers: dict[str, str] | None = None) -> tuple[SurfaceCatalog, list[dict[str, Any]]]:
    """Fetch bounded authorized HTML entrypoints and same-origin script assets."""
    catalog = SurfaceCatalog()
    observations: list[dict[str, Any]] = []
    seen_assets: set[str] = set()
    for entry in list(entry_paths)[:4]:
        libbb.check_path(entry)
        response = libbb.http_exchange(base, "GET", entry, auth_headers or {}, None, 12,
                                       platform=platform, target=target, lab=lab)
        observations.append({"kind": "surface_entry", "path": entry, "status": response["status"],
                             "response_sha256": response["response_sha256"]})
        _, scripts = ingest_html_text(response["text"], entry, catalog)
        for source in scripts:
            absolute = urllib.parse.urljoin(base.rstrip("/") + entry, source)
            if not libbb.same_origin(base, absolute):
                continue
            path = urllib.parse.urlsplit(absolute).path
            if path in seen_assets or len(seen_assets) >= 20:
                continue
            seen_assets.add(path)
            asset = libbb.http_exchange(base, "GET", path, {}, None, 12,
                                        platform=platform, target=target, lab=lab,
                                        max_response_bytes=MAX_SOURCE_BYTES)
            observations.append({"kind": "surface_asset", "path": path, "status": asset["status"],
                                 "response_sha256": asset["response_sha256"]})
            if asset["status"] < 400:
                ingest_javascript_text(asset["text"], path, catalog)
    return catalog, observations


def merge_catalogs(left: SurfaceCatalog, right: SurfaceCatalog) -> SurfaceCatalog:
    for row in right.endpoints():
        left.add(row["path_template"], methods=row["methods"], source="merged-catalog",
                 source_type="catalog", confidence=row["confidence"],
                 query_params=row["query_slots"], body_fields=row["body_slots"])
    left.source_summaries.extend(right.source_summaries)
    return left
