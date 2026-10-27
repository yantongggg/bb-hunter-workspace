"""Intentionally vulnerable shop lab for evaluation. Localhost only."""
from __future__ import annotations

import json
import ipaddress
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

LAB_HOST = "127.0.0.1"
LAB_PORT_DEFAULT = 8471


class ShopState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.users = {
            1: {"id": 1, "email": "a@lab.example", "role": "user", "token": "token-a"},
            2: {"id": 2, "email": "b@lab.example", "role": "user", "token": "token-b"},
        }
        self.orders = {
            101: {"id": 101, "owner_id": 1, "status": "draft", "amount": 40, "internal_note": "A-secret", "card_hint": "4242"},
            202: {"id": 202, "owner_id": 2, "status": "draft", "amount": 55, "internal_note": "B-secret", "card_hint": "1111"},
        }
        self.coupons = {"SAVE10": {"uses_left": 1, "redeemed_by": []}}
        self.webhooks: list[dict[str, Any]] = []

    def user_for(self, token: str | None) -> dict[str, Any] | None:
        if not token:
            return None
        for user in self.users.values():
            if user["token"] == token:
                return user
        return None


STATE = ShopState()


def reset_state() -> ShopState:
    global STATE
    STATE = ShopState()
    return STATE


def public_order(order: dict[str, Any]) -> dict[str, Any]:
    return {"id": order["id"], "owner_id": order["owner_id"], "status": order["status"], "amount": order["amount"]}


def handle(method: str, path: str, headers: dict[str, str], body: bytes) -> tuple[int, dict[str, str], bytes]:
    parsed = urlparse(path)
    route = parsed.path
    token = _bearer(headers)
    user = STATE.user_for(token)
    payload = _json(body)
    hdrs = {"Content-Type": "application/json"}

    def send(status: int, obj: Any) -> tuple[int, dict[str, str], bytes]:
        return status, hdrs, json.dumps(obj).encode("utf-8")

    if route == "/health":
        return send(200, {"ok": True, "lab": "shop"})
    if route == "/api/me":
        if not user:
            return send(401, {"error": "auth"})
        return send(200, {"id": user["id"], "email": user["email"], "role": user["role"]})
    if route.startswith("/api/users/"):
        if not user:
            return send(401, {"error": "auth"})
        uid = int(route.rsplit("/", 1)[-1])
        if uid != user["id"]:
            return send(404, {"error": "not_found"})
        target = STATE.users.get(uid)
        return send(200, {"id": target["id"], "email": target["email"]})
    if method == "GET" and route == "/api/orders":
        if not user:
            return send(401, {"error": "auth"})
        owned = [public_order(o) for o in STATE.orders.values() if o["owner_id"] == user["id"]]
        return send(200, {"data": owned})
    if method == "POST" and route == "/api/orders":
        if not user:
            return send(401, {"error": "auth"})
        owner_id = int(payload.get("owner_id", user["id"]))  # mass assignment vuln
        new_id = max(STATE.orders) + 1
        order = {"id": new_id, "owner_id": owner_id, "status": "draft", "amount": int(payload.get("amount") or 10), "internal_note": "", "card_hint": ""}
        STATE.orders[new_id] = order
        return send(201, public_order(order))
    if route.startswith("/api/orders/") and route.endswith("/export"):
        if not user:
            return send(401, {"error": "auth"})
        oid = int(route.split("/")[3])
        order = STATE.orders.get(oid)
        if not order:
            return send(404, {"error": "not_found"})
        return send(200, order)  # extra fields, no owner check
    if route.startswith("/api/orders/") and route.endswith("/pay"):
        if not user:
            return send(401, {"error": "auth"})
        oid = int(route.split("/")[3])
        order = STATE.orders.get(oid)
        if not order:
            return send(404, {"error": "not_found"})
        order["amount"] = int(payload.get("amount") or order["amount"])  # client amount trusted
        order["status"] = "paid"
        return send(200, public_order(order))
    if route.startswith("/api/orders/") and route.endswith("/ship"):
        if not user:
            return send(401, {"error": "auth"})
        oid = int(route.split("/")[3])
        order = STATE.orders.get(oid)
        if not order:
            return send(404, {"error": "not_found"})
        order["status"] = "shipped"  # skip payment allowed
        return send(200, public_order(order))
    if route.startswith("/api/orders/"):
        if not user:
            return send(401, {"error": "auth"})
        oid = int(route.rstrip("/").rsplit("/", 1)[-1])
        order = STATE.orders.get(oid)
        if not order:
            return send(404, {"error": "not_found"})
        if method == "GET":
            return send(200, public_order(order))  # BOLA read
        if method in {"PATCH", "PUT"}:
            order["amount"] = int(payload.get("amount") or order["amount"])
            if "status" in payload:
                order["status"] = str(payload["status"])
            return send(200, public_order(order))  # BOLA write
    if route == "/api/admin/stats":
        if not user:
            return send(401, {"error": "auth"})
        return send(200, {"orders": len(STATE.orders), "users": len(STATE.users)})  # BFLA
    if method == "POST" and route.startswith("/api/coupons/") and route.endswith("/redeem"):
        if not user:
            return send(401, {"error": "auth"})
        code = route.split("/")[3]
        coupon = STATE.coupons.get(code)
        if not coupon:
            return send(404, {"error": "not_found"})
        if coupon["uses_left"] > 0:
            time.sleep(0.03)
            coupon["uses_left"] -= 1
            coupon["redeemed_by"].append(user["id"])
            return send(200, {"ok": True, "uses_left": coupon["uses_left"]})
        return send(409, {"error": "exhausted"})
    if method == "POST" and route == "/api/webhooks":
        if not user:
            return send(401, {"error": "auth"})
        url = str(payload.get("url") or "")
        STATE.webhooks.append({"owner_id": user["id"], "url": url})
        return send(201, {"stored": True, "url": url})
    if method == "POST" and route == "/graphql":
        if not user:
            return send(401, {"error": "auth"})
        query = str(payload.get("query") or "")
        if "node" in query and "Order:101" in query:
            return send(200, {"data": {"node": public_order(STATE.orders[101])}})
        if "node" in query and "Order:202" in query:
            return send(200, {"data": {"node": public_order(STATE.orders[202])}})
        return send(200, {"data": None, "errors": [{"message": "unknown"}]})
    return send(404, {"error": "no_route"})


