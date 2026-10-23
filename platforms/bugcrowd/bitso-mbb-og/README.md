# Bitso Managed Bug Bounty Engagement · Bugcrowd

**Program:** https://bugcrowd.com/engagements/bitso-mbb-og

**Scope checked:** 2026-10-23 against the signed-in Bugcrowd brief

**Current status:** Public web reachability verified; API and authenticated workflows untested; no vulnerability confirmed

## Scope and rules

- This target config is limited to `https://bitso.com`. The brief also lists `https://nvio.mx/`, `https://nvio.ar/`, `https://onchain.cc/`, and four Bitso iOS/Android apps as in scope; each needs its own configuration before testing.
- Any Bitso property or subdomain absent from the program's in-scope table is out of scope. The brief explicitly excludes `help.bitso.com`, `status.bitso.com`, `dev.bitso.com`, `stage.bitso.com`, and several other hosts. Recheck the live brief before new testing.
- Add `X-Bug-Bounty: Bugcrowd-<username>` to requests. Keep the username in a local environment variable, not in case files.
- The baseline cases also send `User-Agent: BB-Hunter-Workspace/1.0`. Python's default `User-Agent` received HTTP 403 on both `/` and `/register`; the explicit research identifier received HTTP 200. This is an access difference, not a vulnerability.
- Use only self-owned accounts and fixtures. Avoid brute force, denial of service, customer data, real fund movement, and uncontrolled concurrent requests.
- The brief focuses on access control, authentication, financial workflow invariants, races, onboarding/KYC, and API authorization. A positive HTTP status alone is not a finding.
- Bugcrowd currently shows identity verification is required before submissions are enabled for this account.

## Baseline and hypotheses

| ID | Actor / resource / action | Invariant and controlled delta | Status |
|---|---|---|---|
| BASE-001 | Anonymous researcher / public web root / GET | Confirm the configured origin responds while sending the required research header | Observed HTTP 200 with explicit research User-Agent |
| BASE-002 | Anonymous researcher / registration page / GET | Confirm the registration route responds without creating an account | PASS, HTTP 200 with explicit research User-Agent |
| H-001 | Owned account A or B / account profile / read | B must not read A's non-public profile; compare only self-owned fixtures | Hypothesis; route and fixtures unknown |
| H-002 | Owned account / trade or transfer / state change | Server must derive value and enforce the state transition; compare a valid baseline with one altered input | Hypothesis; route and fixtures unknown |
| H-003 | Owned account / session / revoke | Revoked sessions must lose access; compare before and after revocation | Hypothesis; route and fixtures unknown |

## Next steps

1. Complete registration through the user-controlled browser flow. Do not save the password, session cookies, verification codes, or customer data in Git.
2. Map only observed API routes from the self-owned account and the in-scope web application. Record provenance and confirm that each host is explicitly in scope before any request.
3. Build an actor/resource matrix with two self-owned accounts before writing authorization cases.

## Surface coverage

| Surface | Evidence | Status |
|---|---|---|
| Web App | `bitso.com/` and `bitso.com/register` each returned HTTP 200 with the required research header | Reachability verified; no security behavior tested |
| API | No same-origin API operation confirmed yet; client assets alone do not prove a route is deployed or in scope | Untested, pending self-owned account flow |
| Network | Public DNS for `bitso.com` resolved to `162.159.130.10` and `162.159.133.10` (plus IPv6); HTTPS certificate verification succeeded | Passive DNS and one HTTPS connection only; no port or IP scanning |

## Run history

- [2026-10-23 06:42 UTC baseline](runs/20261023-064233-UTC/summary.md): one identified request to `/`; HTTP 403, no vulnerability conclusion.
- [2026-10-23 06:46 UTC registration baseline](runs/20261023-064623-UTC/summary.md): Python default User-Agent received HTTP 403 on `/register`; this was a reachability check, not a security finding.
- [2026-10-23 06:47 UTC identified baseline](runs/20261023-064705-UTC/summary.md): explicit research User-Agent produced HTTP 200 on `/` and `/register`.
