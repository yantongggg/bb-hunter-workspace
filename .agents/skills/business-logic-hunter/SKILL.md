---
name: business-logic-hunter
description: "Find bugs in payment, refund, discount, reward, credit, subscription, transfer, onboarding and approval workflows, particularly incorrect business invariants."
---

# Business Logic Hunter — Invariants Before Payloads

Use the product as a normal user first, then try to bypass limits that have **financial or entitlement impact** (Kto94). A successful HTTP response is not a bug.

## Model

Actors; resources; balances; entitlements; lifecycle states; who is the source of truth for price/limit/identity; required approvals; expiry and replay rules; transaction boundaries.

Canonical owned flow: cart → server quote → payment authorized → fulfillment committed → refund eligible.

## High-yield invariants

- Client cannot set final price, currency, quantity, tax or discount.
- Expired or replayed quotes cannot be captured.
- Refund cannot exceed captured amount; duplicate refunds fail.
- One-time coupon, referral, trial, credit stays one-time (pair with `$race-state-hunter`).
- Workflow steps cannot be skipped or applied out of order; execution uses the approved snapshot.
- Unpaid “starts” (holds, bookings, demand signals) must not move production prices or stock.
- Transfer/withdrawal limits and beneficiary binding hold on the ledger, not the UI.

## Method

1. Canonical baseline on sandbox objects; capture pre/post persisted state.
2. Write the invariant in one sentence.
3. Change exactly one actor, amount, entitlement, or transition order.
4. Verify durable ledger/state, including async settlement.
5. Prefer impact over cleverness.

## Output

Flow | invariant | delta | observation | final persisted state | confidence | impact. Use test credits only.