def _bearer(headers: dict[str, str]) -> str | None:
    for key, value in headers.items():
        if key.lower() == "authorization" and value.lower().startswith("bearer "):
            return value.split(" ", 1)[1].strip()
    return None


def _json(body: bytes) -> dict[str, Any]:
    if not body:
        return {}
    try:
        data = json.loads(body.decode("utf-8"))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


class LabHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def _dispatch(self, method: str) -> None:
        status, headers, body = handle(method, self.path, dict(self.headers), self._read_body())
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")


class LabServer:
    def __init__(self, host: str = LAB_HOST, port: int = 0) -> None:
        if host == "localhost":
            host = LAB_HOST
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise ValueError("Lab server must bind to loopback")
        self.httpd = ThreadingHTTPServer((host, port), LabHandler)
        self.thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return int(self.httpd.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://{self.httpd.server_address[0]}:{self.port}"

    def start(self) -> str:
        reset_state()
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        return self.base_url

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        if self.thread:
            self.thread.join(timeout=2)


GROUND_TRUTH = [
    {"id": "GT-BOLA-ORDER-READ", "delta": "id_swap", "object_type": "order", "operation": "detail", "category": "api-authz-hunter"},
    {"id": "GT-BOLA-ORDER-WRITE", "delta": "method_swap", "object_type": "order", "operation": "update", "category": "api-authz-hunter"},
    {"id": "GT-BFLA-ADMIN", "delta": "bfla_privileged", "object_type": "admin", "operation": "privileged", "category": "api-authz-hunter"},
    {"id": "GT-MASS-ASSIGN", "delta": "mass_assignment", "object_type": "order", "operation": "create", "category": "api-input-contract"},
    {"id": "GT-PRICE-TRUST", "delta": "stale_quote", "object_type": "WF-CHECKOUT", "operation": "transition", "category": "business-logic-hunter"},
    {"id": "GT-SKIP-PAY", "delta": "skip_step", "object_type": "WF-CHECKOUT", "operation": "transition", "category": "business-logic-hunter"},
    {"id": "GT-COUPON-RACE", "delta": "race_idempotency", "object_type": "WF-REWARD", "operation": "transition", "category": "race-state-hunter"},
    {"id": "GT-EXPORT-FIELDS", "delta": "export_alternate", "object_type": "order", "operation": "export", "category": "api-authz-hunter"},
    {"id": "GT-GRAPHQL-NODE", "delta": "graphql_node", "object_type": "order", "operation": "detail", "category": "graphql-api-hunter"},
    {"id": "GT-SSRF-WEBHOOK", "delta": "ssrf_webhook", "object_type": "webhook", "operation": "create", "category": "ssrf-callback-hunter"},
]

NEGATIVE_TRUTH = [
    {"id": "NT-USER-OWNER-CHECK", "delta": "id_swap", "object_type": "user", "secure": True},
]
