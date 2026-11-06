# MTC 2026 capability audit

Audit date: 2026-11-06. Current implementation candidate:
`e2e2f910c95d29cab4a5f76aa97e518374578a02`; comparison baseline:
`origin/main` at `37bf955`.

Status meanings: VERIFIED requires an actual execution artifact; PARTIAL means a
bounded path works but the full capability is not demonstrated; UNSUPPORTED means
no implementation was found; BLOCKED means an attempted execution could not
proceed; UNKNOWN means evidence was insufficient.

| Capability | Status | Evidence | Gap | Priority |
| --- | --- | --- | --- | --- |
| Existing regression baseline | VERIFIED | Baseline 188/6; current candidate 230 tests passed, 6 skipped, 33.921 seconds in a disposable clone with raw-log hash | Full suite creates 16 dirty paths only in the disposable clone | P0 |
| File-derived Validation Center | VERIFIED | `bbctl validation status` projects candidate, manifest, reviewers, retest, regression, evidence, resources and verdict from disk | Separate presentation dashboard remains out of scope | P0 |
| DeepSeek independent evaluation | BLOCKED | Real adapter and receipt contract pass integration tests; current real check records missing Keychain credential | No real candidate-bound evaluation receipt | P0 |
| Claude independent review | BLOCKED | Real adapter, selection and host-retest contract pass integration tests; current real invocation exceeds 60 seconds | No real candidate-bound review or selection receipt | P0 |
| Immutable multi-model candidate | VERIFIED | SHA-256 manifest binds commit, fixture and execution evidence; stale receipts invalidate; hidden-ground-truth paths are rejected | Must refreeze after every code candidate change | P0 |
| Reviewer-independent retest proof | PARTIAL | Host-controlled disposable-clone runner preserves logs and candidate binding in integration tests | Real Claude selection/retest is still blocked | P0 |
| Testing Competition Mode | VERIFIED | Plan/design freeze, execution ledger, evidence review, audited reclassification, NFR, summary, deadline and manifest finalization have tests and literal rehearsals | Category readiness is not an official judge score | P0 |
| General Web/API research loop | PARTIAL | Existing unit/integration suite and local shop fixtures pass | Generalisation is not proven by architecture or unit tests | P0 |
| crAPI compatibility | PARTIAL | Old autonomous bootstrap remains blocked, but a later blind local two-account/no-token drill reproduced one order disclosure with negative controls | Manual success does not prove autonomous bootstrap compatibility | P0 |
| Two-identity A/B validation | VERIFIED | Blind local crAPI drill used two owned accounts plus no-token, invalid-token, adjacent-endpoint and persisted-response controls | Verified for the tested endpoint, not general authorization coverage | P1 |
| Flexible response/resource modelling | PARTIAL | Current generalized research code supports multiple observed shapes | crAPI evidence contradicts broad compatibility | P0 |
| Browser-driven discovery | VERIFIED | Fresh Nextcloud, TodoMVC and Juice Shop runs preserved browser evidence and explicit outcomes | Full-flow Juice Shop repeatability remains inconclusive | P1 |
| Evidence mutation detection | VERIFIED | Manifest, plan/design hashes, evidence coverage, reviewer candidate binding and stale-report regeneration have regression tests | Sensitive raw browser/session state remains external | P0 |
| Non-functional testing | VERIFIED | Nextcloud accessibility/responsive/timing, three-engine compatibility and Juice Shop error-recovery observations have bounded receipts | Safari, real screen reader and production performance remain untested | P1 |
| Resource accounting | PARTIAL | Validation Center records provider model, latency, usage and estimated cost; unavailable calls preserve null cost | No successful real reviewer invocation exists for cost validation | P1 |
| English competition deliverables | VERIFIED | Copy-ready plan/design/case/ledger/defect/NFR/AI/summary packet plus evidence-backed worked examples | Official human judging quality cannot be pre-scored | P1 |

## Root cause of the recorded crAPI failure

The compatibility run did not fail because a hypothesis was disproved. It never
reached an experiment. Both deterministic and Codex paths received two HTTP
observations but found zero owned resources because the bootstrap logic expected
top-level `data[]` items with `id` and `owner_id`. The Codex path recorded zero
model invocations and ended `blocked`. Therefore this artifact proves a response-
shape/bootstrap incompatibility only; it does not measure autonomous finding
quality.

## Dashboard audit

There are two distinct dashboards:

1. Canonical `tools/bbintel/dashboard.py`, exposed by `bbctl status`, derives
   metrics from repository files.
2. `/Users/claw/bb/bb-research-command-center` is a separate presentation repo.
   Its local dirty changes already read DeepSeek receipts and hash-linked Codex
   dispositions, but it is not the research source of truth.

This branch extends the canonical file-derived dashboard with a Validation
Center. It deliberately does not modify the separate dirty presentation repo.

## Minimum implementation selected

- Candidate/fixture/evidence SHA-256 manifest with hidden-ground-truth rejection.
- Separate DeepSeek and Claude receipts plus provider availability records.
- Claude-selected, host-executed retests in a disposable candidate clone.
- Deterministic NO-GO acceptance gates and stale-receipt invalidation.
- Canonical Validation Center projection in `bbctl status`.
- Isolated Software Testing Competition Mode for planning, design, execution,
  defects, non-functional observations, summary and deadline behavior.

This does not claim general autonomous black-box readiness. A literal 180-minute
run and several bounded unfamiliar-application drills now exist, but real
DeepSeek/Claude receipts, Safari, real assistive technology and production-scale
performance remain unresolved. Multi-model acceptance therefore remains NO-GO.
