# Metric · ongoing Immunefi bug bounty

Status: active local audit; no finding. Official scope recorded in `policy/official-scope-20261201.md` and `research/scope.json`.

The first dynamic lane targets compressed-oracle price-update authorization in the public `Metricxyz/oracle-contracts` source. All execution so far used a disposable local Foundry fixture. No production or public testnet calls were made.

| Actor | Object | Operation | State |
| --- | --- | --- | --- |
| Feed creator | Own feed on oracle A | Signed update | Tested, persisted |
| Other caller | Creator feed on oracle B | Replay A's signed update | Tested, reverted, state unchanged |
| Unprivileged pusher | Another creator's feed | Raw push without delegation | Tested in real-source local integration; foreign feed/quote unchanged |
| Pool user | Anchored provider quote | Fresh swap balances and stale-feed halt | Tested in pool repository mock fixture; no bypass |
| Pool user | Actual oracle and provider | Swap after feed expiry | Tested in real-source local integration; revert and balances unchanged |
| Pool user | Router path | Wrong first token in two-hop exact output | Tested in local real-source fixture; atomic revert, balances unchanged |
| Pool user | Synthetic quote leg | Age only quote feed | Tested in real-source integration; swap reverted, balances unchanged |
| Unrelated wallet | Factory price-provider change | Propose and execute | Tested in local real-source fixture; both denied, pointer unchanged |

First run: `runs/20261201T140429Z-cross-oracle-signature-replay/run.md`. Next experiment should exercise a price update through the consumer pool with a local fixture and an independent band or freshness assertion, then compare the final token balances.

Second run: `runs/20261201T141016Z-pyth-signed-price-tamper/run.md`. A valid newer locally signed Pyth payload updated the feed to a synthetic price of 30; the same payload with one byte changed reverted and left the previous price at 20. This variant is disproved; it is not a signature bypass.

Third run: `runs/20261201T141401Z-pool-fresh-stale-balance/run.md`. The real pool swap path transferred the amounts reported by its deltas with a fresh synthetic feed. After feed expiry, the repeated swap reverted with both balances unchanged. The test uses repository oracle/provider mocks; it is not a deployed-integration proof. The repository documents tiny-amount price-limit rounding in `docs/SwapMath.md`, so that behavior is not a new bounty lead.

Fourth run: `runs/20261201T142001Z-real-oracle-pool-integration/run.md`. Actual `CompressedOracleV1`, `AnchoredPriceProvider`, and `MetricOmmPool` source in one local Foundry test: unrelated wallet's raw push did not change the creator's pool quote; single-feed staleness and stale synthetic quote leg blocked swap with balances unchanged. All three tests passed. The architecture and next ranked pivots are in `research/architecture.md`; H-001 and this freshness variant are disproved.

Fifth run: `runs/20261201T142504Z-router-callback-token/run.md`. A valid two-hop exact-output swap paid WETH and delivered token2; changing only the first token label caused an atomic revert with no additional balance movement. This variant is disproved.

Sixth run: `runs/20261201T173001Z-price-provider-access/run.md`. An unrelated wallet could neither propose nor execute a valid provider change; the admin could not execute before the one-day timelock, and could execute at the deadline. Provider and pending pointers were checked after each step. This tested bypass is disproved; no finding.
