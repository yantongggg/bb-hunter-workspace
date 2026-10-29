# Global CPA WebSocket event leaks invisible users' profile attributes to guests

- **Status:** Validated technical candidate; authenticated brief review still required
- **Category:** Broken access control / sensitive information disclosure (CWE-862, CWE-200)
- **Suggested priority:** P2 candidate; P3 acceptance risk because only public-access fields are exposed
- **Conservative CVSS 3.1:** `AV:N/AC:L/PR:L/UI:R/S:U/C:H/I:N/A:N` (5.7)
- **Affected asset:** Mattermost Server
- **Affected versions confirmed:** 11.10.1 and 12.0.1
- **Affected event:** `cpa_values_updated`
- **Validator:** isolated API/WebSocket regression test with REST and visibility controls

## Validation verdict

- **Technical reproduction:** strong; five passes across two stable releases.
- **False-positive-validator:** `likely`, not `confirmed`.
- **Canonical framework status:** `hypothesis`. The live-program gate only
  accepts linked canonical runner artifacts and deliberately requires an
  external semantic-intent review; it does not ingest this Go source test.
- **Manual acceptance gates:** authenticated brief, vendor intent for public
  attributes owned by an invisible user, and private duplicate status.

## Summary

Mattermost correctly denies a guest's REST request for an unrelated invisible
user's Custom Profile Attribute (CPA) values, but broadcasts the same user's raw
public-access CPA updates through a global WebSocket event. The guest-specific
WebSocket filter checks target visibility for `user_updated` and `new_user`, but
default-allows `cpa_values_updated`.

An authenticated guest can therefore keep a WebSocket connection open and
receive profile-attribute changes for users the guest cannot discover or view.
Official Mattermost documentation describes these attributes as organizational
metadata including department, role, location, program affiliation, and
clearance level.

## Security invariant

If `UserCanSeeOtherUser(guest, target)` is false and the direct CPA read is
forbidden, a real-time notification path must not disclose that target's user
ID or attribute values to the guest.

## Prerequisites

- Mattermost Enterprise with Guest Accounts and Custom Profile Attributes.
- An authenticated guest account.
- An unrelated target user whom the guest cannot see.
- A public-access CPA field whose value changes while the guest is connected.

The PoC uses only disposable in-process localhost fixtures and a random
synthetic marker. It does not contact a hosted Mattermost instance.

## Steps to reproduce

1. Check out affected Mattermost Server source.
2. Place `bb_cpa_websocket_visibility_test.go` in
   `server/channels/api4/`.
3. From `server/`, create the repository's required Go workspace:

   ```bash
   go work init
   go work use . ./public
   ```

4. Run the isolated test:

   ```bash
   go test ./channels/api4 \
     -run '^TestBBGuestReceivesInvisibleUsersPublicCPAValue$' \
     -count=1 -v
   ```

5. The test creates a guest with no shared team or channel with the target and
   verifies that `UserCanSeeOtherUser` is false.
6. It verifies that the guest's direct
   `GET /api/v4/users/{target}/custom_profile_attributes` request returns 403.
7. It connects the same guest through WebSocket, changes one synthetic public
   CPA value as the target user, and requires the guest to receive the exact
   per-run random marker in `cpa_values_updated`.

## Observed result

```text
=== RUN   TestBBGuestReceivesInvisibleUsersPublicCPAValue
    bb_cpa_websocket_visibility_test.go:81: control_http_status=403 websocket_exact_marker=true
--- PASS: TestBBGuestReceivesInvisibleUsersPublicCPAValue
PASS
```

The test passed four independent times on 12.0.1 and once in a separate
11.10.1 worktree. Current master source at
`540a5d7b5cca9ee22720d7a6f2ec8befefddc585` retains the same paths.

## Expected versus actual

Expected: the global WebSocket delivery layer applies the same
`UserCanSeeOtherUser` boundary as the REST read or scopes the event to users who
may view the target.

Actual: the guest receives the exact raw public CPA value and target user ID
despite a false visibility check and HTTP 403 for the equivalent direct read.

## Impact

An external guest can passively monitor updates to organizational identity
metadata for users outside every team and channel visible to that guest. This
can reveal workforce roles, departments, locations, program membership, or
clearance labels and can map otherwise hidden identities as their values
change.

The PoC proves one exact synthetic value crossed this authorization boundary.
It does **not** claim protected-access fields are exposed, historical bulk
extraction, account takeover, or actual customer data loss.

## Root cause

1. Direct user-target reads call `UserCanSeeOtherUser` and return a permission
   error when it is false.
2. `cpaPatchValues` constructs `WebsocketEventCPAValuesUpdated` with empty user,
   team, and channel broadcast scopes, then publishes it globally.
3. Public-access fields are included as raw values in that event.
4. Guest WebSocket filtering checks user visibility for only `user_updated` and
   `new_user`; every other global event type returns true.

Source references for v12.0.1:

- https://github.com/mattermost/mattermost/blob/v12.0.1/server/channels/api4/properties.go#L993-L1015
- https://github.com/mattermost/mattermost/blob/v12.0.1/server/channels/api4/custom_profile_attributes.go#L443-L453
- https://github.com/mattermost/mattermost/blob/v12.0.1/server/public/model/property_value.go#L283-L295
- https://github.com/mattermost/mattermost/blob/v12.0.1/server/channels/app/platform/web_conn.go#L853-L881
- https://github.com/mattermost/mattermost/blob/v12.0.1/server/channels/app/platform/web_conn.go#L1025-L1034

## Remediation

Scope `cpa_values_updated` to the target user and recipients authorized to view
that user, or extend guest delivery filtering to extract `user_id` and call
`UserCanSeeOtherUser`. Preserve the protected-field withholding as defense in
depth, but do not use field access mode as a substitute for target-user
visibility.

Add a regression test with an unrelated guest and target. Require REST 403 and
absence of the exact marker on WebSocket while retaining delivery to an
authorized viewer.

## Novelty and eligibility assessment

Searches of the Mattermost repository, public GitHub issues/advisories, and the
public security-updates page did not locate this exact event path. That cannot
exclude a private duplicate. The issue requires Enterprise features, so the
authenticated Bugcrowd brief must be checked for current Enterprise-only or
guest-account exclusions before submission.

## Evidence

- `poc/bb_cpa_websocket_visibility_test.go`
- `research/evidence/H-002-cpa-websocket-visibility.json`
- `artifacts/mattermost-cpa-websocket-guest-visibility-poc.zip`
- ZIP SHA-256: `fa0728ce874231c354479405e427b103db17d86f082af3209d9dc0c8efcf080b`
- v12.0.1 source hash: `987e57120dca630dadbcd2638064ab66a02bb81e`
- v11.10.1 source hash: `f9deca984f8a8d38a5f5e50600b45e22c90ebca1`

No credential, cookie, raw customer data, or hosted-system identifier is
included.
