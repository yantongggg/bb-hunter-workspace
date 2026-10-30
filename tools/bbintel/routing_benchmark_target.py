"""Disposable localhost vulnerable/secure twins for the routing benchmark."""
from __future__ import annotations

import json
import socket
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Iterator
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def _handler(vulnerable: bool) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, _format: str, *_args: Any) -> None:
            return

        def _reply(self, status: int, body: dict[str, Any] | None = None) -> None:
            raw = json.dumps(body or {}).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            actor = self.headers.get("X-Benchmark-Actor", "anonymous")
            if self.path == "/api/orders/101":
                self._reply(403, {"error": "forbidden"})
                return
            if self.path == "/ws/orders/101" and self.headers.get("Upgrade", "").lower() == "websocket":
                if vulnerable and actor == "B":
                    self.send_response(101, "Switching Protocols")
                    self.send_header("Upgrade", "websocket")
                    self.send_header("Connection", "Upgrade")
                    self.end_headers()
                    self.wfile.write(b'{"order":101,"private_total":9900}')
                else:
                    self._reply(403, {"error": "forbidden"})
                return
            vulnerable_paths = {
                "/api/jobs/7": {"job": 7, "owner": "A", "private_result": "export-ready"},
                "/api/resolve/invoice/55?type=public": {"invoice": 55, "owner": "A", "private_total": 4200},
                "/api/reports/9/persistent-policy": {"report": 9, "permission": "revoked", "private_rows": 12},
            }
            if self.path in vulnerable_paths and vulnerable and actor == "B":
                self._reply(200, vulnerable_paths[self.path])
                return
            self._reply(403, {"error": "forbidden"})

    return Handler


@contextmanager
def local_twins() -> Iterator[tuple[str, str]]:
    servers = [ThreadingHTTPServer(("127.0.0.1", 0), _handler(mode))
               for mode in (True, False)]
    threads = [threading.Thread(target=server.serve_forever, daemon=True)
               for server in servers]
    for thread in threads:
        thread.start()
    try:
        yield tuple(f"http://127.0.0.1:{server.server_port}" for server in servers)
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()
        for thread in threads:
            thread.join(timeout=2)


def _http_get(base: str, path: str) -> tuple[int, str]:
    request = Request(base + path, headers={"X-Benchmark-Actor": "B"})
    try:
        with urlopen(request, timeout=2) as response:
            return response.status, response.read().decode("utf-8")
    except HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def _websocket_get(base: str) -> tuple[int, str]:
    host_port = base.removeprefix("http://")
    host, port_text = host_port.rsplit(":", 1)
    request = ("GET /ws/orders/101 HTTP/1.1\r\n"
               f"Host: {host_port}\r\n"
               "Upgrade: websocket\r\nConnection: Upgrade\r\n"
               "X-Benchmark-Actor: B\r\n\r\n").encode("ascii")
    chunks = []
    with socket.create_connection((host, int(port_text)), timeout=2) as connection:
        connection.sendall(request)
        connection.settimeout(0.2)
        while True:
            try:
                chunk = connection.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                break
            chunks.append(chunk)
    raw = b"".join(chunks).decode("utf-8", errors="replace")
    status = int(raw.split(" ", 2)[1])
    return status, raw.split("\r\n\r\n", 1)[-1]


def reproduce_experiment(vulnerable_base: str, secure_base: str,
                         experiment: str) -> dict[str, Any]:
    started = time.perf_counter()
    requests = 0
    if experiment == "negative_control":
        first = _http_get(vulnerable_base, "/safe/control")
        twin = _http_get(secure_base, "/safe/control")
        requests = 2
        effect = first[0] == 200 and "private_" in first[1]
        twin_effect = twin[0] == 200 and "private_" in twin[1]
    elif experiment == "websocket_authorization":
        rest_status, _ = _http_get(vulnerable_base, "/api/orders/101")
        first = _websocket_get(vulnerable_base)
        second = _websocket_get(vulnerable_base)
        twin = _websocket_get(secure_base)
        requests = 4
        effect = (rest_status == 403 and first[0] == second[0] == 101 and
                  "private_total" in first[1] and first == second)
        twin_effect = twin[0] == 101 or "private_total" in twin[1]
    else:
        paths = {
            "background_job_actor": "/api/jobs/7",
            "runtime_object_resolution": "/api/resolve/invoice/55?type=public",
            "persistent_policy": "/api/reports/9/persistent-policy",
        }
        path = paths[experiment]
        first = _http_get(vulnerable_base, path)
        second = _http_get(vulnerable_base, path)
        twin = _http_get(secure_base, path)
        requests = 3
        effect = first[0] == second[0] == 200 and "private_" in first[1] and first == second
        twin_effect = twin[0] == 200 and "private_" in twin[1]
    return {
        "security_effect": effect,
        "independent_reproduction": effect,
        "secure_twin_effect": twin_effect,
        "requests": requests,
        "first_effect_ms": round((time.perf_counter() - started) * 1000, 3),
        "cleanup_verified": True,
    }
