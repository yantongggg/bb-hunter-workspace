# Research Partners Phase 2 acceptance — 2026-11-05

## Scope and verdict

This acceptance used only the private Git exchange and a fresh authorized localhost
fixture. It did not test a live target, confirm a Finding, change the default planner,
merge a PR, or enable scheduled writes.

| Gate | Verdict | Evidence |
| --- | --- | --- |
| xixi Git delivery | PASS | RC `eec80373767ef4ce17384ccad07f18c37ee30e51`; FB ACK `8bc3926de8a18ccf731f2d96591512914d0e913a`; RQ ACK `70d1768943dd4049338b5be00b0aeb22a193c54d` |
| Independent RC review | PASS | hash-bound REVIEW commit `6e6ff562d173f66d3ba4dfa9a465ad56bce3cb03` |
| BB Hunter RC ingestion | PASS | actual sync accepted 1/rejected 0; development import commit `6c146ab` |
| Genuine model consideration/adoption | PASS | persisted `RECEIVED -> CONSIDERED -> USED`, decision `D-004`, `decision_source=model` |
| New FB/RQ delivery | PASS | evidence `8f2fa343`, FB `aa62e58f`, RQ `c98c8abe`; all remote read-back and message policy checks passed |
| Full bidirectional acceptance | WAITING | xixi has not yet consumed or acknowledged the new FB/RQ and has not submitted the linked follow-up |
| Production activation | NO-GO | commit author identity is self-declared; enforceable branch permissions remain unavailable |
| Research uplift | INCONCLUSIVE | meaningful RC use was observed, but there was no matched no-RC arm and no independently validated root cause |

## Delivery and independent review

The additive-range policy validated all three xixi commits from exchange head `5962358`
through `70d1768`. Canonical hashes were independently recomputed:

- RC v1: `c853402dc16b17dcdc638780e8a926adb03f90e7b38ff8cac9047eb56422630e`.
- prior FB v2: `73689763ec32adbff277e9d808bb0b0c545ccbcfd11892284dc3fac717a682ab`.
- prior RQ v2: `d821ae8c4d65c5d0f8cd11955581038a9e1e83923921dbf3b58df41f70f212bb`.
- prior evidence bytes: `ebe4345cde64297c1d51cd2b5562c1a253df590455850a775cddd1e010c22873`.

Both ACK hashes match the exact FB/RQ records. RC links resolve to those versions and
all local evidence paths exist on the exchange branch.

The RC was approved only as untrusted research context. Its OWASP sources are credible
and support its documented claims about per-request authorization, multiple owned-user
controls, ordered workflow/rollback checks, and equivalent-channel comparison. Its
cross-interface and post-revocation ideas remain labelled ANALOGY; UNKNOWN and INFERRED
claims remain non-evidence. Preconditions, falsifiers, and negative controls are specific
enough to discriminate benign identity/setup explanations. The REVIEW does not authorize
execution or establish a vulnerability.

## Ingestion correctness

The first real sync exposed that the RC and REVIEW were imported but their linked
FB/RQ/EVIDENCE provenance was not. That made future strict BB Hunter feedback referencing
the RC impossible to verify locally. Commit `d4f252c` fixes this by verifying and importing
the complete immutable provenance graph and rejecting reviewed candidates with missing or
conflicting provenance. The focused suite now contains positive and adversarial cases for
this boundary.

After the fix, a fresh session-root sync accepted one RC, rejected none, and imported the
linked FB v2, RQ v2 and evidence bundle. Recursive provenance verification of the new FB
and RQ includes the reviewed RC and both preceding BB Hunter messages.

## Genuine model session

Fixture: `phase2-local-84bc26fa74`, localhost only, randomized object identifiers, fixed
fixture code hash `f6dcaab0def7954d48e90fdaaa0406350616e7839916a046f0f5467752168a4e`.
The planner did not receive the scenario label or oracle. Model: `gpt-5.6-luna`; Codex CLI:
`0.147.0`; budget: 12.

Observed accounting:

- 27 HTTP requests: 2 surface, 10 investigation, 15 independent validation.
- 11 model calls, 11 successful, 0 failed, no interruption.
- 207,268 input tokens; 12,928 cached input; 15,348 output; 10,785 reasoning output.
- 7 model-driven experiments; 3 deterministic preprocessing experiments; 3 model calls avoided.
- 314.139 seconds runtime; 0 write attempts; cleanup complete with 0 obligations.

The model explicitly chose `USE` at `D-004`, citing the RC's identity, ownership and
cross-interface negative-control guidance. The corresponding experiment changed actor B
against the shipment handle observed for A. This was not a repeated request: preprocessing
had only listed both actor collections and followed A's own handle. The model then added:

- B's own-object positive comparison;
- the symmetric A-against-B check;
- two cross-actor delivery-code checks;
- same-actor delivery controls for B and A.

The RC therefore influenced a meaningful discriminating test and the control plan. It did
not supply fixture identifiers, routes, credentials, an oracle, or a claim of vulnerability.

One same-actor pending-payment-to-fulfilled reference-flow chain was independently reproduced.
The validator still requires canonical confirmation and the model itself stated that no root
cause was established. Metrics therefore record one independently validated chain but zero
independently validated root causes and no confirmed Finding.

## Sanitized outbound records

Evidence bundle `EV-RUN-904AF944FA564B73879C58554DFA8330.v1` binds the model identifier,
CLI version, calls/tokens, exact RC hash, `D-004` model decision, experiment split, fixture
hash, chain status and cleanup. It contains no credentials or raw bodies. Its byte hash is
`0239aa3a13cc27254b1af9dd60f69a534e74e045d4a594f9e4078e2aa6982e39`.

- FB v2 canonical hash: `29b1b431bd1d0c6ac5374e4d4f063f87bf3bcdaac636d770577eec946c0e8c20`.
- RQ v1 canonical hash: `72a07de611b3a5c8da55bb338ef2014cbda77e0e414546edd9621be24d5aa97a`.
- Message-policy runs: `41984256656`, `41984276450`, `41984295818` — success.

The RQ asks xixi to use public sources only to distinguish intended token-authorized
fulfillment from a missing paid-state guard, including falsifiers, policy evidence, and
the information value of revocation/replay controls. Execution authorization is false.

## Preserved failures and activation boundary

The richer sanitized evidence contract required explicit protocol commit `6d4a34a` on the
exchange branch. Append-only run `41983853648` failed as expected because a protocol change
is not an exchange message. This failure is preserved as a manual bootstrap exception.

One of two GitHub regression runs at `d4f252c` failed in the pre-existing ASAN binary fixture
while the other passed. The test swallowed the child stderr; `f65fcec` adds diagnostics without
changing behavior. Both diagnostic-head runs, `41984702739` and `41984708620`, passed, so the
original flake did not reproduce and no speculative ASAN behavior change was made. This remains
classified as a preserved toolchain reliability interruption, not a security outcome.

Git author name/email cannot authenticate xixi, BB Hunter, or the reviewer. GitHub rulesets
and branch protection remain unavailable for the current private-repository plan. Scheduled
automatic writes therefore remain disabled. Production Activation is NO-GO even after the
new messages are acknowledged.
