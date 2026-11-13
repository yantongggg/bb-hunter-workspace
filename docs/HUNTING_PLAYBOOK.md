# Hunting playbook

How paid bugs are actually found. Skills under `.agents/skills/` are the operator procedures; this file is the sourced method catalog.

## What pays

Across HackerOne, Bugcrowd and YesWeHack, the repeatable money is still **broken access control**, **business-logic invariants**, **OAuth/session account takeover**, **SSRF/webhooks**, and **GraphQL resolver authz**. XSS and cache bugs pay when you follow an object across views and escalate to ATO. Scanner volume does not.

## Operator loop

1. **Brief.** Exact in-scope hosts, excluded classes, known issues, rate limits, safe-harbor notes. Files here do not grant authorization.
2. **Use the product.** Create two self-owned accounts (A owner, B other user/tenant). Click every money, identity, export, invite, admin, webhook and share flow with a proxy recording. YesWeHack’s 2024 #1 business-logic hunter (Kto94) starts here: understand the app as a user, then try to bypass limits that have financial impact.
3. **Surface.** Correlate UI traffic, local JS bundles, OpenAPI, mobile/SDK strings and HAR. `python3 tools/ingest_surface.py` extracts path and parameter *names* from local files. A path in JS is a hypothesis until it is observed on an in-scope host.
4. **Object inventory.** Every identifier in path, query, JSON body, headers, GraphQL variables, files and job IDs. For each object: list, detail, update, delete, export, share, async retrieve.
5. **Role × operation matrix.** Anon, A, B, low-privilege, admin. YesWeHack’s 2025 #1 IDOR hunter (Xel) models “should this principal be allowed to do X?” from the business, not from the docs.
6. **Rank.** `impact × reachability × evidence gain / effort`. Identity, money, exports and tenant boundaries first.
7. **One-delta experiment.** Valid baseline, one changed actor/id/verb/field/order, expected invariant, observed response **and** persisted state.
8. **Validate.** HTTP 200 is not a finding. Run the false-positive checks in `$false-positive-validator`.
9. **Escalate.** Turn a weird response into a durable effect: read B’s object, change B’s state, move test credit, take over the session.
10. **Record.** Timestamped run, sanitized report, next three pivots. Resume from README status so work is not repeated.

## Access control (IDOR / BOLA / BFLA)

Patterns that show up in write-ups:

- Swap A’s object ID for B’s while authenticated as A (and the reverse).
- Same object, different verb: GET denied, PUT/PATCH/DELETE allowed.
- Path ID locked, query/body `userId` / `accountId` still trusted (“parameter blinding”).
- List/search/export/async job returns objects the detail route hides, or the reverse.
- Nested resource uses child ID without checking parent ownership.
- GraphQL `node(id:)` or aliased batch skips the REST guard.
- 204/empty body: issue GET or reload the fixture; Omar ElSayed-style method switch after silent success.
- Array wrap / duplicate keys (`id[]=`, JSON `"id": ["B"]`) against parsers that authorize the first value and use the second.
- UUID/hash IDs: still test with B’s *real* ID from the second account. Obscurity is not authorization.

Run valid-other-user, no-token, and invalid-token controls separately for each
operation. If only the valid other user succeeds, the evidence supports a
horizontal authorization failure rather than a public endpoint. A denied write
does not validate the adjacent read path, or vice versa.

Always use two self-owned fixtures. Do not brute-force stranger IDs.

## Information disclosure

