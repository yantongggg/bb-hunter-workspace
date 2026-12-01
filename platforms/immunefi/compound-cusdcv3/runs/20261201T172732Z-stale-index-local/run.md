# Stale borrow index on collateral withdrawal — local discriminator

Time: 2026-12-01T17:27:32Z (2026-12-02 Asia/Kuala_Lumpur). Status: local behavior confirmed; bounty impact unproven. No report.

Actor: Alice, a synthetic borrower controlling her own collateral. Supplier provides synthetic USDC liquidity; no other actor or real funds are involved.

Invariant tested: withdrawing collateral should not leave the borrower's account liquidatable at the current debt when the caller has no other side effect. Prerequisites: the one-asset local Comet fixture in `poc/BBCometBoundary.t.sol`, 1 collateral at $2,000, 1,000 base debt, 80% borrow collateral factor and 85% liquidation factor.

Baseline: after a 30-year synthetic clock warp, `borrowBalanceOf(alice)` computes current debt above 1,280 base units, the borrow limit after withdrawing 0.2 collateral. Calling `accrueAccount` first makes the 0.2 withdrawal revert and leaves Alice's collateral at 1.0.

One modification: revert to the same pre-accrual snapshot and omit `accrueAccount`; Alice withdraws the same 0.2. Her collateral becomes 0.8. Accruing afterward shows `isBorrowCollateralized(alice) == false` and `isLiquidatable(alice) == true`.

Expected mechanism: `withdrawCollateral` checks against stored `baseBorrowIndex` and does not call `accrueInternal`; the read-only `borrowBalanceOf` calculates elapsed interest. Observed local behavior matches this. The deployed source explicitly documents the omission and relies on the borrow/liquidation factor gap. A 30-year period without an accrual is not a credible mainnet attack scenario for active cUSDCv3; no fund theft, protocol loss or realistic timing has been demonstrated. Treat this as a design-edge lead, not a confirmed vulnerability.

Replay in a disposable clone of official `compound-finance/comet` commit `f766f51583c23acc33b2a7824654ef2029a96804`: copy `poc/BBCometBoundary.t.sol` to `forge/test/BBCometBoundary.t.sol`; run `forge test --match-path forge/test/BBCometBoundary.t.sol --match-test testStaleBorrowIndexCollateralWithdrawalControl -vv`. Result: 1 passed, 0 failed. No mainnet transactions or public-network exploit requests.

Next discriminator: use current mainnet configuration and realistic maximum inactivity between accruals to determine whether the CF/LF gap can actually be crossed. If not, mark this lead disproved for bounty impact and pivot.

Read-only mainnet sanity check on 2026-12-02, using public RPC `eth_call` only: proxy `getUtilization()` returned approximately 82.22%; `getBorrowRate(822191264427382748)` returned `1199861393` per-second scaled by 1e18 (about 3.78% simple annual rate), and `getBorrowRate(1e18)` returned `12683923133` (about 40% simple annual rate). With this fixture's 80%/85% CF/LF ratio, stale debt must grow over 6.25% to turn a post-withdrawal account liquidatable: roughly 1.65 years at the observed utilization rate, or about 57 days even at the 100% utilization rate. These are illustrative bounds; asset-specific factors and market activity require separate validation. The very long no-accrual window further weakens bounty relevance. A `lastAccrualTime()` getter call reverted on the proxy, so no observed inactivity interval is asserted.
