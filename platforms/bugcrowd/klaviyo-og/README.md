# Klaviyo Managed Bug Bounty · Bugcrowd

**Program:** https://bugcrowd.com/engagements/klaviyo-og
**Scope checked:** 2026-10-23 against the signed-in Bugcrowd brief
**Status:** Two self-owned free accounts created. Limited API, Hosted Page, and WebApp account-isolation checks completed; no vulnerability confirmed. This is partial coverage of the program, not a test of every listed asset.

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
| AUTHZ-002 | Owned account B and A / account detail / read | B's Accounts Read key must not read A's account by changing the account ID | Observed HTTP 404 on 2026-10-23 |
| AUTHZ-003 | Owned account A and B / account detail / read | A's Accounts Read key must not read B's account by changing the account ID | Observed HTTP 404 on 2026-10-23 |
| BASE-002 | Owned account / account API / read | A custom key with only `accounts:read` should read its issuing account | Observed HTTP 200 on 2026-10-23 |
| AUTHZ-001 | Owned account / profile API / read | The same key without `profiles:read` must not read profiles | Observed HTTP 403 on 2026-10-23 |
| H-002 | Owned account / other API scopes / read | A key without the operation's scope must not read that resource | Hypothesis for other scopes; Profiles boundary passed |
| H-003 | Owned account / user or role / action | Lower-privilege user must not perform owner-only account actions | Hypothesis; route and roles not yet observed |
| AUTHZ-004 | B Accounts Read key / credentials and AI Agent APIs / read | A key without `credentials:read` or `agents:read` must not read these resources | Four GETs returned HTTP 403 |
| AUTHZ-005 | B Accounts Read key / lists / read and create | A key without list permissions must not list or create a self-owned list | GET and POST each returned HTTP 403 |
| HOSTED-001 | A and B / own Hosted Page / public read | Draft stays unavailable; a live page resolves only under its account's host | Four host/path checks: only B live page on B host returned HTTP 200; three others returned 404 |
| HOSTED-002 | B / published page / status change | Unpublished page becomes unavailable and republishing restores it | 200 → 404 → 200, with matching UI Live → Draft → Live |
| HOSTED-003 | B live page / forwarded host routing / read | A supplied A-owned hostname in proxy forwarding headers must not switch the B page response | Baseline, `X-Forwarded-Host`, and `Forwarded` responses were byte-identical; no issue observed |
| WEBAPP-001 | A and B / Landing Page editor / cross-account read | One account cannot open the other's page editor by replacing the page ID | B→A and A→B both displayed Not Found |
| APP-001 | B / A's unpublished OAuth application / read | B may see only basic identifying fields; A-only saved settings, callback URLs, and credentials must stay private | B's filtered list excluded A draft; detail by correct API ID returned 200 with basic fields, null callbacks, and no credential-like fields; no violation observed |
| APP-002 | B read-only key / A's unpublished OAuth application / update | A private key without `applications:write`, issued to another account, must not update A's app | One PATCH returned 403; B post-read and refreshed A UI showed original title, Unpublished, 0 installs |

