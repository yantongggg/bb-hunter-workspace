# Cross-oracle signed price update replay

Status: disproved for this variant; no finding.

- Actor: a caller who sees a valid signed compressed-feed update for oracle A but does not control the feed creator key.
- Invariant: a signature for oracle A cannot update the same creator's feed on oracle B.
- Prerequisites: two local `CompressedOracleV1` instances, synthetic creator key, same chain and slot word.
- Baseline: a valid signed update on A succeeds and persists a nonzero price.
- One modification: submit the identical signed bytes and slot word to B.
- Expected: B rejects the update and its feed price remains zero.
- Observed: the cross-instance call reverted and B's price remained zero; A's baseline price persisted. This is not a bypass.

Source revision: `Metricxyz/oracle-contracts` commit `7525bbd6b536bcd0c283de18af256fe54d629456`. Test patch: `../../poc/cross-oracle-replay-test.patch`.

Replay on a disposable clone:

```sh
git clone --recurse-submodules https://github.com/Metricxyz/oracle-contracts.git /tmp/bb-metric-oracle
cd /tmp/bb-metric-oracle
git checkout 7525bbd6b536bcd0c283de18af256fe54d629456
git apply '/Users/a00156501/Documents/ChatGPT/bb 2/platforms/immunefi/metric/poc/cross-oracle-replay-test.patch'
forge test --match-test testUpdateBySignatureHappyPath -vv
forge test --match-test testBBCrossOracleSignatureReplayCannotWriteFeed -vv
```

Both targeted tests passed on 2026-12-01 UTC (1 passed, 0 failed each). The signature is bound to the oracle address in the hash, so this experiment found the intended protection. No production state was touched.
