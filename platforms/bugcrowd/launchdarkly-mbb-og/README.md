# LaunchDarkly Managed Bug Bounty Engagement · Bugcrowd

**Program:** https://bugcrowd.com/engagements/launchdarkly-mbb-og
**Scope checked:** 2026-10-23 against the signed-in Bugcrowd brief
**Status:** Org A trial is live as `cici@bugcrowdninja.com` (company **Bugcrowd**, project **default**, env **test**). Owned flag `bb-owned-kill-switch` created (Test = Off). Reader token `bb-reader-a` exists locally (suffix `bc00` only in notes). Org B not created. No vulnerability confirmed.

## Why this target

Klaviyo already has a day of negative API/Hosted Page/OAuth results and a lower payout band (`$150–$3,500`). LaunchDarkly is a full-access ninja-email SaaS with **web app + REST + streaming/event network** in one brief, P1 `$6,500–$7,500`, ~5-day validation, and they asked researchers to look at **custom contexts** and **experimentation**.

Compared while signed in:

| Program | Why not first |
|---|---|
| Klaviyo | Already exercised; `www` not explicitly listed |
| Vinted | Fresh public marketplace, but GDPR/PII landmines for a browser agent |
| Zendesk | High payout, mature, trial-instance rules, many ineligible classes |
| Lightspeed Hospitality | Shared pre-provisioned stores, narrow scope, ~1 month triage |

## Scope and rules

- In-scope hosts for this runner: `app.launchdarkly.com`, `events.launchdarkly.com`, `stream.launchdarkly.com`, `docs.launchdarkly.com`. `https://launchdarkly.com/docs` and LaunchDarkly open-source `*-sdk` repos are also listed. Unlisted subdomains are out of scope.
- Out of scope: `launchdarkly.com` marketing, `blog.`, `sandbox.`, `slack.`, `status.`, `launchdarkly.atlassian.net`. Jira ServiceDesk public registration is a known excluded issue.
- Sign up with `@bugcrowdninja.com`. This researcher only has `cici@bugcrowdninja.com` (no plus-alias inbox). Brief also permits any address containing the substring `bugcrowd`.
- Customer-facing APIs: `/api/v2/` and `/internal/` with `ldso` session cookie or Account Settings access token. `/private/` is not meant for non-LaunchDarkly users; reachability there is in-scope to report.
- Client-side SDK keys and website tokens (Algolia, TrackJS, etc.) are intended public. Do not report them.
- Use only self-owned orgs. No other-customer data. No DoS, support-chat, email bombing, or third-party integrations.
- SSRF/webhook reports need proof the target was reached plus metadata.
- If a finding would modify or destroy data beyond a self-owned fixture, stop and report.
- Known excluded: rate limit on verification/forgot-password, HTML injection in app/email fields, password-reset link surviving email change, missing `HttpOnly`/`Secure` except on `ldso`.
- Bugcrowd currently requires identity verification before this researcher account can submit reports.

## Attack surface

