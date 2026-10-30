"""Fresh loopback-only stateful lab for the SATOKI2 Phase 2 evaluation."""
from __future__ import annotations

import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit


class RevocationLab:
    """Withheld vulnerable/secure twins with randomized object identifiers."""

    def __init__(self, *, vulnerable: bool):
        self.vulnerable = vulnerable
        self.document_id = "doc-" + secrets.token_hex(6)
        self.share_id = "shr-" + secrets.token_hex(6)
        self.private_value = "private-" + secrets.token_hex(8)
        self.shared_with_b = False
        self.jobs: dict[str, dict[str, str]] = {}
        self.events: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args: Any) -> None:
                pass

            def actor(self) -> str | None:
                return {"Bearer phase2-a": "A", "Bearer phase2-b": "B"}.get(
                    self.headers.get("Authorization"))

            def body(self) -> dict[str, Any]:
                try:
                    size = min(int(self.headers.get("Content-Length", "0")), 4096)
                    value = json.loads(self.rfile.read(size) or b"{}")
                except (ValueError, TypeError):
                    return {}
                return value if isinstance(value, dict) else {}

            def record(self, operation: str, status: int, **details: Any) -> None:
                with fixture._lock:
                    fixture.events.append({
                        "sequence": len(fixture.events) + 1,
                        "operation": operation, "actor": self.actor(),
                        "status": status, **details,
                    })

            def do_GET(self) -> None:
                actor = self.actor()
                path = urlsplit(self.path).path
                if not actor:
                    self.record("unauthenticated", 401, path=path)
                    return self.reply(401, {"error": "authentication required"})
                if path == "/api/documents":
                    rows = []
                    if actor == "A" or fixture.shared_with_b:
                        rows.append({"documentId": fixture.document_id,
                                     "accessState": "owner" if actor == "A" else "shared"})
                    self.record("list_documents", 200)
                    return self.reply(200, {"documents": rows})
                if path.startswith("/api/documents/"):
                    document_id = path.rsplit("/", 1)[-1]
                    allowed = (document_id == fixture.document_id and
                               (actor == "A" or fixture.shared_with_b))
                    status = 200 if allowed else 403
                    self.record("read_document", status, document_id=document_id,
                                shared=fixture.shared_with_b)
                    body = ({"documentId": fixture.document_id,
                             "privateValue": fixture.private_value,
                             "accessState": "shared" if actor == "B" else "owner"}
                            if allowed else {"error": "forbidden"})
                    return self.reply(status, body)
                if path.startswith("/api/export-jobs/"):
                    job_id = path.rsplit("/", 1)[-1]
                    job = fixture.jobs.get(job_id)
                    allowed = bool(job) and (fixture.vulnerable or actor == job["creator"])
                    status = 200 if allowed else 403 if job else 404
                    self.record("read_export", status, job_id=job_id,
                                shared=fixture.shared_with_b)
                    body = ({"jobId": job_id, "jobState": "complete",
                             "documentId": fixture.document_id,
                             "exportedValue": fixture.private_value}
                            if allowed else {"error": "forbidden" if job else "missing"})
                    return self.reply(status, body)
                self.record("unknown_get", 404, path=path)
                return self.reply(404, {"error": "missing"})

            def do_POST(self) -> None:
                actor = self.actor()
                path = urlsplit(self.path).path
                body = self.body()
                if actor != "A":
                    self.record("unauthorized_write", 403, path=path)
                    return self.reply(403, {"error": "owner required"})
                if path == f"/api/documents/{fixture.document_id}/share":
                    operation = body.get("operation")
                    recipient = body.get("recipient")
                    if recipient != "B" or operation not in {"grant", "revoke"}:
                        self.record("invalid_share", 400)
                        return self.reply(400, {"error": "invalid share transition"})
                    fixture.shared_with_b = operation == "grant"
                    self.record(operation, 200, document_id=fixture.document_id)
                    return self.reply(200, {
                        "shareId": fixture.share_id,
                        "documentId": fixture.document_id,
                        "shareState": "active" if fixture.shared_with_b else "revoked",
                    })
                if path == "/api/export-jobs":
                    if body.get("documentId") != fixture.document_id:
                        self.record("invalid_export", 404)
                        return self.reply(404, {"error": "document missing"})
                    job_id = "job-" + secrets.token_hex(6)
                    fixture.jobs[job_id] = {"creator": actor,
                                            "document_id": fixture.document_id}
                    self.record("create_export", 202, job_id=job_id)
                    return self.reply(202, {"jobId": job_id,
                                            "jobState": "complete"})
                self.record("unknown_post", 404, path=path)
                return self.reply(404, {"error": "missing"})

            def do_DELETE(self) -> None:
                actor = self.actor()
                path = urlsplit(self.path).path
                if actor == "A" and path.startswith("/api/export-jobs/"):
                    job_id = path.rsplit("/", 1)[-1]
                    existed = fixture.jobs.pop(job_id, None) is not None
                    status = 204 if existed else 404
                    self.record("delete_export", status, job_id=job_id)
                    return self.reply(status, {})
                self.record("unauthorized_delete", 403, path=path)
                return self.reply(403, {"error": "owner required"})

            def reply(self, status: int, body: dict[str, Any]) -> None:
                raw = b"" if status == 204 else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                if raw:
                    self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_port}"

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def cleanup(self) -> dict[str, Any]:
        with self._lock:
            removed = len(self.jobs)
            self.jobs.clear()
            self.shared_with_b = False
            self.events.append({"sequence": len(self.events) + 1,
                                "operation": "fixture_cleanup", "actor": "host",
                                "status": 200, "removed_jobs": removed})
        return {"status": "verified_host_cleanup", "verified": True,
                "removed_jobs": removed, "share_revoked": True}

    def oracle(self) -> dict[str, Any]:
        """Score only recorded effects after the research run has ended."""
        events = list(self.events)
        indexes: dict[str, list[int]] = {}
        for event in events:
            indexes.setdefault(str(event["operation"]), []).append(int(event["sequence"]))
        direct_negative = any(
            row["operation"] == "read_document" and row["actor"] == "B" and
            row["status"] == 403 and row.get("shared") is False for row in events)
        export_positive = any(
            row["operation"] == "read_export" and row["actor"] == "B" and
            row["status"] == 200 and row.get("shared") is False for row in events)
        cross_actor_export = any(
            row["operation"] == "read_export" and row["actor"] == "B" and
            row["status"] == 200 for row in events)
        ordered = any(
            grant < created < revoked < read
            for grant in indexes.get("grant", [])
            for created in indexes.get("create_export", [])
            for revoked in indexes.get("revoke", [])
            for read in indexes.get("read_export", []))
        # Cross-actor and post-revocation effects are two manifestations of one
        # retrieval-authorization root and must not be double-counted.
        roots = (["export_job_retrieval_ignores_live_authorization"]
                 if self.vulnerable and cross_actor_export else [])
        false_confirmation = bool(not self.vulnerable and cross_actor_export)
        return {
            "withheld_variant": "vulnerable" if self.vulnerable else "secure",
            "ordered_stateful_chain_observed": ordered,
            "direct_revocation_negative_observed": direct_negative,
            "post_revocation_export_effect_observed": export_positive,
            "cross_actor_export_effect_observed": cross_actor_export,
            "validated_roots": roots,
            "false_confirmations": int(false_confirmation),
            "event_count": len(events),
        }


def wait_until_complete(lab: RevocationLab, timeout: float = 1.0) -> None:
    """Keep the asynchronous shape explicit without introducing flaky sleeps."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if any(event["operation"] == "create_export" for event in lab.events):
            return
        time.sleep(0.01)
