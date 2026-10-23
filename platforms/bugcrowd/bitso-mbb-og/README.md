# Bitso Managed Bug Bounty Engagement · Bugcrowd

**Program:** https://bugcrowd.com/engagements/bitso-mbb-og

**Scope checked:** 2026-10-23 against the signed-in Bugcrowd brief

**Current status:** Public web baseline observed (HTTP 403); no vulnerability confirmed

## Scope and rules

- This target config is limited to `https://bitso.com`. The brief also lists `https://nvio.mx/`, `https://nvio.ar/`, `https://onchain.cc/`, and four Bitso iOS/Android apps as in scope; each needs its own configuration before testing.
- Any Bitso property or subdomain absent from the program's in-scope table is out of scope. The brief explicitly excludes `help.bitso.com`, `status.bitso.com`, `dev.bitso.com`, `stage.bitso.com`, and several other hosts. Recheck the live brief before new testing.
- Add `X-Bug-Bounty: Bugcrowd-<username>` to requests. Keep the username in a local environment variable, not in case files.
- Use only self-owned accounts and fixtures. Avoid brute force, denial of service, customer data, real fund movement, and uncontrolled concurrent requests.
- The brief focuses on access control, authentication, financial workflow invariants, races, onboarding/KYC, and API authorization. A positive HTTP status alone is not a finding.
- Bugcrowd currently shows identity verification is required before submissions are enabled for this account.

## Baseline and hypotheses

| ID | Actor / resource / action | Invariant and controlled delta | Status |
|---|---|---|---|
| BASE-001 | Anonymous researcher / public web root / GET | Confirm the configured origin responds while sending the required research header | Observed HTTP 403; cause unknown |
| H-001 | Owned account A or B / account profile / read | B must not read A's non-public profile; compare only self-owned fixtures | Hypothesis; route and fixtures unknown |
| H-002 | Owned account / trade or transfer / state change | Server must derive value and enforce the state transition; compare a valid baseline with one altered input | Hypothesis; route and fixtures unknown |
| H-003 | Owned account / session / revoke | Revoked sessions must lose access; compare before and after revocation | Hypothesis; route and fixtures unknown |

## Next steps

1. Resolve whether the `bitso.com` root's HTTP 403 reflects a normal access rule, bot protection, or a local egress restriction. Do not infer a security finding from it.
2. Map only observed routes from authorized accounts and the in-scope web application. Record provenance and avoid copying raw traffic into Git.
3. Build an actor/resource matrix with two self-owned accounts before writing authorization cases.

## Run history

- [2026-10-23 06:42 UTC baseline](runs/20261023-064233-UTC/summary.md): one identified request to `/`; HTTP 403, no vulnerability conclusion.
