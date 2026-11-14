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
- Race **different endpoints** that converge on one parent/child workflow, such as cancel vs sold-out, refund vs fulfil, or edit vs payment.

## Cross-record finality check

After a bounded race, do not stop at the first refreshed page:

1. Read the parent, child, ledger/balance, work queue and each role-specific surface.
2. State the one allowed winner and the states that must now be impossible.
3. Attempt exactly one safe follow-up that finality should forbid (for example Start after refund).
4. Treat a stale display as a lead; the finding requires a durable contradiction or an accepted forbidden follow-up.

This detects split commits where the parent is Complete and refunded but a child remains actionable in a staff queue.

`run_cases.py` is sequential. Only `race_run.py` (or an equivalent local script) is a concurrency engine. Cap load; no production DoS; no real-money side effects.

## Report

Invariant; sequential baseline; concurrent delta; parent/child/ledger persisted result; forbidden follow-up result; confidence; fix (atomic compare-and-set, unique idempotency row, transactional guard, or reconciliation under the same lock).
