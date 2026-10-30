# Research Partners acceptance — NO-GO

Implementation is a Draft stacked on PR #7; no merge, real-target test, finding confirmation or scheduled-task update was performed.

## Provenance

- Main inspected: `ee2f7f42c4c336b23dabbf0b45abfb45a0c07079`.
- PR #7 inspected/reused: `50db11ddf67295272f5d53bdbda5a6eff006f008` (unmerged).
- Development: independent `/tmp/bb-hunter-research-partners`; no linked worktree. Mounted unrelated repo was not edited.
- Full-suite clones are independent and disposable. Generated tracked fixtures stay there.
- Teaching RC content came from parent xixi; serialization is explicitly attributed. It is public research, not a held-out answer or vendor reproduction.

## Phase acceptance

| Phase | Result | Evidence / remaining gate |
| --- | --- | --- |
| 1 Foundation | PASS, local contract | Three schemas, immutable ID+version, review hash binding, canonical inbox, lossless legacy compatibility; no old candidates found in inspected main. |
| 2 xixi to Agent | IMPLEMENTED; autonomous acceptance BLOCKED | Real runner/session hooks and explicit model-output adoption interface; tests pass. Actual Codex model could not start, so no model consideration/adoption claim. |
| 3 Agent to xixi | IMPLEMENTED, local execution verified | Automatic FB/RQ from real localhost runs, run hashes, scoped hypothesis IDs, outcome distinctions and usage. 8 original feedback hashes checked. |
| 4 End-to-end + evaluation | NO-GO | Real HTTP smoke works; model comparison blocked. Real external xixi follow-up still pending. No benefit claim. |
| 5 Continuous partnership | IMPLEMENTED interface; external integration PENDING | Gap-driven RQ, linked follow-up RC, consumer ack, version updates and existing-KB bridge. No running remote xixi scheduler/agent subscription demonstrated. Exact migration text supplied. |

## Tests

- `python3 -m unittest discover -s /tmp/bb-hunter-partners-final-regression/tests -v`: 184 tests, 7 skipped, PASS in 30.146 seconds at `27855ec`.
- Subsequent KB isolation/reuse fix `8e1c3b3`: focused collaboration suite 7 tests PASS. Full CI for final head is checked separately.
- PR7 applicability regressions: 14 PASS.
- `git diff --check pr7-review`: PASS.
- Protected implementation files unchanged: `tools/libbb.py`, evidence, report, scope, generic_validation and experiment modules.
- Legacy suite mutated only disposable clone fixtures. No generated canonical target data was committed.

## Actual local HTTP evidence

Existing deterministic Planner, same executor and independent validator; this is regression evidence, not model/xixi uplift.

| Fixture | Precision among up to 5 submissions | Root causes | False confirmations | HTTP | Model calls | Tokens | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| vulnerable | 1.0 (n=1) | 1 | 0 | 12 | 0 | 0 | 0.125 |
| secure | None (n=0) | 0 | 0 | 6 | 0 | 0 | 0.055 |

`null` precision means no submissions; it is not zero precision.

## Attempted model comparison — not an accepted benchmark

| Arm | Fixture | Status | HTTP | CLI invocation attempts | Successful model responses | Tokens | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raw | vulnerable | BLOCKED | 2 | 1 | 0 | unknown | 0.081 |
| raw | secure | BLOCKED | 2 | 1 | 0 | unknown | 0.066 |
| current | vulnerable | BLOCKED | 2 | 1 | 0 | unknown | 0.071 |
| current | secure | BLOCKED | 2 | 1 | 0 | unknown | 0.069 |
| xixi | vulnerable | BLOCKED | 2 | 1 | 0 | unknown | 0.057 |
| xixi | secure | BLOCKED | 2 | 1 | 0 | unknown | 0.069 |

All comparative precision, root-cause and false-confirmation metrics are unmeasured (`null`), not measured zeros.
Exact blocker: existing Codex CLI exits 1 with `failed to initialize in-process app-server client: Read-only file system (os error 30)`. Existing login reports ChatGPT, but readiness is not successful model execution. No credentials were created, copied or reconfigured. This is an observed runtime failure, not an auto-review denial.

The current arm disables collaboration on the stacked implementation; it is not a separately frozen main checkout. Raw is a context ablation. Fixture source hashes match across arms but opaque IDs are randomized, and equal hard HTTP/model/token/time caps are not yet enforced. A proper frozen held-out comparison remains required even after the runtime is repaired. No claim of zero-shot generalization or measured improvement is supported.

## Reproduction

```sh
python3 -m pip install -r requirements-collaboration.txt
python3 -m unittest discover -s tests -p test_collaboration.py -v
python3 tools/eval_research_partners.py --candidate artifacts/research-partners/xixi-supplied-rc.json --output /tmp/new-smoke-evidence --mode smoke
python3 tools/eval_research_partners.py --candidate artifacts/research-partners/xixi-supplied-rc.json --output /tmp/new-comparison-evidence --mode comparison
```

Run full legacy suite only in a new independent disposable clone. Keep output directories fresh.

## Handoff and external steps

- Latest BLOCKED FB: `FB-EA7510CC86F94DB5831CB763DCE71B91@1`; RQ: `RQ-4A66B2BB63C233DA0C534B5A@1`.
- Bundle root: `artifacts/research-partners/comparison-v2/xixi-vulnerable/`. The root preserves original relative evidence paths and hashes.
- Parent xixi must provide genuine linked follow-up RC; validate, ingest and review it in that bundle. Fixture-generated responses do not count.
- Restore supported managed Codex runtime initialization without changing/copying credentials, then repeat model-backed acceptance.
- Freeze independent Raw/current/xixi baselines, targets and equal hard budgets before measuring benefit. Keep adverse/no-uplift results.
- Apply the exact existing-task prompt changes in `docs/XIXI_TASK_MIGRATION.md` only after branch/interface acceptance; preserve task IDs and schedules.
- Combined commit-status API returned integration 403; Actions workflow-run API remains available. Do not treat inaccessible combined status as green.

Earlier `smoke/` and `comparison/` bundles are preserved development evidence. `*-v2/` bundles supersede their audit event format and are authoritative for current acceptance. The first run runtime disposition lacked the explicit actor field; it never proved model consideration.
