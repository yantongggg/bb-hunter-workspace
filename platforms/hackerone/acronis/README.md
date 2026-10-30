# Acronis HackerOne research

## Status

- Session: `S-20261029T023447`
- State: `blocked-before-target-traffic`
- Target traffic sent: none
- Credentials stored: none

## Live policy snapshot

Captured 2026-10-29 from the public Acronis HackerOne policy. Re-check the live
policy before every active run; this file does not grant authorization.

- Preferred research asset: `beta-cloud.acronis.com` (Tier 1 credentialed beta).
- Tier 1 also covers Acronis Customer Portal, `*-api-*.acronis.com`, and
  `*.acronis.work`, but the program asks researchers to avoid production where
  possible.
- `*.acronis.com`, `*.devicelock.com`, and `*.5nine.com` are listed in scope.
- Advanced Automation, including `/api/integration/advanced-automation/`, is
  temporarily excluded from Tier 1 and treated as Tier 3.
- Automated web/API tools: aggregate maximum 5 requests/second per host and the
  researcher's exact `@wearehackerone.com` address in `User-Agent`.
- Only researcher-owned accounts and resources. Stop on any foreign or sensitive
  data; do not retain it.
- Minimize exploitation, avoid disruption, and manually validate AI/tool leads.
- No public disclosure without explicit Acronis consent.

Canonical policy: <https://hackerone.com/acronis/>

## Preconditions before target traffic

- [ ] Exact HackerOne username recorded (non-secret).
- [ ] Exact program relay address confirmed (non-secret; never invent an alias).
- [ ] `beta-cloud.acronis.com` credential request approved.
- [ ] Two self-owned identities or an approved self-owned tenant/sub-tenant
      arrangement available.
- [ ] Per-host limiter set below the policy ceiling (initial cap: 1 request/sec).
- [ ] Authentication material supplied through local secret storage, not Git or
      chat.

## Initial actor/resource model

Actors to establish in the beta environment:

- A: owner/partner administrator.
- B: self-owned lower-privilege user or separate self-owned tenant actor.
- API client A and, if supported, API client B.

Resources of interest:

- partner tenant and customer/sub-tenant;
- users, roles, invitations, and API clients;
- application/service bindings;
- one-time login tokens and external-login transitions;
- exports and asynchronous jobs exposed by the product UI.

## First-pass hypotheses

These are untested model inferences, not findings.

1. Tenant-scoped object operations may bind an object ID without verifying that
   the authenticated principal is entitled to the parent tenant.
2. UI roles and API-client privileges may diverge across tenant/sub-tenant
   transitions.
3. OTT or external-login transitions may be insufficiently bound to intended
   user, tenant, purpose, or post-login destination.

No hypothesis may be tested against a stranger identifier. A candidate requires
a valid baseline, a one-variable control, persisted-state verification, and
independent validation before confirmation.
