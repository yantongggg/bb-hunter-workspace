#!/usr/bin/env python3
"""Check B's application listing and, with a known API ID, A's draft app."""
from __future__ import annotations

import argparse
import getpass
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from bbintel.scope import require_authorized_execution

BASE = "https://a.klaviyo.com/api"
REVISION = "2026-10-15.pre"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(opener, path: str, key: str, revision: str):
    require_authorized_execution("bugcrowd", "klaviyo-og", BASE, path=path)
    req = urllib.request.Request(
        BASE + path,
        method="GET",
        headers={
            "Authorization": "Klaviyo-API-Key " + key,
            "Accept": "application/vnd.api+json",
            "revision": revision,
            "User-Agent": "BB-Hunter-Workspace/1.0",
        },
    )
    try:
        with opener.open(req, timeout=12) as response:
            return response.status, response.read(65536)
    except urllib.error.HTTPError as error:
        return error.code, b""


def main():
    require_authorized_execution("bugcrowd", "klaviyo-og", BASE, path="/api/accounts" if not BASE.endswith("/api") else "/accounts")
    parser = argparse.ArgumentParser()
    parser.add_argument("--application-id", required=True, help="API application resource ID, not the UI OAuth client ID")
    parser.add_argument("--own-account-id", required=True)
    parser.add_argument("--expected-name", required=True)
    args = parser.parse_args()
    if args.application_id and (args.application_id.startswith("OAUTH:") or not re.fullmatch(r"[A-Za-z0-9_-]{6,80}", args.application_id)):
        parser.error("Use the API application resource ID, not the UI OAuth client ID")
    if not re.fullmatch(r"[A-Za-z0-9]{6}", args.own_account_id):
        parser.error("Owned account ID must be six alphanumeric characters")
    print("Klaviyo boundary helper is running. No key has been requested yet.")
    if input("Type READY and press Enter to enable hidden key input: ").strip() != "READY":
        raise SystemExit("Cancelled; no requests sent")
    key = getpass.getpass("B Accounts+Applications Read key (hidden): ")
    if not re.fullmatch(r"pk_[A-Za-z0-9_-]{20,}", key):
        raise SystemExit("Invalid key format; no requests sent")
    opener = urllib.request.build_opener(NoRedirect)
    status, body = request(opener, "/accounts", key, "2026-10-15")
    if status != 200:
        raise SystemExit(f"B baseline HTTP {status}; stopped")
    try:
        ids = [item["id"] for item in json.loads(body)["data"]]
    except (ValueError, KeyError, TypeError):
        raise SystemExit("Unexpected baseline shape; stopped")
    if ids != [args.own_account_id]:
        raise SystemExit("Key is not from B account; stopped")
    print("B baseline: HTTP 200, expected own account")
    name = args.expected_name
    query = urllib.parse.urlencode({"filter": f"contains(name,'{name}')", "page[size]": "1"})
    status, body = request(opener, "/applications?" + query, key, REVISION)
    print("B list filtered for A draft: HTTP", status)
    if status == 200:
        try:
            items = json.loads(body)["data"]
            print("A draft appears in B list:", any(item["attributes"]["name"] == name for item in items))
        except (ValueError, KeyError, TypeError):
            print("Unexpected list response shape")
    if not args.application_id:
        print("B detail for A draft: SKIPPED (API resource ID unavailable)")
        return
    status, body = request(opener, "/applications/" + args.application_id, key, REVISION)
    print("B detail for A draft: HTTP", status)
    if status == 200:
        try:
            attrs = json.loads(body)["data"]["attributes"]
            print("Attribute names:", ", ".join(sorted(attrs)))
            print("Owner-only OAuth callback URLs exposed:", attrs.get("oauth_callback_urls") is not None)
            sensitive_names = [name for name in attrs if any(part in name.lower() for part in ("secret", "token", "credential", "password"))]
            print("Credential-like attribute names:", ", ".join(sorted(sensitive_names)) or "none")
        except (ValueError, KeyError, TypeError):
            print("Unexpected detail response shape")


if __name__ == "__main__":
    main()
