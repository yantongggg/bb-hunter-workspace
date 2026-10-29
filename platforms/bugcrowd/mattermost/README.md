# Mattermost public bug bounty research

Status: `active / validated-candidate / duplicate-family-review`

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
