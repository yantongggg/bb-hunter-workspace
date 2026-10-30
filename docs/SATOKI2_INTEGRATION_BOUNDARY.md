# SATOKI2 integration boundary

BB Hunter and SATOKI2 solve different layers. BB Hunter owns authorised Web/API execution and evidence discipline. SATOKI2 is useful as a reference for planning, worker isolation, facts, budgets, telemetry, and replanning. The projects should interoperate through a narrow contract rather than a source merge.

## Intended flow

```text
mission scope + budget
        -> planner selects one bounded experiment
        -> BB Hunter validates scope and executes through its transport
        -> observation is recorded as fact, inference, or hypothesis
        -> independent controls and evidence verifier decide status
        -> planner replans from the verified state
```

## Ownership

The orchestration layer may own:

- experiment ranking and stop decisions;
- request, token, time, and human-intervention budgets;
- dependency-aware task scheduling and cancellation;
- provider/model/version telemetry;
- replanning from typed observations.

BB Hunter continues to own:

- official program scope and path authorization;
- actor/identity separation and credential isolation;
- one-delta cases, negative/public controls, and cleanup obligations;
- the shared HTTP transport and execution allowlists;
- evidence hashes, reproduction, false-positive review, and finding confirmation.

The verifier must remain an independent trust boundary. Neither a planner nor a worker can promote its own claim to a confirmed finding.

## Minimal exchange schema

An experiment request should contain only:

- target and scope-record identifiers;
- actor role, invariant, prerequisites, and one proposed delta;
- allowed method/path template and bounded parameter names;
- remaining request/time/token budget;
- IDs of supporting observations, never raw credentials.

An experiment result should contain only:

- execution disposition (`blocked`, `failed`, `observed`, or `inconclusive`);
- sanitized request shape and response metadata;
- artifact hashes and cleanup state;
- typed records: `fact`, `inference`, or `hypothesis`;
- verifier status and reason, if independently evaluated.

## Acceptance gate

Do not claim orchestration uplift until Raw model, Skills-only, BB Hunter, and orchestrated BB Hunter are compared on the same withheld local tasks with identical budgets. Report success, top-k precision, validated root causes, requests and tokens per validation, wall time, false confirmations, cleanup completion, and human intervention across repeated runs.

## Explicit non-goals

- Do not copy SATOKI2 `phase*` directories into this repository.
- Do not let a planner call network tools outside BB Hunter's transport.
- Do not treat CTF success, local fixture success, or a commit labelled `validated` as a paid or platform-accepted finding.
- Do not use live bounty targets as the first regression benchmark.
