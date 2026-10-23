---
name: race-state-hunter
description: "Investigate race conditions, idempotency, replay, TOCTOU, double-spend business effects, state machine inconsistencies and async processing."
---

# Race & State-Machine Hunter

Race findings require a violated business invariant or forbidden **final state**, not multiple 200 responses.

## Static analysis
Map state transitions, guards, transaction boundaries, check-then-use windows, locks, unique constraints, optimistic updates, cache/database gaps, queues, callbacks and reconciliation.

## Controlled tests
- Replay exactly identical self-owned idempotent action with same/new idempotency key. Verify only one durable effect.
- Attempt an out-of-order transition on dedicated test objects.
- Use a **minimal paired concurrent request** in local/staging fixtures for one-time credit/token/slot. Inspect ledger and postconditions.
- Change an object between approval and execution, or revoke role before asynchronous processing.
- Compare client retries and worker redelivery with deduplication logic.

## Report
Invariant; sequential baseline; replay/concurrent delta; actual persisted result; transaction/worker boundary; confidence; remediation. Typical fixes: atomic compare-and-set, unique idempotency records, transactional guards and durable deduplication.

Do not stress production with uncontrolled concurrency or real financial side effects.
