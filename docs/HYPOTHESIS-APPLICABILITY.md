# Hypothesis applicability and exploration

BB Hunter routes hypotheses; it does not delete them merely because current evidence is incomplete.

## Research lanes

- `exploit`: the target has `OBSERVED` or `DOCUMENTED` support for an applicable boundary, and the hypothesis has a discriminating test.
- `explore`: applicability is still `UNKNOWN`, but the hypothesis is testable. It receives a real request budget so unfamiliar, cross-boundary, runtime-derived, or analogy-derived ideas cannot be crowded out by familiar patterns.
- `backlog`: preserved candidates outside the active budget, plus candidates contradicted by observed or documented controls.

The default persisted queue contains five hypotheses and reserves one slot for exploration. The live queue command uses adaptive Explore allocation from uncertainty and recent information gain. Calling the router again with new evidence may reactivate a backlog candidate.

Within Exploit, evidence score remains primary. Within Explore, novelty and testability are primary while routing score still contributes, so a familiar high-score analogy cannot consume the only slot reserved for an unfamiliar but testable runtime pattern. New object, category, and delta coverage receive only a small soft bonus. The experiment plan favors one test that distinguishes several explanations and suppresses known low-information repeats. A terminal candidate rotates to backlog and the next eligible candidate fills the active lane.

## Claim provenance

`claim_provenance` separates five kinds of claims:

- `OBSERVED`: produced by an executed observation and bound to its run/case when available.
- `DOCUMENTED`: supported by target-specific documentation.
- `INFERRED`: a target-model or reviewer interpretation that still needs a test.
- `ANALOGY`: technique, CVE, advisory, or prior-case knowledge used only to seed a test.
- `UNKNOWN`: a deliberately preserved question with no current evidentiary classification.

`ANALOGY`, `INFERRED`, and `UNKNOWN` claims never make a hypothesis applicable by themselves. An inferred reviewer objection is recorded as a challenge but cannot remove a supported candidate. An `OBSERVED` or `DOCUMENTED` contradiction downgrades a candidate only when its source is explicitly credible, it is logically decisive, and its actor, resource, operation, interface, version, permissions, and attacker path match the hypothesis. A missing binding fails closed as a contradiction, leaving the creative hypothesis available for research. A REST denial therefore cannot falsify a WebSocket authorization hypothesis.

When a target model is available, endpoint path, method, and object type must all match recorded evidence. Mutating candidates additionally require an owner-controlled plan with verified cleanup and at most ten requests. These conditions constrain execution, not creativity: an unbound idea stays Explore or backlog and can reactivate when evidence arrives.

Applicability is not confirmation. The existing evidence gate and independent reproduction requirements remain unchanged.

## Command

```bash
python tools/bbctl.py hypotheses queue \
  --platform lab \
  --target TARGET \
  --active-limit 5 \
  --request-budget 10
```

This recalculates the queue from current persisted evidence. It performs no target requests.
