# Router two-hop callback token binding

- **Status:** disproved for this exact-output wrong-first-token variant; no finding.
- **Actor:** a self-owned trader calling the router.
- **Invariant:** a path that names a token other than the first pool's actual input token cannot settle output or move funds.
- **Prerequisites:** disposable `Metricxyz/periphery-contracts` clone at `5ceaec32a4a8ceb5fe1411ec1bc5d5f9aef32647`, recursive submodules, Foundry, saved test `../../poc/BBMetricRouterCallback.t.sol` copied into `test/`.
- **Baseline:** two registered pools route WETH → token1 → token2 for exact output of 1,000 token2 units. The trader spends the returned WETH input; recipient gains 1,000 token2.
- **One modification:** change only `tokens[0]` from WETH to token2, retaining the same pools, amount, direction, recipient and deadline.
- **Expected:** callback cannot pay the pool's actual WETH input using token2; transaction reverts atomically.
- **Observed:** targeted test passed 1/1. The modified call reverted; trader WETH and recipient token2 balances remained at the post-baseline values.
- **Replay:** `forge test --match-path test/BBMetricRouterCallback.t.sol -vv` in the disposable clone after copying the test.
- **Limit:** local public source with test tokens and pools; deployed-bytecode equivalence is unverified. No live chain was contacted.
