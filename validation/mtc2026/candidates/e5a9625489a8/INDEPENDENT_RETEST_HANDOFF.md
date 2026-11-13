# PR #21 independent retest handoff

Implementation SHA: `e5a9625489a8b35f43998512577da1e9d053999d`

Candidate digest: `92e5acbfdb46ae3f6a89f18526e6f65e574469104e0c0bca74aceee2e7e482e7`

Base main: `14bdcbfcb6965f70f75dd4bd79c01e6c13fc6bf3`

## Verify provenance

1. Clone the repository into a disposable full clone outside canonical
   worktrees.
2. Check out the implementation SHA above.
3. Verify the manifest at
   `validation/mtc2026/candidates/e5a9625489a8/manifest.json` from the PR head.
4. Recalculate every artifact hash. In particular, the frozen retest catalog
   must hash to
   `49acfc7d24e8d313c08d0ce75b44ee1036d69fabbac2cd90ba2cca83b29d152b`.
5. Confirm all post-candidate changes are restricted to documentation and
   `validation/` records.

## Retest the Critical paths

Run with Python 3.11 and `PYTHONPATH=<clone>/tools`:

```text
python3.11 -m unittest tests.test_multi_model_validation -v
python3.11 -m unittest tests.test_competition_mode -v
python3.11 -m unittest discover -s tests -v
```

Adversarially verify:

- unrelated or missing evidence cannot resolve a Critical finding;
- empty `case_ids` cannot reconcile a failed execution;
- BLOCKED, INCONCLUSIVE or PASS cannot become VERIFIED PASS via defect
  reclassification;
- structured, scalar, empty, null or malformed Critical records remain
  blocking;
- catalog mutation, missing catalog, duplicate catalog row and catalog symlink
  fail the catalog-binding gate;
- locally authored reviewer receipts cannot produce automatic GO.

## Current evidence and verdict

- Claude exact-SHA static review: PASS transport, no new Critical, all six
  assessed FIXED; local recommendation NO-GO because external identity remains
  mandatory.
- Claude-selected host retest: PASS; MMV 24 tests and full 266 tests, clean
  tree.
- Builder verification: focused 61 tests PASS; full 266 tests PASS, 6 skipped.
- DeepSeek: BLOCKED because the authorized macOS Keychain credential is
  unavailable; no alternate credential path was used.
- New real competition execution: not run and not claimed. The gate remains
  PENDING instead of reusing an old candidate's evidence.
- Final automated acceptance: NO-GO / DO NOT MERGE.

Do not reuse receipts from `7635f3e` or `729b6b2`; both are historical NO-GO
candidates bound to different implementation SHAs and digests.
