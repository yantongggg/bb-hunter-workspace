# Pool swap balance and stale-feed control

- **Status:** disproved for this variant; no finding.
- **Actor:** ordinary pool swapper using synthetic local tokens.
- **Invariant:** a fresh anchored feed permits a swap with token transfers matching returned deltas; a stale feed must not transfer either token.
- **Prerequisites:** Metric pool-contracts commit `ddf8ae0cdb2ad0041c3ff3aebc200cf488d5b0d3`, Foundry, the repository's `FaithfulAnchorOracle` and `FaithfulAnchoredPriceProvider` mocks, and the patch in `../../poc/pool-fresh-stale-balance-test.patch`.
- **Baseline:** a feed at price 10 with 50 bps spread and current timestamp; exact-input swap of 100,000 token1 units for token0.
- **One modification:** advance time beyond the provider's one-hour freshness limit without updating the feed, then repeat the same swap.
- **Expected:** first swap updates both balances according to `amount0/amount1`; second swap reverts and preserves both balances.
- **Observed:** all assertions passed. Targeted test `test_bb_freshSwapTransfersAndStaleSwapPreservesBalances` passed 1/1. Existing `MetricOmmPool.anchorE2E.t.sol` tests passed 4/4.
- **Replay:** apply the patch to a disposable clone at the commit above, then run `forge test --match-test test_bb_freshSwapTransfersAndStaleSwapPreservesBalances -vv`.
- **Limit:** the provider and oracle in this fixture are repository mocks, so this does not prove behavior of the deployed integration. No live chain was contacted.
