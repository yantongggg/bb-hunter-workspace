# Factory price-provider role and timelock local check

Run UTC: 2026-12-01T17:30:01Z (2026-12-02 Asia/Kuala_Lumpur). Status: **disproved for the tested bypass**; no finding or report.

## Scope and fixture

The [official Metric scope](https://immunefi.com/bug-bounty/metric/scope/) lists pool contracts and bypassing the price-provider timelock as a High impact. It prohibits mainnet/testnet testing. This run used only the disposable `/tmp/bb-metric-pool` clone and the repository's local Foundry fixture. No public deployment was called.

Actor A: the configured pool admin. Actor B: an unrelated wallet. Object: one synthetic mutable-price-provider pool with a one-day timelock and two local `MockOracle` providers. Invariant: B cannot propose or execute the provider change; A cannot execute before the deadline. Prerequisites: registered pool, valid replacement provider, no existing pending update. Baseline: the pool's mutable provider pointer equals the original provider and the factory's pending pointer is zero.

## One-variable comparisons and observed state

1. B calls `proposePoolPriceProvider` for the valid replacement. Expected denial and unchanged pointer. Observed `NotPoolAdmin`; pending and active pointers unchanged.
2. A proposes the same replacement. Expected valid baseline. Observed pending pointer and execution deadline set.
3. B calls `executePoolPriceProviderUpdate` before and after the deadline, changing only the caller from A's authorized path. Both calls revert `NotPoolAdmin`, and the active pointer remains original.
4. A executes before the deadline. Expected timelock denial. Observed `PriceProviderTimelockNotElapsed`, with pending pointer intact and active pointer original.
5. A executes at the deadline. Expected successful control. Observed active pointer equals replacement, pending pointer and deadline cleared.

The upstream `test/MetricOmmPool.priceProvider.t.sol` already covered the authorized proposal and timelock behavior. This additional test covers the unrelated caller on both proposal and execution, with state checks. It does not establish safety for all factory paths or deployed versions.

## Replay

Copy `poc/BBMetricPriceProviderAccess.t.sol` to `test/BBMetricPriceProviderAccess.t.sol` in a disposable clone of `Metricxyz/pool-contracts` at commit `ddf8ae0cdb2ad0041c3ff3aebc200cf488d5b0d3`, then run:

```sh
forge test --match-path test/BBMetricPriceProviderAccess.t.sol --match-test test_unrelatedWalletCannotProposeOrExecutePriceProviderChange -vv
```

Observed: 1 passed, 0 failed. The first attempt had an overbroad custom-error selector assertion and failed because the revert included expected arguments; the assertion was corrected to compare the full error. No product behavior changed.
