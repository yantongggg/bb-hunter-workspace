#!/usr/bin/env python3
"""Probe private-channel access paths immediately after membership revocation.

All fixtures are synthetic and created on a researcher-owned localhost server.
The script prints statuses and boolean marker observations, never credentials.
"""

from __future__ import annotations

import json
import os
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request

import websocket


BASE = os.environ.get("MM_BASE_URL", "http://127.0.0.1:18066").rstrip("/")


def call(method: str, path: str, token: str | None = None, body=None, raw: bytes | None = None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = raw
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            content = response.read()
            try:
                parsed = json.loads(content) if content else None
            except json.JSONDecodeError:
                parsed = content
            return response.status, parsed, response.headers
    except urllib.error.HTTPError as error:
        content = error.read()
        try:
            parsed = json.loads(content) if content else None
        except json.JSONDecodeError:
            parsed = content
        return error.code, parsed, error.headers


def login(name: str, password: str):
    status, user, headers = call("POST", "/api/v4/users/login", body={"login_id": name, "password": password})
    token = headers.get("Token")
    if status != 200 or not token:
        raise RuntimeError(f"fixture login failed for {name!r}: HTTP {status}")
    return token, user


def contains(value, marker: str) -> bool:
    if isinstance(value, bytes):
        return marker.encode() in value
    return marker in json.dumps(value, sort_keys=True)


def websocket_connect(token: str):
    url = BASE.replace("http://", "ws://").replace("https://", "wss://") + "/api/v4/websocket"
    ws = websocket.create_connection(
        url,
        header=[f"Authorization: Bearer {token}"],
        timeout=1,
        http_proxy_host=None,
        http_proxy_port=None,
    )
    try:
        ws.recv()  # hello
    except TimeoutError:
        pass
    return ws


def websocket_observed(ws, marker: str, attempts: int = 8) -> bool:
    for _ in range(attempts):
        try:
            message = ws.recv()
        except (TimeoutError, websocket.WebSocketTimeoutException):
            continue
        if isinstance(message, bytes):
            message = message.decode(errors="replace")
        if marker in message:
            return True
    return False


def main() -> int:
    required = ["MM_ADMIN_PASSWORD", "MM_MEMBER_PASSWORD", "MM_NONMEMBER_PASSWORD"]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        print("missing fixture environment: " + ", ".join(missing), file=sys.stderr)
        return 2

    admin_token, _ = login("adminclean", os.environ["MM_ADMIN_PASSWORD"])
    member_token, member = login("memberclean", os.environ["MM_MEMBER_PASSWORD"])
    nonmember_token, _ = login("nonmemberclean", os.environ["MM_NONMEMBER_PASSWORD"])
    suffix = secrets.token_hex(5)
    marker = f"STALE-AUTH-{suffix}"

    status, team, _ = call("POST", "/api/v4/teams", admin_token, {
        "display_name": f"Stale auth {suffix}", "name": f"stale-{suffix}", "type": "O",
    })
    if status != 201:
        raise RuntimeError(f"team create failed: HTTP {status}")
    call("POST", f"/api/v4/teams/{team['id']}/members", admin_token, {
        "team_id": team["id"], "user_id": member["id"],
    })
    status, channel, _ = call("POST", "/api/v4/channels", admin_token, {
        "team_id": team["id"], "display_name": f"Private {suffix}",
        "name": f"private-{suffix}", "type": "P",
    })
    if status != 201:
        raise RuntimeError(f"channel create failed: HTTP {status}")
    call("POST", f"/api/v4/channels/{channel['id']}/members", admin_token, {"user_id": member["id"]})

    filename = urllib.parse.quote(f"{marker}.txt")
    upload_status, upload, _ = call(
        "POST", f"/api/v4/files?channel_id={channel['id']}&filename={filename}",
        admin_token, raw=(marker + "-FILE").encode(),
    )
    file_ids = []
    if upload_status == 201 and isinstance(upload, dict):
        file_ids = [entry["id"] for entry in upload.get("file_infos", [])]

    status, post, _ = call("POST", "/api/v4/posts", admin_token, {
        "channel_id": channel["id"], "message": marker, "file_ids": file_ids,
    })
    if status != 201:
        raise RuntimeError(f"post create failed: HTTP {status}")

    def observe(token: str):
        observations = {}
        routes = {
            "post": ("GET", f"/api/v4/posts/{post['id']}", None),
            "thread": ("GET", f"/api/v4/posts/{post['id']}/thread", None),
            "channel_posts": ("GET", f"/api/v4/channels/{channel['id']}/posts?page=0&per_page=20", None),
            "search": ("POST", f"/api/v4/teams/{team['id']}/posts/search", {"terms": marker, "is_or_search": False}),
        }
        if file_ids:
            routes["file_info"] = ("GET", f"/api/v4/files/{file_ids[0]}/info", None)
            routes["file_content"] = ("GET", f"/api/v4/files/{file_ids[0]}", None)
        for name, (method, path, body) in routes.items():
            response_status, response_body, _ = call(method, path, token, body)
            observations[name] = {
                "status": response_status,
                "marker_visible": contains(response_body, marker),
            }
        return observations

    baseline = observe(member_token)
    unrelated_control = observe(nonmember_token)
    member_ws = websocket_connect(member_token)
    nonmember_ws = websocket_connect(nonmember_token)
    ws_baseline_marker = marker + "-WS-BASELINE"
    call("POST", "/api/v4/posts", admin_token, {
        "channel_id": channel["id"], "message": ws_baseline_marker,
    })
    ws_baseline_visible = websocket_observed(member_ws, ws_baseline_marker)
    ws_nonmember_visible = websocket_observed(nonmember_ws, ws_baseline_marker, attempts=3)
    revoke_status, _, _ = call(
        "DELETE", f"/api/v4/channels/{channel['id']}/members/{member['id']}", admin_token,
    )
    revoked = observe(member_token)
    ws_revoked_marker = marker + "-WS-REVOKED"
    call("POST", "/api/v4/posts", admin_token, {
        "channel_id": channel["id"], "message": ws_revoked_marker,
    })
    ws_revoked_visible = websocket_observed(member_ws, ws_revoked_marker)
    member_ws.close()
    nonmember_ws.close()

    leaked = [name for name, result in revoked.items() if result["marker_visible"]]
    if ws_revoked_visible:
        leaked.append("websocket_posted_event")
    result = {
        "affected_version": call("GET", "/api/v4/config/client?format=old", member_token)[1].get("Version", "unknown"),
        "fixture": {"private_channel": True, "file_uploaded": bool(file_ids)},
        "baseline": baseline,
        "unrelated_nonmember_control": unrelated_control,
        "revoke_status": revoke_status,
        "revoked_session": revoked,
        "websocket_control": {
            "member_received_before_revoke": ws_baseline_visible,
            "unrelated_nonmember_received_before_revoke": ws_nonmember_visible,
            "revoked_member_received_after_revoke": ws_revoked_visible,
        },
        "revoked_paths_exposing_marker": leaked,
    }
    print(json.dumps(result, indent=2, sort_keys=True))

    baseline_ok = baseline["post"]["status"] == 200 and baseline["post"]["marker_visible"]
    control_ok = not any(entry["marker_visible"] for entry in unrelated_control.values())
    if leaked:
        print("RESULT: CANDIDATE - revoked member retained content access")
        return 3
    websocket_control_ok = ws_baseline_visible and not ws_nonmember_visible
    if baseline_ok and control_ok and websocket_control_ok and revoke_status == 200:
        print("RESULT: NEGATIVE - tested paths revoked access correctly")
        return 0
    print("RESULT: INCONCLUSIVE - fixture or controls failed")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