The official [Get Accounts reference](https://developers.klaviyo.com/en/reference/get_accounts) documents `GET https://a.klaviyo.com/api/accounts`, `accounts:read`, and a 1/s burst / 15/min steady limit. The [Get Account reference](https://developers.klaviyo.com/en/reference/get_account) says a private key can request only its issuing account by ID. The [Get Profiles reference](https://developers.klaviyo.com/en/reference/get_profiles) documents `GET /api/profiles` and `profiles:read`. The [authentication guide](https://developers.klaviyo.com/en/v2026-01-15/docs/authenticate_) says server-side `/api` calls use private API keys. These are documentation facts; the specific response statuses above are observed behavior.

## Next experiments

1. The original A and B Accounts Read keys were not saved by the user. After both replacements were saved in the user's password manager, the original keys were revoked in their respective accounts. No private key value is stored in this workspace. The B replacement key was later disclosed in chat and a terminal session; the user chose not to revoke it. Treat that key as exposed and rotate it before any future sensitive use.
2. Continue with a new, distinct authorization hypothesis after checking the exact route and host against the brief. The dashboard currently uses `www.klaviyo.com`, which is not explicitly named in the target table.
3. Use A's saved Accounts Read-only key or a newly rotated B key for future self-owned experiments. Recheck account context and API scope before each request.

## Network baseline

- Passive DNS for `a.klaviyo.com` returned a Cloudflare CNAME and two IPv4/two IPv6 addresses on 2026-10-23. These are service resolution data, not permission to scan the resolved IPs.
- The API baselines completed TLS-verified HTTPS connections to the named, in-scope host. No port scan or network exploit has been performed.
- At 2026-10-23 07:02 UTC, two single TCP connection attempts to port 443 on the explicitly listed `12.109.179.242/32` timed out after 3 seconds each. This only establishes that this port was not reachable from the current network at that time.
- A later [low-rate eight-IP sample](runs/20261023-074842-UTC/summary.md) checked TCP 80 and 443 on explicitly listed addresses. Only `64.125.104.195:443` accepted a connection. A certificate was presented but one HEAD request timed out before an HTTP response. No vulnerability was found; the remaining infrastructure is untested.

## Runs

- [2026-10-23 06:54 UTC anonymous account API baseline](runs/20261023-065414-UTC/summary.md): one GET to `/api/accounts` without credentials returned HTTP 401. This supports the expected unauthenticated behavior for this route only.
- [2026-10-23 06:58 UTC owned account baseline](runs/20261023-065847-UTC/summary.md): the narrowly scoped key returned HTTP 200 for `/api/accounts` on its issuing account.
- [2026-10-23 06:59 UTC Profiles scope check](runs/20261023-065913-UTC/summary.md): the same key returned HTTP 403 for `/api/profiles?page[size]=1`, as expected without `profiles:read`.
- [2026-10-23 07:10 UTC cross-account detail check](runs/20261023-071031-UTC/summary.md): B's new Accounts Read key returned HTTP 200 with B's account ID from `/api/accounts` in a single baseline request. B's ID matched the public site ID shown in its UI. One GET to `/api/accounts/{A-ID}` then returned HTTP 404. Only the latter request was captured by the case runner; the baseline response was parsed in memory and not stored.
- [2026-10-23 07:15 UTC reverse cross-account detail check](runs/20261023-071543-UTC/summary.md): A's replacement Accounts Read key returned HTTP 200 with A's account ID from `/api/accounts` in a single baseline request. A's ID matched the public site ID shown in its UI. One GET to `/api/accounts/{B-ID}` then returned HTTP 404. Only the latter request was captured by the case runner; the baseline response was parsed in memory and not stored.
- [2026-10-23 07:34 UTC beta scope check](runs/20261023-073420-UTC/summary.md): B's Accounts Read key matched B's own account, while four credentials and AI Agent routes returned HTTP 403.
- [2026-10-23 07:36 UTC owned write and Hosted Page checks](runs/20261023-073648-UTC/summary.md): list read/create without list scope returned HTTP 403. The B live Hosted Page changed 200 → 404 → 200 through unpublish and republish. Cross-account page-editor navigation showed Not Found in both directions.
- [2026-10-23 infrastructure sample](runs/20261023-074842-UTC/summary.md): limited reachability and one HTTP HEAD on listed infrastructure addresses; no finding.
- [2026-10-23 08:03 UTC OAuth app check](runs/20261023-0803-UTC/summary.md): B authenticated, filtered app list did not include A's unpublished app, and detail with the UI client ID returned an inconclusive 400.
- [2026-10-23 08:08 UTC OAuth app boundary](runs/20261023-0808-UTC/summary.md): B read only the documented basic fields of A's unpublished app; callback URLs were null, no credential-like fields appeared, and anonymous detail returned 403. No vulnerability confirmed.
- [2026-10-23 08:11 UTC MCP root](runs/20261023-0811-UTC/summary.md): the explicitly listed HTTP root redirected to HTTPS; redirect was not followed, and MCP operations remain untested.
- [2026-10-23 08:14 UTC write probe precheck](runs/20261023-0814-UTC/summary.md): B authenticated, but the helper stopped before PATCH because the B-visible A title/status did not match; A UI still showed the expected unpublished fixture.
- [2026-10-23 08:16 UTC Hosted Page forwarded-host check](runs/20261023-0816-UTC/summary.md): two forwarding-header variants using only the self-owned A hostname returned the same B live page bytes as the baseline.
- [2026-10-23 08:18 UTC application write scope](runs/20261023-0818-UTC/summary.md): B's read-only key received 403 on one PATCH to A's own app; original title and zero installs remained after A UI reload.

## OAuth application boundary in progress

- A created an unpublished, uninstalled OAuth test application named `BC A OAuth Test 20261023`. Its public application ID is `OAUTH:b9cf1d32-3534-4782-9db5-e683213bd8b3`. The client secret was not copied into this workspace.
- B's old `accounts:read`-only key returned HTTP 403 for the filtered application list and this application detail. This is a scope baseline, not an ownership result.
- One anonymous GET to the A draft application detail with the required beta revision returned HTTP 403. This is an unauthenticated baseline, not a cross-account result.
- B created a new key restricted to `accounts:read` and `applications:read`, but its first manual use failed before the helper started because a shell quote was left open. The user then pasted that key into the unfinished shell command and chat; treat it as exposed. The user chose to retain and use it after disclosure. A subsequent authenticated B test returned the results recorded above. The [Get Application](https://developers.klaviyo.com/en/reference/get_application_beta) documentation says non-owners may see only basic identifying fields for unpublished applications; the [Get Applications](https://developers.klaviyo.com/en/reference/get_applications_beta) documentation says private-key callers see their own applications regardless of status, while public listings include published applications.
- The UI app detail page and Client ID use `OAUTH:<UUID>`, while A's Manage Apps list linked the same app at `/manage-apps/01M5KVYJ27FBMSTHHM155VAX98`. The [API schema](https://raw.githubusercontent.com/klaviyo/openapi/main/openapi/beta/apis/get_application_beta.json) documents application resource `id` separately from `client_id`. The prior 400 is consistent with using the Client ID in an API resource path; the response error detail was not captured, so no authorization outcome can be inferred from it.
- The local helper `tools/klaviyo_owned_application_boundary.py` runs without arguments using A's owner-visible resource ID, requires a visible `READY` handshake before hidden key input, verifies that the key belongs to B, then checks the filtered list and detail. It accepts an optional API resource ID override and rejects the UI `OAUTH:` identifier. It prints statuses and field names only and does not save the key or raw responses. The user must run this from their own Terminal; Codex cannot control the protected Terminal app, and the Codex in-app terminal was previously observed to show an ordinary shell rather than the helper's hidden input prompt.
- The [Update Application reference](https://developers.klaviyo.com/en/reference/update_application_beta) limits PATCH to an app the caller owns and requires `applications:write` for private keys. The `tools/klaviyo_owned_application_write_boundary.py` helper verified B identity and A's exact API resource ID, attempted one title change using B's read-only key, and got HTTP 403. The scope boundary passed; testing tenant ownership would require a separate B key with Applications Write and a B-owned application for a positive write baseline.

A PASS or FAIL verdict is not a vulnerability finding.
