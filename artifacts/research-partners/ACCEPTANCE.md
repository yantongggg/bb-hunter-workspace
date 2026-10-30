# Research Partners acceptance — NO-GO

Implementation is a Draft stacked on PR #7; no merge, real-target test or finding confirmation was performed. Parent xixi completed guarded task-prompt migration; production GitHub delivery is still blocked.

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
| 4 End-to-end + evaluation | NO-GO | Real HTTP smoke works; model comparison blocked. Genuine xixi v2 follow-up, recursive verification, acknowledgment and targeted scripted mutation controls now pass; model-autonomous acceptance does not. No benefit claim. |
| 5 Continuous partnership | IMPLEMENTED interface; external integration PENDING | Gap-driven RQ, linked follow-up RC, consumer ack, version updates and existing-KB bridge. Parent verified both existing task updates with old-writer disabled and chat fallback; no production GitHub exchange branch is configured. |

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

The historical current arm disables collaboration on the stacked implementation; it is not a separately frozen main checkout. Raw is a context ablation. Those historical runs randomized opaque IDs and lacked strict shared caps. The newer bounded runs fix both IDs and limits, delegate actual HTTP to the original transport, and reject model inference without an enforceable total-token adapter contract. A proper frozen held-out comparison remains required even after the runtime is repaired. No claim of zero-shot generalization or measured improvement is supported.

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
- Parent xixi supplied genuine RC v2 (2026-10-30T10:28:42Z) in the `smoke-v2/deterministic-smoke-secure` bundle. It is validated, separately lab-reviewed, received on poll, and its originating FB/RQ were acknowledged only after recursive hash verification. Outbox readback is empty. v1 remains unchanged.
- Restore supported managed Codex runtime initialization without changing/copying credentials, then repeat model-backed acceptance.
- Fixed target identities and equal strict admission limits are now implemented. The current Codex adapter lacks enforceable total-token admission and is refused before inference. An independent Raw baseline and a successful supported model run still remain required; the existing raw arm is labeled context ablation. Keep adverse/no-uplift results.
- Parent xixi already applied and verified the guarded prompt changes at 2026-10-30T10:30:59Z, preserving task IDs, enabled state and schedules. Legacy writes stop now. An unconfigured production branch triggers reviewable ChatGPT fallback and GitHub BLOCKED; no task was run. Accepted production branch configuration remains pending.
- Combined commit-status API returned integration 403; Actions workflow-run API remains available. Do not treat inaccessible combined status as green.

Earlier `smoke/` and `comparison/` bundles are preserved development evidence. `*-v2/` bundles supersede their audit event format and are authoritative for current acceptance. The first run runtime disposition lacked the explicit actor field; it never proved model consideration.

## Reviewed implementation and genuine feedback round trip

Parent review identified and implementation fixed adoption before core decision validation
and indirect RQ provenance bypass. Complete batches now validate before state changes;
a completed decision receipt is persisted before the atomic state update. Invalid action,
mixed-validity batch, missing/tampered indirect evidence and cycles have regression coverage.
Source-to-KB curation refuses mismatched data roots and reuses existing source URLs.
Optional RC claim-key maps preserve affected versions, root cause and architecture relevance.

The genuine xixi v2 response correctly identified that nested GET smoke did not exercise
parent-child mutation. The subsequent `mutation-followup/report.json` records five real
HTTP controls per twin, 15 requests each, verified stored association plus response markers.
Both twins passed all fixture assertions, including legitimate sharing. The research
adapter recorded scripted USE of RC v2 with actual decision receipts. Engine FB remains
INCONCLUSIVE because this protocol does not replace the independent engine validator.
This demonstrates a real feedback-directed research change, not model autonomy or uplift.

## Latest strict-budget comparison

All arms share 40 HTTP attempts, 14 model calls, 20,000 total tokens and 60 research
seconds, plus eight experiments. Frozen opaque identifiers have an identical hash across
all arms and twins. Admission refuses inference if total tokens cannot be enforced;
post-hoc counts are not accepted as a hard cap. Actual current Codex adapter has no
`decide_with_total_token_cap` contract, so each strict comparison row is BLOCKED before
inference, with two surface HTTP requests, zero admitted model calls and zero tokens.
No comparative precision/root-cause/false-confirmation estimate is valid.
See `bounded-comparison/report.json` and `bounded-smoke/report.json`.

The current-context arm is explicitly an ablation on this stacked runner; an independently
frozen Raw/current baseline is not being claimed. The comparison scaffold is not a substitute
for the requested successful three-arm benchmark.

## Exact managed-runtime diagnostic

The official supported `sqlite_home` and `log_dir` overrides were tried under `/tmp`,
without changing HOME/CODEX_HOME or credentials. Same exit 1. A path-only syscall trace
(no file contents) identified `open("/home/agent/.codex/installation_id", O_RDWR|O_CREAT...)
= -1 EROFS` and a separate chmod failure on its argument-alias directory. The implementation
stopped this blocked write; no readonly-path bypass, credential copying or alternate login
was attempted. This establishes failure of the existing CLI invocation path, not that every
possible authorized model provider is unavailable. Platform-supported runtime initialization
and a token-cap-capable model adapter remain external/runtime integration requirements.
Supported configuration reference: https://developers.openai.com/codex/config-file/environment-variables

## Latest regression checkpoint

At `8302c91`, the complete isolated suite ran 191 tests in 31.952 seconds,
PASS with seven optional environment integrations skipped. The focused collaboration
suite has ten passing tests and budget admission has three. Sixteen feedback records
across retained bundles passed recursive artifact verification.

Remote Actions run 41042413435 failed three pre-existing pure adapter unit tests:
constructor binary discovery required a Codex CLI on the runner even though `_invoke`
was already stubbed. The tests now explicitly stub discovery only in their constructors;
no production guard was relaxed and no fake executable or model evidence was added.
Final remote retest status is recorded in the PR handoff.