- Base URL: `https://app.launchdarkly.com`
- Auth: session cookie `ldso`, or `Authorization` access token from Account Settings
- Actors: A = org-owner (`cici@bugcrowdninja.com`, org name Bugcrowd), B = second self-owned org-owner (pending; same ninja address if LaunchDarkly allows a second account), later a low-priv invitee inside A
- Owned fixture: project key `default`, flag key `bb-owned-kill-switch` in env `test`. Sample `ld-example-*` flags came with the trial; do not treat those as customer data.
- Docs: [REST API](https://launchdarkly.com/docs), [contexts](https://launchdarkly.com/docs/home/flags/contexts/intro.md), [roles](https://launchdarkly.com/docs/home/getting-started/roles.md)

## Object inventory

| Object | ID location | Owner | List | Detail | Update | Delete | Export | Async |
|---|---|---|---|---|---|---|---|---|
| Organization / account | API caller identity | A/B | | | | | | |
| Project | path | A | | | | | | |
| Environment | path | A | | | | | | |
| Feature flag | path (`/api/v2/flags/{projectKey}/{featureFlagKey}`) | A (`bb-owned-kill-switch`) | unauth 401 | | | | | |
| Segment | path | A | | | | | | |
| Context / context kind | path / key | A | | | | | | |
| Member / role / token | path | A | | | | | | |
| Experiment | path | A | | | | | | |
| Webhook / integration | path | A | | | | | | |
| AgentControl config | path | A | | | | | | |

## Role × operation

| Operation | Anon | A owner | B other org | Low-priv in A |
|---|---|---|---|---|
| Read A flag | deny | allow | deny | TBD |
| Update A flag | deny | allow | deny | TBD |
| Read A access token / SDK key | deny | allow | deny | TBD |
| Hit `/private/` | deny | deny | deny | deny |
| Client stream targeting rules | limited | n/a | n/a | n/a |

## Priority hypotheses

| ID | Hypothesis | Baseline | Delta | Impact | Status |
|---|---|---|---|---|---|
| H-001 | Cross-org object IDOR on `/api/v2/` flags, projects, members, tokens | A reads own flag | B token + A ids | Tenant data | Untested |
| H-002 | Environment isolation: Test SDK/settings must not mutate Production | A Test write | same id against Prod | Prod state | Untested |
| H-003 | Custom context / segment leaks other-org contexts | A context list | B token + A context key | PII/targeting | Untested |
| H-004 | Client streamer exposes server-side targeting rules | client-side ID | request full flag config | Rule leak | Untested |
| H-005 | `/private/` or `/internal/` reachable without auth | unauthenticated GET | session/token | Internal API | `/private/` 404; `/internal/` index 200 with `_links` only; `/internal/account` and `/internal/actions` 401. Public REST catalog `/api/v2/` is the same pattern. Not a finding. |
| H-006 | Access-token scope bypass (read token writes flags) | scoped token | privileged verb | Privilege | Untested |
| H-007 | Invitee / custom role can perform admin actions | reader baseline | PATCH flag or members | BFLA | Untested |
| H-008 | AgentControl / Vega / MCP tool call across orgs | A config | B token + A id | AI tenant leak | Untested |
| H-009 | Webhook SSRF to researcher listener | A webhook | owned callback | SSRF | Untested |

## Runs

- [2026-10-23 11:27 UTC anonymous API baseline](runs/20261023-112751-UTC/summary.md): `GET /api/v2/projects` returned HTTP 401. `GET /private/` returned HTTP 404.
- Org A signup: Preview form at `https://app.launchdarkly.com/signup` with `cici@bugcrowdninja.com` (the researcher-owned ninja address; no plus-alias). `POST signupv2` succeeded and the UI is waiting on a 6-digit email code. Password is not stored in this workspace. A prior plus-alias attempt was abandoned because that inbox does not exist.
- [2026-10-23 11:32 UTC `/internal/` index](runs/20261023-113243-UTC/summary.md): unauthenticated GET returned HTTP 200 JSON with only `_links`. First assertion expected 401, so the runner marked FAIL. Follow-up GETs to `/internal/account` and `/internal/actions` returned HTTP 401. This is a public index, not a finding.
- [2026-10-23 11:34 UTC `/internal/` children](runs/20261023-113416-UTC/summary.md): index 200 with `_links` only; account and actions 401. PASS against the corrected invariant.
- [2026-10-23 11:34 UTC flags collection](runs/20261023-113421-UTC/summary.md): `GET /api/v2/flags/default` returned HTTP 401.
- Org A verified with the ninja-inbox 6-digit code. Welcome flow used company name Bugcrowd, role Engineer, first action Feature flag. Flag `bb-owned-kill-switch` created in project `default` / env `test`.
- Reader token `bb-reader-a` created in Authorization settings. Token value is not stored in Git.
- [2026-10-23 11:40 UTC owned projects](runs/20261023-114059-UTC/summary.md): A Reader token `GET /api/v2/projects` returned HTTP 200 with `items` length 1.
- [2026-10-23 11:41 UTC owned flag](runs/20261023-114122-UTC/summary.md): same token `GET /api/v2/flags/default/bb-owned-kill-switch` returned HTTP 200.

## Findings

None.

## Next experiments

1. Save A's Reader token `bb-reader-a` in the password manager only (`BB_TOKEN_A`). Value is not in Git.
2. Create org B with the same `cici@bugcrowdninja.com` if LaunchDarkly allows a second account, or invite a second self-owned member for a low-priv role.
3. One B→A flag/project detail GET (AUTHZ-002) using A's project key `default` and flag `bb-owned-kill-switch`.
