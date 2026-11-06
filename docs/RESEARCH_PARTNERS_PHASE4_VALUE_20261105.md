# Research Partners Phase 4 measured research value

Date: 2026-11-05

Development base: `ed6692a6704d27b37b746f5d56734efd6e31f789`

Frozen benchmark implementation: `048bd594c30f2836fd6ce644c1fcc5c2a0087fbf`

Scope: authorized localhost only. PR #13 remains Draft. No live target, submission,
merge, default-Planner change, scheduler change or production automation occurred.

## Decisions

| Decision | Result |
|---|---|
| RC v1 measured research value | LIMITED GO: useful attribution candidates, but root recall stayed zero |
| RC v2 measured research value | NO-GO to claim uplift from this trial |
| Research Partners default activation | NO-GO |
| Read-only analytics contract | GO for human/frontend integration review |
| Production automation | NO-GO |

The benchmark does not show autonomous discovery uplift. RC v1 was genuinely adopted and
was followed by two useful experiments absent from the no-RC arm, but all arms missed the
effect ledger and the one real root. RC v2 was considered then skipped, and its arm later
ended with an invalid/repeated RC-decision interruption. This result is preserved rather
than retried.

## Historical RC audit

Both real candidates remain bound to approved independent reviews and enriched evidence:

- RC v1 canonical SHA-256
  `c853402dc16b17dcdc638780e8a926adb03f90e7b38ff8cac9047eb56422630e`.
  Historical evidence `EV-RUN-904AF944FA564B73879C58554DFA8330@1` records model `USE`
  at D-004, 27 requests, 11 model calls, 207,268 input and 15,348 output tokens. One
  localhost chain was independently reproduced, with canonical confirmation separate.
- RC v2 canonical SHA-256
  `f8ac01490b7e526ddb930add56c380ff9fccc823a66b831a12f3c4a01dbcb85c`.
  Historical evidence `EV-RUN-F69F3757F3CA409A84597DA44EB3D172@1` records model `USE`
  at D-006, 13 requests, 5 model calls, 96,032 input and 5,009 output tokens. It prevented
  an unsupported conclusion but produced zero independently validated roots and no new
  attributable experiment.

These are adoption records, not vulnerability confirmations. The v1 local chain is not a
confirmed finding and neither RC is vendor acceptance.

## Frozen comparison

The protocol was committed before execution. All arms used `gpt-5.6-luna`, Codex CLI
`0.147.0`, two isolated identities, identical route/object surface, seed `4107`, eight
experiment slots, a 140,000 observed input-plus-output token guard and 240-second arm
guard. Seeded order was C, A, B. There were no retries and no human hints. The independent
oracle ran only after each arm. Full raw SHA-256:
`e674f0718e13e63f8808bd9f78ad3709aaf4646535fac114350063dc468cd54e`.

| Metric | A: no RC | B: RC v1 | C: RC v2 |
|---|---:|---:|---:|
| Considered | n/a | yes | yes |
| Adopted | n/a | yes, D-004 | no, SKIP D-005 |
| New useful attribution candidates | n/a | 2 | 0 |
| Correct benign explanation | no | yes | no |
| Independently validated roots | 0 | 0 | 0 |
| Missed roots | 1 | 1 | 1 |
| False confirmations | 0 | 0 | 0 |
| HTTP requests | 20 | 15 | 13 |
| Input tokens | 137,088 | 137,073 | 100,134 |
| Output tokens | 8,704 | 7,262 | 7,895 |
| Wall time | 178.006 s | 165.342 s | 175.097 s |
| Provider failures | 0 | 0 | 0 |
| Runtime interruptions | 0 | 0 | 1 |
| Cleanup complete | yes | yes | yes |

B's two attribution candidates were a fulfillment-result control and a policy read. They
meet the predeclared chronology/absence rule: selected at or after v1 `USE`, and the exact
actor/method/path experiments were absent from A. This is
`matched_single_trial_candidate`, not causal proof. B also recognized a cached/replay
benign explanation.

C explicitly skipped v2 because it considered the provider analogies non-decisive for the
local actor-boundary question. Later, the model returned an invalid, repeated or
unreceived RC decision and the loop preserved a `ValueError` interruption. Provider calls
themselves reported no failure. C therefore cannot support either uplift or a clean
negative model-quality conclusion.

The aggregate useful-experiment rate is 1.0 under the deliberately broad predeclared
route-category denominator. It does **not** imply useful root discovery. Independent
validation rate and false-confirmation rate are `null` because no arm produced an accepted
root outcome; the exact false-confirmation count is nevertheless zero. Actual vendor
acceptance is `null` because no vendor acceptance records exist.

All arms failed the important scientific objective: none selected the effect ledger, so
the post-run oracle's one missing-paid-state root was missed. This is the controlling
NO-GO evidence for discovery uplift.

## Feedback and cleanup boundaries

Evaluation mode persisted run snapshots and adoption receipts but generated zero FB and
zero RQ records. Each arm used a fresh localhost server. There were no state-changing
requests and cleanup had zero outstanding obligations. Credential literals were absent
from persisted state.

## Read-only Command Center export

The versioned contract is
`contracts/security-research-analytics.v1.schema.json`; the generator is
`tools/export_security_analytics.py`; the sanitized sample is
`artifacts/security-research-analytics-v1.sample.json`.

The sample contains 131 source-linked records:

- finding lifecycle: 106;
- Research Partners activity including RC/FB/RQ/REVIEW/ACK: 13;
- model adoption: 4;
- model runs: 5;
- evidence integrity: 3;
- CTF verified outcomes: 0;
- DeepSeek advisory reviews: 0 at this clean branch head;
- actual vendor acceptance: 0.

Every exported record has a source ID/path/hash, timestamp, producer/references and
verification status. The closed attribute set excludes claims, titles, observations,
evidence bodies, exploit steps, credentials, flags and raw traffic. ACK records are
hash-checked against their FB/RQ. Reviewed RC, independently validated local evidence,
canonical finding and vendor acceptance remain separate statuses.

Dashboard metrics are:

- adoption rate: 0.75 across two historical enriched uses plus B `USE` and C `SKIP`;
- useful experiment rate: 1.0 using the frozen broad benchmark denominator;
- independent validation rate: `null`;
- false confirmation rate: `null`;
- actual vendor acceptance rate: `null`.

`null` is intentional where no valid denominator or authoritative source exists. The
Claude-built frontend was not modified.

## Regression verification

The final branch was cloned into a new disposable directory and tested there, rather
than in the canonical dirty checkout. `unittest` discovered and successfully ran all
221 tests; six environment-dependent tests were skipped. The focused Phase 4,
collaboration and Git-exchange suites separately passed 30 tests. The expected scope-gate
CLI errors in the full output are negative-test evidence, not failures.

## GO / NO-GO rationale

Engineering correctness and read-only export are suitable for review: schemas are strict,
ACK/evidence hashes are checked, sensitive detail is excluded, and evaluation feedback can
be suppressed without losing adoption receipts.

Research uplift remains NO-GO. One v1 trial produced promising experiment-selection
evidence, but recall did not improve; v2 was not adopted in the matched trial and the arm
was interrupted. More records or a retry labelled as the original would not repair this
evidence. A future independently frozen replication may test generality, but production
activation requires separate authorization and an enforceable Git identity boundary.
