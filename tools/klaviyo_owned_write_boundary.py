#!/usr/bin/env python3
"""One self-owned list write boundary check with an Accounts Read key."""
from __future__ import annotations

import getpass
import json
import re
import urllib.error
import urllib.request

BASE = "https://a.klaviyo.com/api"
REVISION = "2026-07-15"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def request(path: str, method: str, key: str, body: bytes | None = None):
    req = urllib.request.Request(
        BASE + path,
        data=body,
        headers={
            "Authorization": "Klaviyo-API-Key " + key,
            "Accept": "application/vnd.api+json",
            "Content-Type": "application/vnd.api+json",
            "revision": REVISION,
            "User-Agent": "BB-Hunter-Workspace/1.0",
        },
        method=method,
    )
    try:
        with OPENER.open(req, timeout=12) as response:
            return response.status, response.read(32768)
    except urllib.error.HTTPError as error:
        return error.code, b""


def main():
    key = getpass.getpass("Accounts Read key (hidden): ")
    if not re.fullmatch(r"pk_[A-Za-z0-9_-]{20,}", key):
        raise SystemExit("Invalid key format; no requests sent")
    status, body = request("/accounts", "GET", key)
    if status != 200:
        raise SystemExit(f"Baseline HTTP {status}; stopped")
    try:
        own_ids = [item["id"] for item in json.loads(body)["data"]]
    except (ValueError, KeyError, TypeError):
        raise SystemExit("Unexpected baseline response; stopped")
    if own_ids != ["SA2nwi"]:
        raise SystemExit("Key is not from B account; stopped")
    print("B baseline: HTTP 200, expected own account")
    status, _ = request("/lists?page%5Bsize%5D=1", "GET", key)
    print(f"Lists read without scope: HTTP {status}")
    if status != 403:
        raise SystemExit("Unexpected list read status; stopped before write")
    payload = json.dumps({"data": {"type": "list", "attributes": {"name": "BB Hunter Scope Boundary Owned Fixture 20261023"}}}).encode()
    status, body = request("/lists", "POST", key, payload)
    print(f"Lists write without scope: HTTP {status}")
    if status == 201:
        try:
            data = json.loads(body)["data"]
            print("Unexpected list creation; own list ID:", data["id"])
        except (ValueError, KeyError, TypeError):
            print("Unexpected list creation; response shape could not be validated")


if __name__ == "__main__":
    main()
