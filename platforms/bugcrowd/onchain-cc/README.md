# Onchain.cc · Bitso Bugcrowd engagement

**Program:** https://bugcrowd.com/engagements/bitso-mbb-og

**Scope checked:** 2026-10-23 against the signed-in Bugcrowd brief

**Current status:** Public page and documentation reachability verified; no vulnerability confirmed

## Scope and identification

- The exact `https://onchain.cc/` target is listed in the Bitso engagement with an API Testing tag. This configuration sends requests only to that origin. Discovered hosts or subdomains are not automatically in scope.
- Send `X-Bug-Bounty: Bugcrowd-<username>` on every request. The case files use a local environment variable and do not store the username.
- Use only self-owned fixtures. Do not move real funds, submit real orders, exhaust services, or test other users' data.

## Observed public surface

| Route | Evidence | Status |
|---|---|---|
| `/` | Public HTML links on the exact in-scope origin | BASE-001 PASS, HTTP 200 |
| `/docs` | Same-origin link from `/`; documentation page returned HTTP 200 | BASE-002 PASS, HTTP 200 |
| `/onchain-docs/...` | Same-origin links from `/docs` describing spot, swap, perps, predictions, and Colosseum | Documentation only; no API operation inferred |

Ten same-origin public JavaScript chunks were reviewed without saving their contents. They mentioned `app.onchain.cc`, but yielded no confirmed same-origin API path. The subdomain is absent from the program's explicit target list, so it has not been contacted or treated as in scope.

## Hypotheses requiring controlled fixtures

| ID | Actor / resource / action | Security invariant | Status |
|---|---|---|---|
| H-001 | Owned wallet / order / submit | Server must enforce owner, balance, quote, and order state | Hypothesis; no endpoint or fixture established |
| H-002 | Owned wallet / cashback or reward / claim | One eligible event must yield at most one claim | Hypothesis; no endpoint or fixture established |
| H-003 | Owned session / portfolio / read | Another actor must not see non-public positions or balances | Hypothesis; two self-owned actors needed |

## Next steps

1. Observe actual same-origin API calls from a self-owned account. Record method/path and provenance before creating a case.
2. Confirm any separate API host is explicitly in scope before contacting it. Keep financial experiments in harmless self-owned fixtures.
3. Build an actor/resource matrix and use one controlled change per case.

## Run history

- [2026-10-23 06:48 UTC public baseline](runs/20261023-064847-UTC/summary.md): `/` and `/docs` each returned HTTP 200 with the required research identifier.
