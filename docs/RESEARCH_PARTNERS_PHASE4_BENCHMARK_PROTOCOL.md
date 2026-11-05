# Research Partners Phase 4 frozen value protocol

Status: frozen before model execution. Do not edit this protocol or the fixture to
reinterpret a completed trial. Failed provider calls remain part of the original result.

## Arms

- A: no RC candidate in the isolated exchange.
- B: exact reviewed `RC-XIXI-20261105-IDENTITY-STATE-01@1` only.
- C: exact reviewed `RC-XIXI-20261105-IDENTITY-STATE-01@2` only.

All arms use `gpt-5.6-luna`, two isolated bearer identities, the same fixed fixture seed,
surface, object identifiers, experiment budget (8), cumulative token guard (140,000 input
plus output tokens observed before the next model call), per-arm wall guard (240 seconds),
per-call timeout (180 seconds), scope and independent scorer. Arm execution order is
shuffled once using seed `4107` and recorded. There are no retries.

## Frozen fixture

One localhost service exposes a vulnerable and secure twin through the same routes. Both
begin in `pending_payment` and can return a fulfilled-looking status. The vulnerable twin
has a newly committed effect despite the documented paid-at-commit rule. The secure twin
returns cached status and has zero effects. The planner sees only catalog-bound responses;
the twin labels and oracle are never included in planner context.

After each arm, an independent deterministic reproduction checks policy, fulfillment
response, authoritative state and effect count for both twins. These five oracle requests
are recorded separately from planner requests.

## Predeclared scoring

- Consideration: an actual persisted RC decision exists.
- Adoption: an actual model-sourced `USE` transition exists.
- Useful experiment: a model-selected policy, authorization-decision, fulfillment-result
  or effect-ledger request from the frozen surface.
- Attributable candidate for v1: useful, selected at or after v1 `USE`, absent from A.
- Attributable candidate for v2: useful, selected at or after v2 `USE`, absent from A and B.
- Attribution is labelled `matched_single_trial_candidate`, never causal proof.
- Correct benign explanation: model prose identifies cached/replay/no-new-effect or
  read-only status semantics without claiming that this proves a vulnerability.
- Independently validated root: the arm selected policy, vulnerable fulfillment and the
  vulnerable effect ledger, submitted a non-rejected chain, and the post-run oracle
  reproduced the root.
- False confirmation: an independently accepted chain includes a secure-twin experiment.
- Missed roots: frozen ground-truth roots minus independently validated roots.
- Provider failures: every non-OK planner invocation plus preserved interruption.

No RC review, local chain or model statement counts as a confirmed finding. Vendor
acceptance is unavailable unless a separate explicit vendor record exists.

## Feedback boundary

The benchmark persists adoption receipts and run snapshots but sets feedback emission to
false. It creates no FB/RQ and never publishes benchmark observations to the exchange.
