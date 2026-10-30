# Hypothesis applicability and exploration

BB Hunter routes hypotheses; it does not delete them merely because current evidence is incomplete.

## Research lanes

- `exploit`: the target has `OBSERVED` or `DOCUMENTED` support for an applicable boundary, and the hypothesis has a discriminating test.
- `explore`: applicability is still `UNKNOWN`, but the hypothesis is testable. A fixed slot is reserved so unfamiliar or analogy-derived ideas cannot be crowded out by familiar patterns.
- `backlog`: preserved candidates outside the active budget, plus candidates contradicted by observed or documented controls.

The default active queue contains five hypotheses and reserves one slot for exploration. Calling the router again with new evidence may reactivate a backlog candidate.

Within each lane, selection covers distinct target object types before spending slots on variants of the same object. A terminal candidate (`confirmed`, `disproved`, `inconclusive`, or `out-of-scope`) rotates to backlog and the next eligible candidate fills the active lane. This keeps the queue bounded without permanently starving research breadth.

## Claim provenance

`claim_provenance` separates four kinds of claims:

- `OBSERVED`: produced by an executed observation and bound to its run/case when available.
- `DOCUMENTED`: supported by target-specific documentation.
- `INFERRED`: a target-model or reviewer interpretation that still needs a test.
- `ANALOGY`: technique, CVE, advisory, or prior-case knowledge used only to seed a test.

`ANALOGY` and `INFERRED` claims never make a hypothesis applicable by themselves. An inferred reviewer objection is recorded as a challenge but cannot remove a supported candidate. Only an `OBSERVED` or `DOCUMENTED` contradiction moves it to backlog.

Applicability is not confirmation. The existing evidence gate and independent reproduction requirements remain unchanged.

## Command

```bash
python tools/bbctl.py hypotheses queue \
  --platform lab \
  --target TARGET \
  --active-limit 5 \
  --exploration-slots 1
```

This recalculates the queue from current persisted evidence. It performs no target requests.
