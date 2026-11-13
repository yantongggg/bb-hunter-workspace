# Repeated Miss Patterns — R08–R15

*Defects missed in 2+ rounds despite explicit heuristics.*

---

## Pattern 1: Double-Click Idempotency (Missed R08, R09, R15)

**Defect type**: Primary submit button fires onclick+ondblclick both, creating duplicate records.

**How it was missed:**
- R08: Idempotency applied to wrong target (coupons, not checkout button)
- R09: Synchronous `.click()` pair collapsed; 50ms gap not used
- R15: 50ms JS gap used correctly, BUT form reset on first click put form into invalid state for second click — false negative

**Root cause of persistent miss**: The 50ms JS gap is necessary but not sufficient. A form that resets after submission blocks the gap test.

**Event-day fix (H-06 addendum)**:
1. Check the button for `ondblclick` attribute first: `page.evaluate("document.querySelector('#submit-btn')?.getAttribute('ondblclick')")`
2. If present → it fires separately from onclick → file without further testing
3. If absent → try Playwright native `page.dblclick('#submit-btn')` (fires both click and dblclick events on the element)
4. 50ms gap is a last resort, not the first test

---

## Pattern 2: Dashboard/Aggregate Stale After Mutation (Missed R10, R13, R14)

**Defect type**: Header/dashboard stat not updated after a state-machine mutation.

**How it was missed:**
- R10: Created archived task but didn't re-check dashboard active count
- R13: Filed F01 (pending raises Total Approved) but didn't check the rounding test for totals
- R14: D08 (stale header after STATUS change) — tester only tested stock adjustment re-check, not status change re-check

**Event-day fix (H-10 addendum)**:
After EVERY mutation (create, approve, reject, cancel, delete, status-change), re-check ALL stats:
```python
stats = page.evaluate("document.querySelector('[class*=dashboard],[class*=stats],[class*=header-stat]')?.textContent")
```
Specifically for status changes: scan table rows for inline status dropdowns/checkboxes.

---

## Pattern 3: Stored XSS — Render-View Not Visited (Missed R09, R11, R13)

**Defect type**: XSS payload injected in a form field, but tester checked the LIST view (which escapes HTML) instead of the DETAIL/RENDER view (which uses innerHTML).

**How it was missed:**
- R09: Used `<script>` tag (not event-handler); checked list view only
- R11: Injected correctly, but checked invoice LIST not invoice DETAIL
- R13: Found XSS in reason field (D09 credited) but missed that D05 notes field might be in a different view

**Event-day fix (H-13 required steps)**:
1. Inject `<img src=x onerror="document.title='XSS-CONFIRMED'">` in EVERY free-text field
2. Submit/save
3. Navigate to the DETAIL view explicitly (not list)
4. Check: `page.evaluate("document.title")`
5. Check: `page.evaluate("document.querySelector('[class*=desc],[class*=note],[class*=reason]')?.innerHTML")`
6. Only conclude "no XSS" after checking the detail view with innerHTML verification

---

## Pattern 4: False Positive Discipline — Label/Behavior Equivalences (Spiked R11, R13)

**Defect type**: Filing spec discrepancies that are functionally equivalent or intentional behavior.

**R11 FPs**: "Sent"/"Drafts" vs spec "Outstanding"/"Cancelled" (label synonyms), delete-no-confirm (UX not in spec)
**R13 FPs**: "Meals"/"Travel" vs spec "Food"/"Transport" (functionally equivalent), role visibility (by design), state transitions (by design), label associations (a11y not in scope)

**H-12 strict rule** (do NOT file unless ALL three pass):
1. Spec explicitly states this behavior is required or forbidden
2. The difference is functionally significant (not a synonym rename)
3. The defect category is in scope for this app domain

**R14/R15 performance**: 0 FPs in both rounds after strict enforcement.

---

## Pattern 5: Rounding Discrepancy — Never Tested (R13, would be missed in real event)

**Defect type**: JavaScript `.toFixed(2)` applied per-item then summed produces different result from accurate sum then `.toFixed(2)`.

**Never tested** in any round. Tester explicitly listed as "not deep-verified" in R13.

**Event-day mandatory test (H-19)**:
Submit 3+ expenses/amounts with 3-decimal precision:
- Input: 10.005 + 10.005 + 10.005
- Accurate sum: 30.015 → displayed as 30.02
- JS per-item rounding: 10.01 + 10.01 + 10.01 = 30.03
- If displayed = 30.03, file as High

---

## Summary Table

| Pattern | Missed In | Event-Day Risk |
|---------|-----------|---------------|
| Double-click (ondblclick bypass) | R08, R09, R15 | HIGH — add ondblclick check first |
| Stale aggregate after mutation | R10, R13, R14 | HIGH — H-10 must include status changes |
| XSS render-view not visited | R09, R11, R13 | MEDIUM — H-13 now explicit |
| FP discipline failures | R11, R13 | HIGH — H-12 strict; fixed in R14-R15 |
| Rounding discrepancy | R13 (untested) | MEDIUM — H-19 mandatory for money apps |
