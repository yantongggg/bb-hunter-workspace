# Metric research architecture · 2026-12-01

## Scoped code path

`Pyth Lazer / Chainlink Data Streams signed report` or a `CompressedOracle` creator-namespace push → oracle's stored price/spread/timestamp → `AnchoredPriceProvider.getQuote()` → pool's `swap()` price validation and bin math → token transfer and callback → router / trader balances. The factory controls pool registration, fee caps, admin roles and price-provider changes; periphery supplies multi-hop routing, external swap and optional extensions.

## Trust boundaries

1. **Price ingestion:** Pyth and Chainlink rely on their verifiers; compressed feeds rely on creator namespace, delegated pushers or creator signatures. Ordinary callers may submit data but should not change a foreign feed.
2. **Quote:** the anchored provider checks per-leg freshness, spread saturation and price guards, then returns bid/ask/reference. A custom quote source may widen the band by design; owner-controlled configuration is outside this attacker's authority.
3. **Swap and custody:** the pool calls the provider during swap, checks `0 < bid < ask` with reference in range, performs bin math, transfers output, and checks that the callback increased the expected input-token balance.
4. **Router:** the router requires a factory-registered pool and tracks the expected callback pool in transient storage. Multi-hop paths and user-supplied tokens can be tested against final balances; a success status alone is insufficient.

## Public vulnerability context

Search on 2026-12-01 for Metric OMM, Pyth Lazer, Chainlink Data Streams verifier and OpenZeppelin transient reentrancy advisories found no directly applicable public Metric CVE. This is a search result, not proof that none exists. The [Metric known-issue register](https://github.com/Metricxyz/Known_issues) and linked audits exclude already-disclosed root causes, including pending fixes in core swap math, the liquidity adder and ScheduledMultiplier. The [official scope](https://immunefi.com/bug-bounty/metric/scope/) requires a runnable local PoC and a currently deployed affected implementation.

## Ranked next experiments

1. **Router multi-hop callback settlement:** wrong first token tested; call reverted atomically and balances stayed unchanged. This variant is disproved. A different route geometry would need its own hypothesis.
2. **Oracle freshness across both synthetic legs:** tested in the real-source local integration; the quote leg expired while the base leg was refreshed, and the swap reverted without balance movement. Disproved for this variant.
3. **Factory price-provider timelock:** tested in `runs/20261201T173001Z-price-provider-access/run.md`; unrelated proposal/execution and early admin execution reverted with unchanged provider, while the admin executed at the deadline. Disproved for this local fixture. Pivot to an untested in-scope route rather than replay these guards.

Status: hypotheses only until dynamic tests show a forbidden final state. Do not infer a finding from the source map.
