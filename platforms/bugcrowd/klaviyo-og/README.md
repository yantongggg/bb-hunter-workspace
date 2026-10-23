# Klaviyo Managed Bug Bounty · Bugcrowd

**Program:** https://bugcrowd.com/engagements/klaviyo-og
**Scope checked:** 2026-10-23 against the signed-in Bugcrowd brief
**Status:** Self-owned free account reached dashboard; API authentication and one scope boundary tested; no vulnerability confirmed.

## Scope and rules

- This runner targets only the explicitly listed `https://a.klaviyo.com/api/*`. Other in-scope assets include `https://klaviyo.com/*`, specified wildcard services, and individual infrastructure IPs. Each needs separate scope validation and configuration before active tests. Unlisted subdomains are out of scope.
- `klaviyo.com` redirects marketing and sign-up pages to `www.klaviyo.com`; the brief does not explicitly list `www.klaviyo.com`. Browser viewing of sign-up is not evidence that `www` is authorized for active testing.
- Use the Bugcrowd email to sign up. Put `Bugcrowd` in the Company Name. Use only self-owned test accounts. No customer-account attacks, automated form spam, DoS, or bulk enumeration.
- `/api/v1/people` enumeration is outside safe harbor except a single test on the base path without a page parameter or with `page=1`. This workspace has no case for that route.
- If PII or regulated data appears, stop and do not retain it. Keep account credentials, API keys, cookies, and raw responses out of Git.
- Bugcrowd currently displays an identity-verification requirement before this researcher account can submit reports.
- The API target's known-issues panel lists 2 unique IDOR issues (7 total reports), 1 unique SSRF, 1 form rate-limit issue, and 1 SSTI issue as of this scope check. These counts do not identify routes or establish that any new observation is a duplicate; compare exact root cause before reporting.

## Surface and hypotheses

| ID | Actor / resource / action | Invariant and controlled delta | Status |
|---|---|---|---|
| BASE-001 | Anonymous researcher / account API / GET | An unauthenticated request to the documented API endpoint should receive an auth error | Observed HTTP 401 on 2026-10-23 |
| H-001 | Owned account A and B / account resource / read | A key must only read its issuing account; compare two self-owned accounts and a single changed account ID | Hypothesis; requires two accounts and read-only keys |
| BASE-002 | Owned account / account API / read | A custom key with only `accounts:read` should read its issuing account | Observed HTTP 200 on 2026-10-23 |
| AUTHZ-001 | Owned account / profile API / read | The same key without `profiles:read` must not read profiles | Observed HTTP 403 on 2026-10-23 |
| H-002 | Owned account / other API scopes / read | A key without the operation's scope must not read that resource | Hypothesis for other scopes; Profiles boundary passed |
| H-003 | Owned account / user or role / action | Lower-privilege user must not perform owner-only account actions | Hypothesis; route and roles not yet observed |

The official [Get Accounts reference](https://developers.klaviyo.com/en/reference/get_accounts) documents `GET https://a.klaviyo.com/api/accounts`, `accounts:read`, and a 1/s burst / 15/min steady limit. The [Get Profiles reference](https://developers.klaviyo.com/en/reference/get_profiles) documents `GET /api/profiles` and `profiles:read`. The [authentication guide](https://developers.klaviyo.com/en/v2026-01-15/docs/authenticate_) says server-side `/api` calls use private API keys. These are documentation facts; the specific response statuses above are observed behavior.

## Next experiments

1. Keep the one-time private key in the user's password manager. Its creation was approved and the key has only Accounts Read access. The temporary local file used for these tests was deleted.
2. Observe the actual account URL/host and API traffic in the self-owned session; recheck every host against the brief. The dashboard currently uses `www.klaviyo.com`, which is not explicitly named in the target table.
3. Compare one valid owned-account baseline against one controlled authorization change. A cross-account ID test requires a second self-owned account; do not use customer IDs.

## Network baseline

- Passive DNS for `a.klaviyo.com` returned a Cloudflare CNAME and two IPv4/two IPv6 addresses on 2026-10-23. These are service resolution data, not permission to scan the resolved IPs.
- The single API baseline completed a TLS-verified HTTPS connection to the named, in-scope host. No port scan, network exploit, or infrastructure IP test has been performed.

## Runs

- [2026-10-23 06:54 UTC anonymous account API baseline](runs/20261023-065414-UTC/summary.md): one GET to `/api/accounts` without credentials returned HTTP 401. This supports the expected unauthenticated behavior for this route only.
- [2026-10-23 06:58 UTC owned account baseline](runs/20261023-065847-UTC/summary.md): the narrowly scoped key returned HTTP 200 for `/api/accounts` on its issuing account.
- [2026-10-23 06:59 UTC Profiles scope check](runs/20261023-065913-UTC/summary.md): the same key returned HTTP 403 for `/api/profiles?page[size]=1`, as expected without `profiles:read`.

A PASS or FAIL verdict is not a vulnerability finding.
