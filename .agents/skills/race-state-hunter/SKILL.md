---
name: race-state-hunter
description: "Investigate race conditions, idempotency, replay, TOCTOU, double-spend business effects, state machine inconsistencies and async processing."
---

# Race & State-Machine Hunter

The finding is a forbidden **final state**, not multiple HTTP 200s.

## Static

State transitions, guards, transaction boundaries, check-then-use windows, unique constraints, cache vs DB, queues, callbacks, reconciliation.

## Tests

- Replay the same owned action with same/new idempotency key; exactly one durable effect.
- Out-of-order transition on a dedicated test object.
- Bounded concurrent burst on one-time credit/token/slot:

```bash
python3 tools/race_run.py --platform <p> --target <t> --case <file.json> --workers 4 --repeat 8 --execute
```

- Change the object between approval and execution; revoke role before the worker runs.

`run_cases.py` is sequential. Only `race_run.py` (or an equivalent local script) is a concurrency engine. Cap load; no production DoS; no real-money side effects.

## Report

Invariant; sequential baseline; concurrent delta; persisted result; confidence; fix (atomic compare-and-set, unique idempotency row, transactional guard).
