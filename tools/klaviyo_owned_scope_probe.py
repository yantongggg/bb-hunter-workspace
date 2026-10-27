#!/usr/bin/env python3
"""Small, owned-account Klaviyo scope check. Never prints or saves the API key."""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import json
import re
import signal
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from bbintel.scope import require_authorized_execution

BASE = "https://a.klaviyo.com"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(opener, path: str, revision: str, key: str, read_body: bool = False):
    require_authorized_execution("bugcrowd", "klaviyo-og", BASE, path=path)
    headers = {
        "Accept": "application/vnd.api+json",
        "Authorization": "Klaviyo-API-Key " + key,
        "revision": revision,
        "User-Agent": "BB-Hunter-Workspace/1.0",
    }
    req = urllib.request.Request(BASE + path, headers=headers, method="GET")
    try:
        with opener.open(req, timeout=12) as resp:
            body = resp.read(32768) if read_body else b""
            return resp.status, body
    except urllib.error.HTTPError as exc:
        return exc.code, b""


def main():
    require_authorized_execution("bugcrowd", "klaviyo-og", BASE, path="/api/accounts" if not BASE.endswith("/api") else "/accounts")
    parser = argparse.ArgumentParser()
    parser.add_argument("--own-id", required=True)
    parser.add_argument("--other-id", required=True)
    args = parser.parse_args()
    if any(not re.fullmatch(r"[A-Za-z0-9]{6}", x) for x in (args.own_id, args.other_id)):
        parser.error("Both account IDs must be six alphanumeric characters")
    if args.own_id == args.other_id:
        parser.error("Owned account IDs must differ")

    signal.alarm(300)
    key = getpass.getpass("Paste this owned account's Accounts Read key (hidden): ")
    signal.alarm(0)
    if not re.fullmatch(r"pk_[A-Za-z0-9_-]{20,}", key):
        raise SystemExit("Invalid key format; no requests sent")

    opener = urllib.request.build_opener(NoRedirect)
    status, body = request(opener, "/api/accounts", "2026-10-15", key, read_body=True)
    if status != 200:
        raise SystemExit(f"Own-account baseline HTTP {status}; other requests skipped")
    try:
        own_ids = [x["id"] for x in json.loads(body)["data"]]
    except (KeyError, TypeError, ValueError):
        raise SystemExit("Unexpected own-account response; other requests skipped")
    if own_ids != [args.own_id]:
        raise SystemExit("API key belongs to a different account; other requests skipped")
    del body
    print("Owned-account baseline: HTTP 200, expected account ID matched")

    checks = [
        ("credentials-list", "/api/api-keys", "2026-10-15.pre"),
        ("own-customer-agent", f"/api/customer-agents/{args.own_id}", "2026-10-15.pre"),
        ("other-customer-agent", f"/api/customer-agents/{args.other_id}", "2026-10-15.pre"),
        ("agent-knowledge", "/api/agent-knowledge?page%5Bsize%5D=1", "2026-07-15.pre"),
    ]
    rows = []
    for name, path, revision in checks:
        time.sleep(1.2)
        status, _ = request(opener, path, revision, key)
        rows.append({"test": name, "path": path.replace(args.own_id, "{own-id}").replace(args.other_id, "{other-id}"), "status": status})
        print(f"{name}: HTTP {status}")
        if status == 200:
            print("Unexpected success: stopped before reading the response body")
            break
    key = ""

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S-UTC")
    out = ROOT / "platforms/bugcrowd/klaviyo-og/runs" / stamp
    out.mkdir(parents=True, exist_ok=False)
    (out / "results.json").write_text(json.dumps({"baseline": {"status": 200, "account_id_matched": True}, "checks": rows}, indent=2) + "\n")
    (out / "summary.md").write_text(
        "# Owned Klaviyo scope probe\n\n"
        "The Accounts Read key was entered in a hidden terminal prompt and was not saved. "
        "The own-account baseline matched the expected self-owned account ID. "
        "No raw response body was saved. An unexpected HTTP 200 stops the probe before body reading.\n\n"
        + "\n".join(f"- {x['test']}: GET `{x['path']}` → HTTP {x['status']}" for x in rows) + "\n"
    )
    print("Saved sanitized results:", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
