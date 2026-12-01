# cUSDCv3 fund-moving boundary experiment

Run UTC: 2026-12-01T14:38:23Z. Status: three local hypotheses disproved; no finding.

## Scope and source

Official program: https://immunefi.com/bug-bounty/compoundfinance/scope/ . In-scope proxy: `0xc3d688B66703497DAA19211EEdff47f25384cdc3`.
Disposable clone: `/tmp/bb-compound-comet`, official `compound-finance/comet` commit `f766f51583c23acc33b2a7824654ef2029a96804`. Current deployed implementation `0x0B07565A8ef48170e15918b251EbD95109B23255` has Sourcify exact match; source logic matches clone with only import-path differences. Local fixture uses a one-collateral subset of the market configuration, not a production fork. No mainnet transactions were sent.

## Actors and invariant

Alice owns collateral and owes 1,000 base units. Bob is an unapproved manager and prospective collateral buyer. Supplier provides base liquidity. Invariants: Bob cannot spend Alice's account without approval; borrowing cannot leave Alice undercollateralized; failed reserve purchase cannot change custody; successful reserve purchase must exchange exactly the paid base for the quote.

## Prerequisites and one-delta tests

Fixture: standard 6-decimal base, 18-decimal collateral, positive local feeds at $1 and $2,000, 80% borrow factor, 85% liquidation factor, 100-base minimum borrow, 10,000-base protocol liquidity, Alice 1 collateral and 1,000-base debt. Exact addresses and prices are synthetic. After baseline setup:

1. Bob calls `withdrawFrom` and `transferAssetFrom` for Alice with no approval. Only the operator changes. Expected revert and unchanged Bob balance, Alice collateral/debt and Comet custody. Observed exactly that.
2. Alice first withdraws 0.1 collateral successfully. She next attempts to withdraw 0.5, which would leave borrow capacity below her debt. Only withdrawal amount changes. Expected revert and unchanged post-baseline state. Observed exactly that.
3. A controlled feed change to $1,000 makes Alice liquidatable. `absorb` moves her collateral to reserves and clears debt. Bob's `buyCollateral` with minimum output `quote + 1` reverts; the same call with minimum output `quote` succeeds. Only minimum output changes. Observed exact base debit, collateral credit and reserve decrement.

## Replay

Copy `poc/BBCometBoundary.t.sol` to `forge/test/BBCometBoundary.t.sol` in a disposable clone at the above commit with Foundry dependencies, then run:

```sh
forge test --match-path forge/test/BBCometBoundary.t.sol -vv
```

Observed: 3 passed, 0 failed. The passing negative tests refute these specific bypasses; they do not establish absence of all bugs in Comet. No report should be submitted from this run.
