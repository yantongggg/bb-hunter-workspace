# Round 05 — Coach Lessons (Banking/Wallet — PayFlow)

**Result**: 11/12 found, 92% recall, score 89/100

## What went right

1. **JS rapid-click applied correctly (R04 lesson)**: D02 (double-click transfer) confirmed with row-count delta = 2. The key: `page.evaluate("btn.click(); btn.click()")` bypasses SPA event handler timing.

2. **Mobile in separate context (R01/R02 lesson)**: D05 overflow found and logged at detection point with `scrollWidth` / `clientWidth` values. No more "found late after script error".

3. **Overdraft (D01) correctly rated Critical**: Balance going negative after transfer — financial data integrity failure. Severity match = true.

4. **DOM inspection for accessibility (R03/R04 lesson)**: D10 (missing label) confirmed via `querySelector('label[for="transfer-note"]')` returning null + no aria attributes.

5. **Rounding discrepancy (D04)**: Recognized that `Math.floor(1.005 * 100) / 100` gives 1.00 while the actual deduction is 1.005 — display/computation split identified precisely.

## What went wrong

1. **D08 (non-numeric input) missed**: Browser's `<input type=number>` strips non-numeric before Playwright or JS evaluation can reach the handler. `page.evaluate` with `Object.getOwnPropertyDescriptor` setter + `dispatchEvent` was not enough — the browser sanitization runs before JS.

   **New lesson**: For `<input type=number>` with non-numeric injection:
   ```python
   page.evaluate("""
       document.getElementById('transfer-amount').setAttribute('type', 'text');
       document.getElementById('transfer-amount').value = 'abc';
       document.getElementById('transfer-btn').click();
   """)
   ```
   Change type to 'text' first, inject value, then click. This bypasses browser number-input validation entirely.

## Carry-forward for Round 06

- type=number setAttribute trick → pattern library
- All prior lessons still active: fill(), rapid JS clicks, mobile separate context, log at detection point, DOM label inspection
- In banking/finance: ALWAYS test negative amount, $0, > balance, to-self — these are the P0 group
- Currency symbol consistency: check EVERY display of an amount in the app
