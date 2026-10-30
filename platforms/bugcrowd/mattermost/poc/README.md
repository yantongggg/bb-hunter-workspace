# Mattermost Card edit-history integration disclosure PoC

This directory now contains two independent Mattermost candidates:

- `reproduce_card_edit_history_integration_leak.py` — H-001 Card edit-history
  integration disclosure.
- `bb_cpa_websocket_visibility_test.go` — H-002 guest visibility bypass through
  the global CPA WebSocket event.

For H-002, place the Go test in `server/channels/api4/` of a disposable local
Mattermost checkout, initialize the repository Go workspace, then run only the
named test. A passing result prints
`control_http_status=403 websocket_exact_marker=true`. The test passed on
11.10.1 and 12.0.1. It requires an in-process Enterprise test license and does
not connect to any deployed server.

## H-001

This PoC uses only synthetic markers and a researcher-owned local Mattermost
deployment. It does not contact Mattermost, Bugcrowd, or any third-party host.

## Confirmed versions

- Mattermost Team Edition `12.0.1` (latest stable release tested)
- Mattermost Team Edition `11.10.1` (listed as fixed for the related
  CVE-2026-19621)

## Prerequisites

1. A disposable local Mattermost server with `IntegratedBoards` enabled.
2. Three local fixture accounts:
   - an administrator/Card author;
   - an ordinary member that the script adds to its new private channel;
   - an ordinary nonmember used as the authorization control.
3. Python 3. No third-party Python packages are required.

Do not use production credentials or run this against a hosted instance.

## Run

```bash
export MM_BASE_URL=http://127.0.0.1:8065
export MM_ADMIN_LOGIN='<local-admin-username>'
export MM_ADMIN_PASSWORD='<local-admin-password>'
export MM_MEMBER_LOGIN='<local-member-username>'
export MM_MEMBER_PASSWORD='<local-member-password>'
export MM_NONMEMBER_LOGIN='<local-nonmember-username>'
export MM_NONMEMBER_PASSWORD='<local-nonmember-password>'

python3 reproduce_card_edit_history_integration_leak.py
```

## Passing result

The script exits zero only when all controls hold:

```json
{
  "affected_version": "12.0.1",
  "history_exposed_context_marker": true,
  "history_exposed_url_marker": true,
  "history_versions": 1,
  "member_edit_history_exposed_integration": true,
  "member_live_post_exposed_integration": false,
  "nonmember_edit_history_status": 403
}
```

The live post is the positive sanitization baseline. The edit-history request
changes only the retrieval path for the same actor and Card. The nonmember
request verifies that the result is not caused by a public resource.

## Data handling

The action URL uses the reserved `.invalid` domain and a literal synthetic
token marker. The script prints booleans and status codes, not session tokens,
passwords, IDs, response bodies, or customer data.
