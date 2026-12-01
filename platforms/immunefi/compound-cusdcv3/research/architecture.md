# cUSDCv3 mainnet architecture, 2026-12-01

## Deployment identity

- Official Immunefi scope lists the cUSDCv3 proxy `0xc3d688B66703497DAA19211EEdff47f25384cdc3` and extension `0x285617313887d43256F852cAE0Ee4de4b68D45B0`. Source: https://immunefi.com/bug-bounty/compoundfinance/scope/ .
- Read-only EIP-1967 implementation slot query on Ethereum mainnet, 2026-12-01: `0x0B07565A8ef48170e15918b251EbD95109B23255`. Public RPC: `https://ethereum-rpc.publicnode.com`; slot `0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc`.
- Sourcify API reports `exact_match` runtime and creation for that implementation, verified 2026-11-07: https://sourcify.dev/server/v2/contract/1/0x0b07565a8ef48170e15918b251ebd95109b23255 . Contract name: `CometWithExtendedAssetList`, compiler 0.8.15. Comparing its 11 verified source files against official Comet commit `f766f51583c23acc33b2a7824654ef2029a96804`: all files match byte-for-byte except the main source and two moved interfaces, where the only differences are import paths. Verified source response is cached outside this workspace at `/tmp/bb-compound-verified-source.json`.
- Current live immutable getters: base token USDC `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48`, `numAssets=13`, `baseBorrowMin=100000000` (100 USDC), `targetReserves=20000000000000` (20m USDC), extension delegate `0xA70a0227028aD005F4Fc9376a82cd1462e3AAedC`, governor `0x6d903f6003cca6255D85CcA4D3B5E5146dC33925`.
- Read-only `getAssetInfo(0..12)` on the proxy shows 13 assets: COMP, WBTC, WETH, UNI, LINK, wstETH, cbBTC, tBTC, weETH, deUSD, sdeUSD, rsETH and USDe. tBTC, deUSD, sdeUSD, rsETH and USDe currently have `borrowCollateralFactor=0`. deUSD and sdeUSD have `liquidateCollateralFactor=0.0001`. These are configuration facts, not findings. The repo's `deployments/mainnet/usdc/configuration.json` contains only five older assets and different reserve parameters, so it is not a substitute for current chain reads.
- The active extension delegate differs from the older extension address listed on Immunefi. Keep direct testing narrowed to the listed proxy. Delegated execution through the proxy remains part of the proxy behavior. Confirm scope with the program before any direct testing of the active extension address.
- Sourcify reports an exact runtime match for the active extension delegate `0xA70a…AAedC` as `CometExtAssetList`. Its `CometExt.sol`, `CometExtAssetList.sol`, and `CometExtInterface.sol` match the official clone byte-for-byte. This comparison is source identity evidence, not proof of a bug.

## Fund and trust paths

1. User or delegated operator invokes proxy. `supplyFrom`, `transferFrom`, `transferAssetFrom`, `withdrawFrom` check `hasPermission(owner, operator)`; ERC-20 style `approve` grants full Comet account management, including collateral, by design.
2. Supply base pulls tokens, accrues global indices, and changes user principal plus aggregate supply/borrow principal. Supply collateral pulls tokens, enforces asset cap, and updates per-user balance and asset bitset.
3. Base withdrawal or transfer can create a borrow. After principal updates, negative balances must meet `baseBorrowMin` and `isBorrowCollateralized`. Collateral withdrawal or transfer checks the same borrow collateralization condition after asset balance updates. Reverts roll state back.
4. `absorb` is public and liquidates accounts below the liquidation threshold; it moves their collateral onto reserves and offsets debt, but does not transfer collateral to its caller. `buyCollateral` later sells reserves for base tokens at a discounted oracle quote.
5. Oracle reads use configured `IPriceFeed.latestRoundData` and require only positive price in this deployed source. The public stale-answer issue is already disclosed; the bounty excludes incorrect third-party oracle data assumptions. Do not recast it as a new finding.
6. The proxy's fallback delegates auxiliary methods to the immutable extension delegate. `allowBySig` uses name, version, chain ID, verifying proxy address, nonce, expiry and ECDSA validation.

## Experiment status

- H-001 disproved in local fixture: a manager without owner approval cannot use `withdrawFrom` or `transferAssetFrom` to move owner assets. Actor balances and debt remain unchanged.
- H-002 disproved in local fixture: a collateral withdrawal that breaches the borrow factor reverts atomically after a valid smaller withdrawal baseline. Debt and custody remain unchanged.
- H-003 disproved in local fixture: after liquidation on a self-controlled feed, buying collateral with `minAmount` one unit above quote reverts without custody changes; buying at quote transfers exactly the paid base and quoted collateral. This does not rely on controlling a production oracle.
- H-004 local design-edge lead: after an unrealistic 30-year no-accrual warp, a collateral withdrawal uses the stored borrow index and can leave a borrower liquidatable once interest is accrued. The same withdrawal after explicit accrual reverts. This behavior is documented in source; no plausible mainnet timing or qualifying loss has been shown. See `runs/20261201T172732Z-stale-index-local/run.md`.

Reproducible test and result: `poc/BBCometBoundary.t.sol` and `runs/20261201T143823Z-comet-boundary/run.md`. The fixture models one collateral asset and does not prove behavior for every mainnet asset or oracle adapter.

## Next pivots

- Check the 13-asset live configuration for unusual decimals, wrappers, and feed composition before constructing further local fixtures.
- Inspect upgrade and extension delegation boundaries for source/version mismatch; do not assume governance key access.
- Read the latest public audits/issues before treating a pattern as novel.
- Certora's [2026 Comet Service Patch assessment](https://certora.cdn.prismic.io/certora/o_tSg8jfh3YhErQ7_Woof-CometPRs-FinalReport.pdf) covers a fork patch rather than the exact current deployed source; its utilization, deactivation, pause and discounted-collateral issues are public and should be excluded from novel-finding claims.

All are hypotheses, not findings. Use the deployed implementation's source and realistic cUSDCv3 configuration before treating any result as in-scope impact.
