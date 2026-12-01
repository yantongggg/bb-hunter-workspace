# CoinDesk Data — Data API research

**Status:** Official brief checked; architecture mapped from public docs; no vulnerability confirmed. **Deferred 2026-12-01:** the vendor retired its free API tier in May 2026, leaving no practical self-owned data fixture without a subscription. Keep this research as a candidate record, not an active sprint. See [target selection](../../../docs/TARGET_SELECTION.md) and [official scope snapshot](policy/official-brief-20261201.md).

## Architecture, with provenance

The [official Data API introduction](https://developers.coindesk.com/documentation/data-api/) describes `data-api.coindesk.com` as the supported REST API and CryptoCompare Min API as deprecated. Data flows from source exchanges through ingestion/normalization to market, instrument, trade, order-book, OHLCV, index and reference-rate products; this is a **product-level model** from public documentation, not an internal service diagram. The [official OpenAPI page](https://developers.coindesk.com/documentation/data-api/info_v1_openapi) advertises a full API specification. API keys identify entitlements; some endpoints may permit anonymous access. Documentation says deprecated endpoints can later require keys. Backend service layout, tenant model and actual deployed routes remain unobserved.

Trust boundaries to verify: anonymous vs keyed data; one key's entitlement vs another's; ordinary key vs administrative operations; current vs deprecated API versions. Prior known IDOR means generic ID swapping is duplicate-prone. Prioritize a distinct invariant only after observing an owned resource and confirming a persisted disclosure or state effect.

## First three research paths

| Path | Actor / prerequisite | Baseline and one delta | Expected invariant | Status |
| --- | --- | --- | --- | --- |
| Key entitlement | Own basic API key; documented tiered route | Baseline allowed route, then a route documented as outside the key's entitlement | Server checks entitlement on every route/version | Hypothesis; no key or route observed |
| Account-scoped API object | Two self-owned keys/accounts if account API resources exist | Own object read, then other owned object ID under same method | Other account's private object stays inaccessible | Hypothesis; may overlap known IDOR |
| Deprecated route parity | One owned key; official current/deprecated route pair | Same operation through current then deprecated version | Key and authorization semantics remain equivalent | Hypothesis; pair not yet mapped |

The API may be data-only and offer no user-owned objects or mutations. If so, discard the second path and pivot to entitlement/version boundaries. Do not infer a vulnerability from public data or an HTTP code alone.

## CVE and source checkpoint

Public searches on 2026-12-01 for `CoinDesk Data`, `CryptoCompare`, `data-api` and CVE did not identify a credible vendor-specific CVE applicable to this API. This is a search result, not proof that no CVE exists. Recheck against any confirmed component/version before attempting an N-day variant. The supported API, deprecated Min API and [May 2026 free-tier retirement](https://data.coindesk.com/blogs/changes-to-coindesk-data-indices-api-free-tier-access) are more concrete architecture/version leads than an unverified CVE match.

## Next experiment

Resume only if a program-compliant subscription or vendor-provided research access is available. Until then, use the selection rubric to find a newer, lower-competition API with a free self-owned fixture.
