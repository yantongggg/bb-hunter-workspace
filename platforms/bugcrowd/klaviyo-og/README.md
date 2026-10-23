# Klaviyo Managed Bug Bounty · Bugcrowd

**Program:** https://bugcrowd.com/engagements/klaviyo-og
**Scope checked:** 2026-10-23 against the signed-in Bugcrowd brief
**Status:** API documentation mapped; anonymous authentication baseline observed; authenticated workflows untested; no vulnerability confirmed.

## Scope and rules

- This runner targets only the explicitly listed `https://a.klaviyo.com/api/*`. Other in-scope assets include `https://klaviyo.com/*`, specified wildcard services, and individual infrastructure IPs. Each needs separate scope validation and configuration before active tests. Unlisted subdomains are out of scope.
- `klaviyo.com` redirects marketing and sign-up pages to `www.klaviyo.com`; the brief does not explicitly list `www.klaviyo.com`. Browser viewing of sign-up is not evidence that `www` is authorized for active testing.
- Use the Bugcrowd email to sign up. Put `Bugcrowd` in the Company Name. Use only self-owned test accounts. No customer-account attacks, automated form spam, DoS, or bulk enumeration.
- `/api/v1/people` enumeration is outside safe harbor except a single test on the base path without a page parameter or with `page=1`. This workspace has no case for that route.
- If PII or regulated data appears, stop and do not retain it. Keep account credentials, API keys, cookies, and raw responses out of Git.
- Bugcrowd currently displays an identity-verification requirement before this researcher account can submit reports.

## Surface and hypotheses

| ID | Actor / resource / action | Invariant and controlled delta | Status |
|---|---|---|---|
| BASE-001 | Anonymous researcher / account API / GET | An unauthenticated request to the documented API endpoint should receive an auth error | Observed HTTP 401 on 2026-10-23 |
| H-001 | Owned account A and B / account resource / read | A key must only read its issuing account; compare two self-owned accounts and a single changed account ID | Hypothesis; requires two accounts and read-only keys |
| H-002 | Owned account / API key scope / read | A key without `accounts:read` must not read account details; compare scoped keys on own account | Hypothesis; requires owned key fixtures |
| H-003 | Owned account / user or role / action | Lower-privilege user must not perform owner-only account actions | Hypothesis; route and roles not yet observed |

The official [Get Accounts reference](https://developers.klaviyo.com/en/reference/get_accounts) documents `GET https://a.klaviyo.com/api/accounts`, `accounts:read`, and a 1/s burst / 15/min steady limit. The [authentication guide](https://developers.klaviyo.com/en/v2026-01-15/docs/authenticate_) says server-side `/api` calls use private API keys. These are documentation-only route facts, not observed authorization behavior.

## Next experiments

1. Complete user-controlled account registration; use a new password. Do not record the password or sessions here.
2. Observe the actual account URL/host and API traffic in the self-owned session; recheck every host against the brief.
3. If needed, create local read-only API key fixtures with narrow scopes, then compare one valid owned-account baseline against one controlled authorization change.

## Network baseline

- Passive DNS for `a.klaviyo.com` returned a Cloudflare CNAME and two IPv4/two IPv6 addresses on 2026-10-23. These are service resolution data, not permission to scan the resolved IPs.
- The single API baseline completed a TLS-verified HTTPS connection to the named, in-scope host. No port scan, network exploit, or infrastructure IP test has been performed.

## Runs

- [2026-10-23 06:54 UTC anonymous account API baseline](runs/20261023-065414-UTC/summary.md): one GET to `/api/accounts` without credentials returned HTTP 401. This supports the expected unauthenticated behavior for this route only.

A PASS or FAIL verdict is not a vulnerability finding.
