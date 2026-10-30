# Open PR consolidation review — 2026-10-30

## Scope and disposition

The review covered PR #2 (`hardening/autonomous-research-baseline`) and its
stacked PR #3 (`phase3-generalized-local-20261028`). The cumulative Phase 3 tip
contains both histories and was integrated once, preserving original commits
without redundant merge layers.

The independent `research-engagements` branch was not an open PR and remains
unmerged. Its sanitized candidates and validation records require a separate
privacy, evidence and disposition review.

## Verification performed

- Full Python suite: 164 tests passed, 5 environment-specific skill-link tests
  skipped.
- Whitespace and JSON syntax checks passed.
- Scope denial, credential separation, planner isolation, evidence mutation,
  cleanup compensation and secure-control regressions passed.
- A high-confidence scan found no committed GitHub/OpenAI key, bearer token or
  private-key signature. Test-only token literals remain in controlled fixtures.

No real program request, vendor submission or provider login was performed by
this consolidation review.

## What the merged research proves

- The generalized engine can run bounded local Web/API experiments, persist
  observations and independently validate fixture behavior.
- State-changing experiments are restricted to observed, same-actor resources
  with a durable journal and conservative cleanup.
- Credentials are removed from the planner environment and the planner cannot
  directly execute shell, web or multi-agent tools.
- On the recorded Phase 3 comparison, the deterministic comparator validated
  two root causes; the model run validated none. This is evidence of a current
  decision-quality gap, not autonomous-research uplift.

## Open issues

### High priority

1. **The test suite is not hermetic.** A full run modifies tracked fixture
   research JSON/session files and creates new evidence/session records. A
   linked disposable Git worktree was observed resolving and modifying the
   canonical checkout, so worktrees are not an adequate isolation boundary.
   Tests must use injected temporary roots or restore fixtures automatically;
   until then, run them only in a separate disposable clone.
2. **Model performance trails the deterministic comparator.** The recorded
   model run used 37 calls and more than 600k input tokens while missing both
   vulnerable root causes found deterministically.
3. **Live bounty effectiveness is unproven.** Local confirmation and sanitized
   candidate validation do not equal vendor acceptance or paid impact.
4. **The independent engagement branch is unresolved.** It should not be merged
   merely because commit messages say “validated”; each claim needs linked
   evidence, privacy review and an explicit final status.

### Medium priority

5. **Artifact volume obscures review.** Phase 3 adds roughly 4.2 MiB and more
   than 30k lines of generated JSON artifacts. Future artifacts need an index,
   retention policy and preferably separate evidence storage.
6. **Hypothesis precision is low.** The current unseen generation check emits
   32 candidates for two relevant cases (6.25% candidate precision). Optimize
   top-k selection and experiment value, not raw recall.
7. **No CI workflow is present.** Scope/evidence contracts should run on every
   pull request in a disposable workspace.
8. **Automated history-aware secret scanning is absent.** Add a scanner that
   reports locations without printing secret values.

### Repository hygiene

9. The repository has no root licence.
10. Benchmark commands can update tracked state, so their documentation must
    distinguish read-only scoring from state-producing runs.
11. Branches should represent reviewable capabilities. Avoid stacking multiple
    large experimental phases before the base is merged.

## Recommended next acceptance gate

Use a frozen, withheld local benchmark and compare deterministic, Raw model,
Skills-only and orchestrated modes under identical request, token and time
budgets. Report top-5 precision, independently validated root causes, requests
per validation, wall time, token usage, cleanup completion and false
confirmations. Do not use a live program as the first regression environment.
