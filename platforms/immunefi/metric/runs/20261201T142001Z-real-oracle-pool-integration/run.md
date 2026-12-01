# Real oracle → anchored provider → pool integration

- **Status:** disproved for the tested unauthorized-namespace and stale-feed variants; no finding.
- **Actor:** a feed creator, an unrelated unprivileged wallet, and a self-owned pool swapper.
- **Invariant:** a wallet's own compressed-oracle push cannot change another creator's pool price; an expired single or synthetic reference cannot move trader balances.
- **Prerequisites:** disposable `Metricxyz/pool-contracts` clone at `ddf8ae0cdb2ad0041c3ff3aebc200cf488d5b0d3`; `Metricxyz/oracle-contracts` clone at `7525bbd6b536bcd0c283de18af256fe54d629456`; Foundry; source in `../../poc/BBMetricRealOracleIntegration.t.sol`.
- **Baseline:** creator pushes a synthetic price of 10 into slot 1, position 0; an actual `AnchoredPriceProvider` is bound to that feed and an actual `MetricOmmPool`.
- **One modification A:** unprivileged wallet pushes a different price through the same oracle's fallback, without delegation. Pool bid and ask remain identical to baseline; a subsequent swap transfers the amounts reflected in returned deltas.
- **One modification B:** in an independent test, advance time one hour plus one second without a feed update. The attempted swap reverts and both trader balances remain unchanged.
- **One modification C:** with a separate synthetic provider, refresh only its base feed after one hour plus one second while the quote feed remains stale. A fresh two-leg swap succeeds first; the stale-quote-leg swap reverts and preserves both balances.
- **Observed:** targeted Foundry suite passed 3/3, no compiler errors. Warnings concern transient storage and test-contract initcode size; this is a local test contract.
- **Replay:** clone both repositories at the above commits, symlink `pool-contracts/lib/metric-oracle` to the oracle clone, add `metric-oracle/=lib/metric-oracle/` to pool `remappings.txt`, copy the saved test into pool `test/`, then run `forge test --match-path test/BBMetricRealOracleIntegration.t.sol -vv` from the pool clone.
- **Limit:** this verifies current public source in a local EVM, not equivalence with every deployed bytecode or every supported chain. No live chain was contacted.
