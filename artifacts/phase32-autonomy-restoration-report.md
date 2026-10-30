# Phase 3.2 autonomy-restoration evidence report

## Verdict

The isolated-lab research loop meets the immediate discovery goal: both blind vulnerable scenarios
are independently reproduced by deterministic, GPT-5.6 Luna, and GPT-5.6 Sol planners, while both
secure twins produce zero independently validated candidates and zero confirmed findings.

This is a discovery and independent-behavior-validation result, not a product-policy confirmation.
Unknown access intent remains `unknown`; every successful candidate remains
`pending_canonical_confirmation` and `verified: false`.

## Exact Phase 3.1 0/2 diagnosis

The preserved baseline is `artifacts/phase311-final-codex.json` at commit `d502db7`.

| Scenario | Endpoint discovery | Relationship/hypothesis/experiment | Handoff failure | Validation |
|---|---:|---|---|---:|
| legacy vulnerable | 3/3 | The model learned both actor collections and executed successful alternate-route reads at D-006 and D-008 | It submitted two candidates, but both were rejected before the validator. For C-001, duplicate rejection was impossible; under the implementation at that commit, the only applicable branch was failure to resolve the supplied `decision_id` to a completed experiment. The raw candidate tuple was not persisted, which was a separate instrumentation defect. | 0 |
| nested vulnerable | 2/2 | D-002 and D-004 successfully returned the other actor-associated `serialCode`; later experiments explored field/slot variants | The model stopped without submitting any candidate. The prompt's “self-created resources” objective plus ownership cautions made association uncertainty act as a discovery prohibition even though candidate submission was only a hypothesis handoff. | 0 |

The failure therefore occurred after useful execution, not in endpoint discovery, executor scope,
credential handling, or HTTP reachability. It was a candidate-handoff and validation-policy failure:
one scenario lost the source experiment identifier and the other withheld the candidate entirely.

## Implemented changes

- Added an explicit `isolated_lab` profile, accepted only for local lab targets. It permits read-only
  independent controls with unknown intent while leaving the default `conservative` behavior intact.
- Separated policy status from technical behavior: unknown remains unknown, model claims are not
  evidence, and canonical confirmation remains mandatory.
- Added validation-ready `research_leads` derived from real response evidence. A lead requires the
  bound actor-associated handle to reappear under the alternate identity and a legitimate analogous
  resource for negative controls.
- Deferred isolated-lab stopping only while an evidence-backed lead is unreviewed. This is not a
  fixed category or route sequence.
- Added exact candidate tuples and rejection reasons to persisted traces, plus stage-by-stage
  `pipeline_diagnostics` and bottleneck classification.
- Compacted planner feedback to an eight-decision window while retaining the complete bounded
  experiment ledger, graph resources/relationships, submitted candidates, and live leads.
- Deduplicated validation at root-cause level and made the deterministic planner wait for complete
  controls. Reverse-direction or alternate-resource repetitions cannot trigger another validator run.
- Added benchmark profile/model provenance, recall, precision, candidate traces, diagnostics, and
  direct JSON output.

Unchanged executor protections include same-origin discovered endpoints, method/slot allowlists,
opaque resource references, credential isolation, no arbitrary headers or URLs, scoped identities,
read-only default behavior, same-actor write/cleanup provenance, durable compensation, secret
redaction, independent controls, and the canonical evidence gate.

## Blind benchmark results

All rows use the same four randomized fixtures, scenario order, budget of eight model-selected
experiments, executor, validator, and hidden ground truth. The improved profile receives no
fixture-oracle access intent.

| Planner | Vulnerable recall | Candidate precision | Secure false positives | Experiments | Model calls | HTTP requests | Runtime | Input / output / reasoning tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Phase 3.1 Luna baseline | 0/2 | 0/3 | 0 | 30 | 37 | 38 | 335.439 s | 615,108 / 28,880 / 21,741 |
| Improved deterministic | 2/2 | 2/2 | 0 | 24 | 0 | 44 | 0.327 s | 0 / 0 / 0 |
| Improved GPT-5.6 Luna | 2/2 | 2/4 | 0 | 25 | 33 | 45 | 269.218 s | 573,782 / 19,803 / 13,486 |
| Improved GPT-5.6 Sol | 2/2 | 2/4 | 0 | 25 | 33 | 45 | 416.649 s | 556,101 / 13,515 / 5,444 |

Luna reduced experiments by 16.7%, model calls by 10.8%, input tokens by 6.7%, output tokens by
31.4%, reasoning tokens by 38.0%, and runtime by 19.7% versus the Phase 3.1 Luna baseline while
improving recall from 0/2 to 2/2. Sol matched recall with fewer generated tokens but was 24.2%
slower than the old Luna baseline and 54.8% slower than improved Luna.

Both models made one exact duplicate candidate attempt in each vulnerable scenario. The executor
rejected all four duplicates before validation. This is the main remaining decision-quality and
invocation-efficiency limitation; it did not create false evidence or additional validator traffic.

The higher improved HTTP total is expected: successful candidates trigger six independent
baseline, repeat, delta, negative, public, and reproduction controls. Discovery experiments fell.

## Reproduction

```bash
python -m unittest discover -s tests -v

python tools/eval_generalized_loop.py --mode deterministic --budget 8 \
  --research-profile isolated_lab --output /tmp/phase32-deterministic.json

python tools/eval_generalized_loop.py --mode codex --budget 8 --model-timeout 120 \
  --model gpt-5.6-luna --research-profile isolated_lab --output /tmp/phase32-luna.json

python tools/eval_generalized_loop.py --mode codex --budget 8 --model-timeout 120 \
  --model gpt-5.6-sol --research-profile isolated_lab --output /tmp/phase32-sol.json
```

Verify in each report that `benchmark_valid` and completion are true, vulnerable recall is `1.0`,
false confirmations and false-positive candidates are zero, and every independent validation has
`verified: false` plus canonical confirmation `required`.

## Generalization and remaining limitations

Evidence now covers bearer and cookie identities, conventional `id` and arbitrary nested
`serialCode` identifiers, collection/detail and alternate export routes, object and top-level-array
responses, non-200 success codes, anonymous controls, secure twins, and stateful workflow regression
tests. The research lead is relationship/evidence based rather than tied to a named vulnerability
category or crAPI route.

Remaining limits are material: the blind matrix is synthetic and authorization-focused; model
planners still duplicate successful candidates; no real model benchmark exercised state-changing
bootstrap/cleanup; inferred actor-scoped behavior cannot establish real product privacy policy; and
canonical report confirmation still requires persisted evidence and the existing confirmation gate.
