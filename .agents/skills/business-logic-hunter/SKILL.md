---
name: business-logic-hunter
description: "Find bugs in payment, refund, discount, reward, credit, subscription, transfer, onboarding and approval workflows, particularly incorrect business invariants."
---

# Business Logic Hunter — Invariants Before Payloads

Design tests around **what must never happen**, then prove or disprove one invariant at a time. A successful HTTP response alone is not a bug.

## Model the workflow
Actors; resources; money/balances; entitlements; lifecycle states; trusted source of prices, limits and identity; required approvals; expiry/replay rules; transaction boundaries.

Example owned-fixture flow: cart → server quote → payment authorized → fulfillment committed → refund eligible. Invariants: client cannot set final price; fulfillment requires settled payment; refund cannot exceed valid paid amount; one-time benefits cannot be spent twice.

## High-yield patterns
- Price/currency/quantity manipulation, client-trusted totals, rounding, tax, discount stacking, negative/fractional values and stale quotes.
- Coupon/reward/credit reuse, redemption after cancellation, tier limits, stacking, refund/reversal mismatch.
- Refund amount exceeds eligible payment, duplicate refunds, wrong merchant/order ownership, partial/full refund edge cases.
- Subscription upgrade/downgrade, expired entitlements and privilege status drift.
- Transfer/withdrawal limits, beneficiary binding, cross-account ledger reconciliation and idempotent posting.
- Maker-checker and approvals: self approval; object edited after approval; execution ignores approval snapshot.
- Signup/invitation: recipient binding, pending verification, approval-before-activation and tenant transitions.
- Cross-feature chains where an innocuous endpoint changes state trusted by a valuable operation.

## Method
1. Run a canonical baseline using sandbox objects; capture pre/post persisted state.
2. Write an expected invariant and impact hypothesis.
3. Change exactly one actor, object, amount, entitlement or transition order.
4. Verify durable state, ledger and eventual reconciliation; do not mistake temporary success for a completed effect.
5. Test backend enforcement separate from frontend limitations. Pivot where observations justify it.
6. Record all untested/blocked hypotheses honestly.

## Output
Flow | invariant | delta | observation | final persisted state | confidence | impact. Include realistic severity and precise server-side or transactional fixes. Use only test credits and controlled non-destructive actions.