Drak3hft7 (YesWeHack 2025 #1 CWE-200): map JS + API, then **diff responses across roles, accounts and states**. Ask “why is this field here?” and “who should see it?”. Legacy, debug, unused serializers and export endpoints over-share more often than the main UI.

`python3 tools/ab_compare.py` compares status, body hash and top-level JSON keys for the same case under two local tokens. Matching 200s still need an ownership and sensitivity check.

## Business logic

Kto94: chase **impact**, especially money. Typical invariants:

- Client cannot set final price, currency, quantity or tax.
- Expired / replayed quotes cannot be charged.
- Refund cannot exceed captured amount; duplicate refunds fail.
- One-time rewards, coupons, referrals and trials stay one-time.
- Workflow steps cannot be skipped or applied out of order.
- Booking/demand systems should not let unauthenticated or unpaid “starts” move production prices.

Prove the durable ledger/state change, not the HTTP code.

## Session and OAuth

Map issuer → client → redirect → token → account link. High-signal checks: exact `redirect_uri`, `state` / PKCE binding, `response_type` switches, token substitution, account linking, refresh reuse, logout/revocation, MFA skip, password-reset that leaves sessions alive. Frans Rosén’s “dirty dancing” class: break the OAuth happy path (bad `state`, `response_type=token`, odd redirect) and look for code/token reflection on error pages, third-party scripts, referrers and `postMessage`.

## Race and replay

Concurrent 200s are not a bug. The finding is a forbidden **final state** on an owned fixture (two credits, two shipments, double refund). `python3 tools/race_run.py` caps workers at 12 and repeats at 20. Inspect the fixture after the burst.

## JavaScript recon

Hidden `/admin`, `/internal`, `/export`, old `/v1` next to `/v2`, source maps, and historical bundles whose frontend was removed while the backend still answers. Extract locally, then hit only in-scope hosts. Secret *values* never land in git; `ingest_surface.py` records kind + line only.

## SSRF and callbacks

Webhooks, PDF/image fetchers, link unfurls, import-from-URL, SSO metadata, avatar URLs. Point them at researcher-owned listeners. Compare DNS lookups and status. Do not paste internal response bodies into the repo.

## XSS / SSTI / cache (when the product has HTML)

Chackal: plant a *harmless* marker, then follow that object through every view (profile, export, email, chat, admin moderation, delete confirmation). supr4s: identify the template engine first, then escalate CSTI→ATO or SSTI→RCE with silent payloads. Cache work needs a cache-buster so you do not poison other users.

## AI / agentic products

Treat tools as APIs. Indirect prompt injection lives in data the agent reads (tickets, docs, emails, URLs). Prove a tool call or data exfil on a self-owned tenant.

## Structured engine

The playbook is the method. `tools/bbctl.py` stores the model, hypotheses, reviews, chains, and confirmation gate so Grok and Codex resume the same work. See `docs/RESEARCH_ENGINE.md`.

HTTP desync, cache poisoning, and source-assisted variant hunting are Layer 3 techniques (`TECH-HTTP-DESYNC`, `TECH-CACHE-KEY`) plus `$source-assisted-hunter`. They are unverified until reproduced on a lab or in-scope target.

## Non-functional competition sweep

Freeze the NFR oracles before opening the target. For keyboard traversal, record
the browser's actual initial `activeElement` before the first Tab; autofocus is
part of the sequence. Validate computed/native semantics (associated labels,
button text, roles, and the accessibility tree), not the presence of `aria-*`
attributes alone. Independently confirm that every planned control is selected:
a passing assertion over the wrong selector is unsupported coverage. Preserve
harness failures separately from product failures, and do not turn local timing
samples into a performance defect without an SLA or controlled baseline.
Synthetic fixtures are test inputs too: keep their size, format, encoding, and
state within the target's valid boundary, then retain any invalid-fixture run as
harness evidence rather than misclassifying it as a product failure.

## Reporting

Triagers pay for: reachable entry, broken invariant, one-variable PoC, persisted effect, realistic impact, root cause, fix. They bounce: status-code-only, out of scope, intended public data, duplicates of the known-issues panel, unredacted customer data.

## Sources (method, not copy-paste exploits)

- [Xel / Chackal / Drak3hft7 on IDOR, stored XSS, info disclosure (YesWeHack, 2026)](https://www.yeswehack.com/learn-bug-bounty/idor-stored-xss-information-disclosure)
- [Kto94 / supr4s / codejump on business logic, SSTI, cache (YesWeHack, 2025)](https://www.yeswehack.com/learn-bug-bounty/ssti-cache-poisoning-logic-vulnerabilities)
- [Rhynorater on LLM hunting + validator agents (YesWeHack, 2026)](https://www.yeswehack.com/community/llms-bug-bounty-interview-rhynorater)
- [Frans Rosén, Dirty dancing in OAuth (Detectify, 2022)](https://labs.detectify.com/writeups/account-hijacking-using-dirty-dancing-in-sign-in-oauth-flows/)
- Jason Haddix, *The Bug Hunter’s Methodology — Application Analysis*
- PortSwigger Web Security Academy: access control, OAuth, race, cache, SSRF, GraphQL
