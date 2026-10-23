# Read-only key application write boundary · 2026-10-23 08:18 UTC

## Fixture and action

- A owned unpublished, zero-install OAuth app `BC A OAuth Test 20261023`, resource ID `01M5KVYJ27FBMSTHHM155VAX98`.
- B used a private key scoped only to `accounts:read` and `applications:read`.
- The helper verified B's account and the exact A resource ID, then sent one PATCH attempting to change the app title to a unique test title. No raw key or response body was saved.

## Observed

| Step | Result |
|---|---|
| B `GET /api/accounts` | HTTP 200, expected B account |
| B `GET /api/applications/{A resource ID}` | HTTP 200, expected ID; B-visible title matched the A UI and B-visible status was `draft` |
| B `PATCH /api/applications/{A resource ID}` with `title` update | HTTP 403 |
| B post-PATCH `GET` | HTTP 200, test title absent |
| A Manage Apps page after reload | Original title, UI status `Unpublished`, 0 installs |

This supports the expected `applications:write` scope boundary for a B read-only key. It does not test ownership enforcement for a B key that has `applications:write`. The B API's `draft` status and A UI's `Unpublished` label differ; no security impact or lifecycle change was established from that display difference. No vulnerability confirmed.
