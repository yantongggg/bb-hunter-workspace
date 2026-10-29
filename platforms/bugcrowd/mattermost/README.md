# Mattermost public bug bounty research

Status: `active / two-validated-candidates / brief-review-required`

## Scope snapshot (2026-10-29)

- Program: https://bugcrowd.com/engagements/mattermost-mbb-public
- Current public status: submissions open; bounty range reported as USD 150–2,000.
- In-scope focus for this run: Mattermost server/open-source product on a researcher-owned localhost deployment.
- Explicitly excluded from testing: Mattermost, customer, community, and third-party hosted instances; production infrastructure; all data not created by this researcher.
- Mattermost's official disclosure policy explicitly permits installing and testing a self-hosted copy and forbids testing hosted user/customer instances.
- Before any submission, re-open the authenticated Bugcrowd brief and compare its complete exclusions/known-issues list with this snapshot.

Sources:

- https://mattermost.com/company/responsible-disclosure/
- https://mattermost.com/blog/unveiling-the-future-of-our-bug-bounty-program/
- https://bugs.maliqbarnard.com/programs/mattermost-mbb-public (current public scope mirror; secondary)

## Local target

- Release: `v12.0.1` (published 2026-10-22)
- Source checkout: `/Users/claw/bb/targets/Mattermost-v12.0.1`
- Execution boundary: localhost/disposable containers only.
- No credentials, cookies, tokens, private captures, or unsanitized bodies are stored here.

## Actor and resource model

Planned owned fixtures:

| Actor | Role | Ownership boundary |
|---|---|---|
| A | team/channel owner or admin | Team A, private channel A, posts/files/jobs A |
| B | ordinary member in a separate team | Team B, private channel B, posts/files/jobs B |
| C | low-privilege guest where supported | explicitly invited resources only |
| anonymous | no session | public endpoints only |

Priority resources and transitions:

1. File and post ownership across channel/team boundaries.
2. Invite, membership, guest-to-member, role, and session transitions.
3. Export, search, async job, permalink, and shared-channel retrieval paths.
4. Plugin/webhook/bot-created resources whose parent authorization may diverge from child authorization.
5. Playbook and Boards state transitions only if their current versions remain explicitly in scope.

## Initial hypotheses

These are untested leads, not findings:

1. Nested resources may authorize a child identifier without re-validating its team/channel parent.
2. Async/export/search endpoints may expose objects correctly denied by direct detail endpoints.
3. Membership or role changes may leave reusable capabilities, websocket subscriptions, or sessions with stale authorization.

Every experiment requires a valid baseline, one changed variable, a negative control, and verification of persisted state.

## Current result

### H-002 — Guest visibility bypass via global CPA WebSocket event

A higher-impact authorization candidate is independently reproduced on
Mattermost Server 12.0.1 and 11.10.1:

- a guest and target shared no team or channel;
- `UserCanSeeOtherUser` returned false;
- the guest's direct read of the target's Custom Profile Attribute values
  returned HTTP 403;
- the same guest nevertheless received the target's exact synthetic public CPA
  value through the global `cpa_values_updated` WebSocket event;
- the result passed four times on 12.0.1 and once in a separate 11.10.1
  worktree;
- current master source retains the same global broadcast and guest
  default-allow path.

The demonstrated impact is cross-visibility disclosure of one synthetic value.
Potential organizational metadata includes role, location, department, program
affiliation, and clearance labels. Protected-access fields, historical bulk
extraction, and real customer exposure are not claimed.

Artifacts:

- `reports/H-002-cpa-websocket-guest-visibility-bypass.md`
- `poc/bb_cpa_websocket_visibility_test.go`
- `research/evidence/H-002-cpa-websocket-visibility.json`
- `artifacts/mattermost-cpa-websocket-guest-visibility-poc.zip`

Submission gate: re-read the authenticated Bugcrowd brief for Enterprise-only
feature exclusions and package/test the final ZIP in a clean checkout.
The project evidence gate intentionally leaves this live-program item at
`hypothesis`: its mechanical runner cannot ingest the Go API/WebSocket test and
it requires an external semantic-intent review. The separate technical
validator verdict is `likely`, with five controlled reproductions.

### H-001 — Card edit-history integration disclosure

Validated on fresh local Mattermost Team Edition `12.0.1` and `11.10.1`
fixtures:

- a different ordinary channel member could read the Card's raw historical
  `PostAction.Integration` URL and private Context;
- the same member's live-post response correctly omitted those fields;
- an authenticated nonmember received HTTP 403;
- only synthetic `.invalid` URL and context markers were used.

This is a technically reproduced Medium confidentiality candidate, not yet a
submission-ready novelty claim. CVE-2026-19621 covers the same private data type
on deletion WebSocket and thread-response paths. The edit-history path remains
vulnerable in 11.10.1, a release listed as fixed for that CVE, which supports an
incomplete-fix variant; the private original report may still make it a
duplicate.

Artifacts:

- `reports/H-001-card-edit-history-integration-disclosure.md`
- `artifacts/mattermost-card-edit-history-integration-disclosure-poc.zip`
- `research/evidence/H-001-clean-reproduction.json`

Framework note: the canonical evidence runner intentionally rejects HTTP
localhost for non-lab platforms, so it cannot machine-confirm a locally
self-hosted public-program target. H-001 therefore remains a validated technical
candidate rather than a canonical `finding confirm` record; the two independent
runtime reproductions and controls are retained separately.

### Disproved leads

- Scheduled-post `user_id` / `channel_id` mutation: the application restores
  non-updatable original fields and execution rechecks permissions.
- Bookmark/View nested-ID parent mismatch: handler or store paths revalidate the
  parent channel relationship.
- Channel-removal stale authorization: after revocation, post/thread/channel and
  file reads returned 403, search returned no marker, and the pre-existing
  member WebSocket stopped receiving new private-channel posts. An unrelated
  nonmember control also received nothing.
