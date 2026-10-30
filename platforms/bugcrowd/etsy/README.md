# Etsy Bugcrowd Research Workspace

## Program snapshot

- Source: <https://bugcrowd.com/engagements/etsy>
- Captured: 2026-10-29 (Asia/Kuala_Lumpur)
- Researcher email required by the program: `cici@bugcrowdninja.com`
- Engagement: in progress; production environment; partial safe harbor; scope rating 4/4
- Disclosure: prohibited without Etsy authorization

### Tier 1 targets

- `https://www.etsy.com`
- Etsy API, documented at <https://developers.etsy.com/documentation>
- Etsy Android and iPhone applications
- `https://etsypayments.com`

### Other in-scope surfaces

- `*.etsy.com` is in scope at a lower reward tier.
- Third-party-backed properties such as `blog.etsy.com`, `careers.etsy.com`,
  `help.etsy.com`, and `community.etsy.com` are limited to Etsy-controlled
  misconfiguration findings.

### Explicit exclusions and constraints

- `icht.etsysecure.com` and any unlisted property are out of scope.
- Only accounts, shops, listings, messages, and other resources owned or
  controlled by the researcher may be tested.
- Do not access, extract, modify, or message real customers or their data.
- Do not perform denial of service, spam, mass distribution, or support-channel
  testing.
- Avoid excessive account creation and site-wide automated scanning.
- Only narrowly targeted automation is permitted.
- Do not run automated scanners against `etsypayments.com`.
- Conversation tests must stay between dedicated researcher-controlled accounts.
- Payment tests require a researcher-owned seller and buyer, a $1 listing, and a
  refund; the unreimbursed listing fee is borne by the researcher. These tests
  remain deferred until the fixture and cost are explicitly approved.

### Program-specific non-qualifying examples

- Username enumeration
- Logout CSRF
- CSRF demonstrations that merely contain a nonce
- Non-XSS content injection
- Missing cookie flags on non-sensitive cookies
- Issues limited to outdated browsers

### Reward snapshot

- Tier 1: P1 $5,000-$10,000; P2 $1,000-$5,000; P3 $300-$800; P4 $100-$200
- The brief highlights unauthenticated account/PII access and Developer API
  vulnerabilities as areas of interest.

## Current safety boundary

- No passwords, API keys, OAuth tokens, cookies, or other credentials are stored
  in this workspace.
- No target attack traffic has been sent in this session.
- Public documentation and the public OpenAPI description may be processed
  mechanically before test identities exist.
- Authorization testing requires two distinct, self-owned identities and
  resources created by those identities. No identifier belonging to another
  customer may be guessed or tested.
- The Bugcrowd account password must not be reused for Etsy fixtures.

## Actor and resource model

- Anonymous visitor
- Buyer A / Buyer B (self-owned)
- Seller A / Seller B (self-owned, only if seller verification is completed)
- Developer application / OAuth grant
- Shop, listing, listing image, inventory, receipt, transaction, message,
  address, and webhook resources

## Initial hypotheses (unconfirmed)

1. Resource identifiers accepted by shop, listing, receipt, inventory, image,
   or transaction operations may not be consistently bound to the OAuth subject
   and owning shop.
2. OAuth scope, refresh, revocation, or subject binding may differ across
   equivalent API operations.
3. Draft, inactive, deleted, or developer-mode listing transitions may expose a
   resource through a read path that should no longer reveal it.
4. Developer application or webhook lifecycle operations may accept resources
   that are not owned by the authenticated principal.
5. Similar-looking successful responses may be public-data behavior rather than
   authorization failures; every candidate requires negative and ownership
   controls before confirmation.

## Entry plan

1. Inventory the official OpenAPI operations, identifiers, scopes, and state-
   changing calls without sending target requests.
2. Establish one clean buyer/developer identity using the required research
   email and create only minimal self-owned fixtures.
3. Perform low-rate, read-only single-identity mapping.
4. Add a second distinct self-owned identity before testing cross-identity
   authorization.
5. Require independent reproduction and controls before treating any anomaly as
   a reportable candidate.
