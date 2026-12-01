# Locally verified Pyth update with one changed byte

Status: disproved for this variant; no finding.

- Actor: an unprivileged caller supplying a Pyth Lazer update to the local Metric `PythOracle` fixture.
- Invariant: changing signed update bytes must not alter the stored feed price.
- Prerequisites: local Pyth Lazer verifier with a synthetic trusted test signer, a local `PythOracle`, and a previously stored synthetic feed at price 20.
- Baseline: a valid newer signed payload for price 30 updates the feed to 30.
- One modification: flip the final byte of that same calldata after signing; restore the snapshot so it starts from the same price-20 state.
- Expected: verification fails and the price stays 20.
- Observed: the tampered call failed and the stored price stayed 20. No signature bypass or pool-level financial impact was demonstrated.

Source revision: `Metricxyz/oracle-contracts` commit `7525bbd6b536bcd0c283de18af256fe54d629456`. Test patch: `../../poc/pyth-signed-price-tamper-test.patch`.

Replay in a disposable clone at that commit with its submodules initialized: apply the patch, then run `forge test --match-test testBBTamperedSignedPriceUpdateCannotChangeFeed -vv`. Observed 1 pass, 0 failures on 2026-12-01 UTC. All addresses, keys, prices, and timestamps were synthetic local fixtures; no public chain transaction was sent.
