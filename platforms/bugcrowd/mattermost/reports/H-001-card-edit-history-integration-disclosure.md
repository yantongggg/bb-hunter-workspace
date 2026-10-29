# Card edit history exposes stripped interactive-action integration secrets to another channel member

- **Status:** Validated technical candidate; duplicate-family risk remains
- **Category:** Sensitive information disclosure / CWE-200
- **Suggested severity:** Medium, CVSS 3.1 `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` (6.5)
- **Affected asset:** Mattermost Server / Team Edition
- **Affected versions confirmed:** 11.10.1 and 12.0.1
- **Affected route:** `GET /api/v4/posts/{post_id}/edit_history`
- **Validator:** independent clean-fixture reproduction with a live-response baseline and nonmember control

## Summary

The Card edit-history endpoint serializes historical `Post` objects without
removing `PostAction.Integration`, even though Mattermost documents this field
as private plugin data and strips it from normal client-facing Post responses.
An ordinary channel member who did not author the Card can therefore retrieve
the historical action's server-side URL and Context after the Card is edited.

The issue reproduces on 12.0.1 and on 11.10.1, which is listed as fixed for the
closely related CVE-2026-19621. That patch added stripping to post-deletion
WebSocket events and thread responses, but the edit-history path remains
unsanitized.

## Security invariant

A user authorized to view collaborative Card history may receive the Card's
historical client-visible content, but must not receive the raw
`PostAction.Integration` URL or Context. The normal live-post endpoint enforces
this invariant for the same user and object.

## Prerequisites

- A self-hosted Mattermost instance with `FeatureFlags.IntegratedBoards=true`.
- A Card containing an interactive attachment action with an Integration URL or
  Context.
- The Card has been edited, creating a historical version.
- The attacker is an ordinary member of that Card's channel and has the normal
  `edit_post` permission. The attacker is not the Card author.

All validation used disposable localhost containers, three synthetic accounts,
and an `.invalid` integration URL. No hosted instance or real credential was
used.

## Steps to reproduce

1. Start a local affected Mattermost version with Integrated Boards enabled.
2. Create three local accounts: Card author A, ordinary member B, and nonmember
   C.
3. Run the attached PoC with the local fixture credentials supplied only through
   environment variables:

   ```bash
   python3 reproduce_card_edit_history_integration_leak.py
   ```

4. The script creates a private team/channel, adds B, and creates a Card as A
   with these synthetic action-integration markers:

   ```json
   {
     "url": "https://integration.invalid/hook?token=SYNTHETIC-SECRET",
     "context": {"workflow_secret": "SYNTHETIC-CONTEXT"}
   }
   ```

5. A edits the Card once to create a stored historical version.
6. As B, request the live Card. Confirm that the response does not contain an
   `integration` object or either marker.
7. As the same B, request
   `GET /api/v4/posts/{post_id}/edit_history`. The historical response contains
   the full raw Integration URL and Context.
8. As C, request the same edit-history URL. The server returns HTTP 403.

## Observed result

Clean v12.0.1 fixture:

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

The identical assertions also passed on a fresh 11.10.1 fixture.

## Expected versus actual

Expected: B receives legitimate collaborative history with each action's raw
Integration removed, matching the same Post's live representation.

Actual: B receives another author's raw historical Integration URL and private
Context. The endpoint is not public—C receives 403—so the disclosure crosses a
real identity boundary inside the channel.

## Impact

`PostAction.Integration` may contain a server-side webhook URL, credentials
embedded in that URL, and private plugin workflow Context. A low-privilege
channel member can recover those values from an edited Card even though the
product deliberately excludes them from client-facing live Post responses.

The PoC demonstrates cross-identity disclosure of synthetic URL-token and
Context markers. It does not claim SSRF, code execution, account takeover, or a
specific production secret.

## Root cause

- `server/public/model/integration_action.go` states that Integration Context is
  private plugin data and integrations are stripped before Posts reach clients.
- `Post.ToJSON` and `Post.EncodeJSON` call `StripActionIntegrations`.
- `getEditHistoryForPost` intentionally allows any qualifying channel member to
  read Card history when Integrated Boards is enabled.
- It then calls `App.GetEditHistoryForPost` and passes the returned slice to
  `json.NewEncoder(w).Encode(postsList)` directly.
- The app layer redacts attachment file metadata but never strips action
  integrations from the historical Posts.

Source references for v12.0.1:

- https://github.com/mattermost/mattermost/blob/v12.0.1/server/public/model/integration_action.go#L207-L213
- https://github.com/mattermost/mattermost/blob/v12.0.1/server/public/model/post.go#L403-L413
- https://github.com/mattermost/mattermost/blob/v12.0.1/server/channels/api4/post.go#L730-L767
- https://github.com/mattermost/mattermost/blob/v12.0.1/server/channels/app/post.go#L3073-L3102

## Remediation

Before returning edit history to a client, run every historical Post through the
same client-facing sanitization boundary as a live Post, including
`StripActionIntegrations`. Prefer one centralized response sanitizer so newly
added Post-returning paths cannot omit this invariant.

Add a regression test that creates and edits a Card containing both attachment
action integration data and `mm_blocks_actions` integration data, reads its
history as a different channel member, and asserts that URL, Context, and raw
Integration objects are absent while non-secret action presentation remains.

## Duplicate and known-issue assessment

CVE-2026-19621 / MMSA-2026-00766 covers unstripped action integrations in
post-deletion WebSocket events and thread REST responses. Public source changes
from 11.10.0 to 11.10.1 add sanitization to those two locations. No public
advisory or source search located the edit-history endpoint.

This report should be triaged as an omitted serializer/incomplete-fix variant.
Because the original report is private and the sensitive field/root cause class
is shared, a duplicate determination remains possible; that uncertainty is
explicit rather than concealed.

## Evidence

- `reproduce_card_edit_history_integration_leak.py`
- `README.md`
- Sanitized result: `research/evidence/H-001-clean-reproduction.json`
- Local source tag: v12.0.1, build
  `987e57120dca630dadbcd2638064ab66a02bb81e`

No raw response body, account credential, session token, or customer data is
included.

## Local validation results

- Packaged ZIP extracted into a clean directory and reproduced on 12.0.1: PASS.
- Separate fresh 11.10.1 database/server reproduction: PASS.
- Mattermost model unit test
  `TestStripActionIntegrations_MmBlocksActions`: PASS.
- Mattermost focused API regression tests
  `TestGetEditHistoryForPost`,
  `TestGetEditHistoryForPostDoesNotLeakFilesDeniedByPolicy`,
  `TestGetPostStripActionIntegrations`, and
  `TestUpdateCardPostByNonOwner`: PASS with local Postgres/Redis fixtures.
- bb-hunter workspace suite: 135 tests passed and one test was skipped under the
  system Python 3.9 run; the only loader error was Python 3.9 lacking `tomllib`.
  The affected 28-test skill-harness module passed under Python 3.11 (five
  environment-dependent tests skipped).
- Independent evidence-integrity benchmark: 11/11 cases PASS, zero fixture
  false positives.
