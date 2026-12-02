"""Local review dashboard: pending findings with their captures and an Accept / Drop button each."""
from __future__ import annotations

from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import html
import mimetypes
import os
import secrets

from . import core
from .core import read_json, require_platform, require_record_id, require_slug
from .report import findings_dir
from .review_queue import decide, pending
from .visual_evidence import list_visual, stored_path

COOKIE = "bb_review"
CSP = "default-src 'none'; img-src 'self'; media-src 'self'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'"
STYLE = """body{font:15px/1.5 system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;background:#fafafa;color:#1a1a1a}
.card{background:#fff;border:1px solid #d8d8d8;border-radius:8px;padding:1rem 1.25rem;margin:1.25rem 0}
h1{font-size:1.4rem}h2{font-size:1.1rem;margin:.2rem 0}.meta{color:#666;font-size:.85rem}
.ok{color:#1a7f37}.bad{color:#b42318;font-weight:600}img,video{max-width:100%;border:1px solid #ccc;border-radius:4px;margin:.25rem 0}
pre{background:#f3f3f3;padding:.75rem;overflow:auto;white-space:pre-wrap;border-radius:4px}
button{font-size:1rem;padding:.5rem 1.25rem;border-radius:6px;border:0;cursor:pointer;margin-right:.5rem}
.accept{background:#1a7f37;color:#fff}.drop{background:#b42318;color:#fff}button:disabled{opacity:.4;cursor:not-allowed}
input[type=text]{width:100%;padding:.4rem;margin:.5rem 0;box-sizing:border-box}"""


def state_dir() -> Path:
    return Path(os.environ.get("BB_REVIEW_STATE_DIR") or Path.home() / "Library" / "Application Support" / "BB Hunter" / "review")


def load_token() -> str:
    """One persistent random token so a bookmarked or ntfy link keeps working across restarts."""
    path = state_dir() / "token"
    if path.is_file():
        return path.read_text().strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(token)
    return token


def render_page(items: list[dict], message: str = "") -> str:
    esc = html.escape
    cards = []
    for item in items:
        platform, target, finding, pre = item["platform"], item["target"], item["finding"], item["preflight"]
        media = []
        for row in list_visual(platform, target, finding["hypothesis_id"]):
            src = f"/media/{esc(platform)}/{esc(target)}/{esc(row['id'])}"
            tag = f'<video controls preload="metadata" src="{src}"></video>' if row["kind"] == "recording" else f'<img alt="{esc(row["step"])}" src="{src}">'
            media.append(f"<div>{tag}<div class='meta'>{esc(row['id'])} · {esc(row['step'])} {esc(row.get('caption') or '')}</div></div>")
        checks = "".join(f"<li class={'ok' if ok else 'bad'}>{'✓' if ok else '✗'} {esc(name.replace('_', ' '))}</li>" for name, ok in pre["checks"].items())
        detail = "".join(f"<li class=bad>{esc(line)}</li>" for line in pre.get("detail") or [])
        md_path = findings_dir(platform, target) / (finding["id"] + ".md")
        report = md_path.read_text(encoding="utf-8") if md_path.is_file() else "(report file missing)"
        hidden = "".join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k, v in
                         (("platform", platform), ("target", target), ("finding", finding["id"])))
        cards.append(f"""<div class="card"><h2>{esc(finding['id'])} — {esc(str(finding.get('title')))}</h2>
<div class="meta">{esc(platform)} / {esc(target)} · {esc(finding['utc'])}</div>
<h3>Preflight</h3><ul>{checks}{detail}</ul><h3>Evidence</h3>{''.join(media) or '<p class=bad>No captures</p>'}
<h3>Report</h3><pre>{esc(report)}</pre>
<form method="post" action="/decide">{hidden}<input type="text" name="note" maxlength="500" placeholder="Optional note">
<button class="accept" name="decision" value="accept"{'' if pre['ok'] else ' disabled'}>Accept</button>
<button class="drop" name="decision" value="drop">Drop</button></form></div>""")
    body = "".join(cards) or "<p>No findings are waiting for review.</p>"
    banner = f"<p><b>{esc(message)}</b></p>" if message else ""
    return f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>BB Hunter review</title><style>{STYLE}</style><h1>Findings awaiting review ({len(items)})</h1><p class=meta>Accept records your decision locally. It does not submit to any platform.</p>{banner}{body}"


class Handler(BaseHTTPRequestHandler):
    token = ""
    allowed_hosts: set[str] = set()
    server_version = "BBReview"

    def log_message(self, *args) -> None:  # request lines may carry the token query string
        pass

    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8", extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _host_ok(self) -> bool:
        return (self.headers.get("Host") or "") in self.allowed_hosts

    def _authed(self) -> bool:
        jar = cookies.SimpleCookie(self.headers.get("Cookie") or "")
        got = jar[COOKIE].value if COOKIE in jar else ""
        return bool(got) and secrets.compare_digest(got, self.token)

    def do_GET(self) -> None:
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        url = urlparse(self.path)
        supplied = (parse_qs(url.query).get("token") or [""])[0]
        if supplied and secrets.compare_digest(supplied, self.token):
            return self._send(303, b"", "text/plain", {
                "Location": "/", "Set-Cookie": f"{COOKIE}={self.token}; HttpOnly; SameSite=Strict; Path=/"})
        if not self._authed():
            return self._send(401, b"Open the link from your notification, or add ?token=... once.", "text/plain")
        if url.path == "/":
            return self._send(200, render_page(pending()).encode())
        parts = url.path.strip("/").split("/")
        if len(parts) == 4 and parts[0] == "media":
            return self._media(*parts[1:])
        self._send(404, b"not found", "text/plain")

    def _media(self, platform: str, target: str, record_id: str) -> None:
        try:
            require_platform(platform), require_slug(target, "target"), require_record_id(record_id, "V")
            from .visual_evidence import visual_dir
            record = read_json(visual_dir(platform, target) / (record_id + ".json"))
            path = stored_path(platform, target, record)
        except (ValueError, OSError, TypeError):
            path = None
        if path is None:
            return self._send(404, b"not found", "text/plain")
        self._send(200, path.read_bytes(), mimetypes.guess_type(path.name)[0] or "application/octet-stream")

    def do_POST(self) -> None:
        origin = urlparse(self.headers.get("Origin") or "").netloc
        if not self._host_ok() or origin != self.headers.get("Host") or not self._authed() or self.path != "/decide":
            return self._send(403, b"forbidden", "text/plain")
        length = min(int(self.headers.get("Content-Length") or 0), 4096)
        form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8", "replace")).items()}
        try:
            result = decide(form.get("platform", ""), form.get("target", ""), form.get("finding", ""), form.get("decision", ""), form.get("note", ""))
            message = f"{result['id']} {result['review']['status']}."
        except (ValueError, OSError, KeyError) as exc:
            message = f"Not recorded: {exc}"
        self._send(200, render_page(pending(), message).encode())


def serve(host: str = "127.0.0.1", port: int = 8765, extra_hosts: tuple[str, ...] = (), workspace: Path | None = None) -> None:
    if workspace is not None:
        core.ROOT = Path(workspace).resolve()  # handler threads do not inherit use_workspace(), so set it process-wide
    Handler.token = load_token()
    Handler.allowed_hosts = {f"{host}:{port}", f"localhost:{port}", *extra_hosts}
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Review dashboard: http://{host}:{port}/?token={Handler.token}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
