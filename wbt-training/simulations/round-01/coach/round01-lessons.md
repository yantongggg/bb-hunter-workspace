# Round 01 — Coach Report: E-commerce

## Score: 61/100

## Findings Summary
| Found | Missed | False Positives | Recall | Precision |
|-------|--------|-----------------|--------|-----------|
| 7 | 5 | 0 | 58% | 100% |

## Critical Misses This Round

### 1. Checkout duplicate (D06 + D07) — HIGHEST PRIORITY FIX
Both Double-click and Back+Resubmit payment bugs were NOT tested. These are:
- Easy to find (< 2 min each)
- High severity (financial: user charged twice)
- Reproduced in desktop viewport with simple browser steps

**Root cause**: No test charter covered "browser Back after confirmation" or "rapid double-click on submit".

**Fix**: Add these two test cases to EVERY checkout scenario:
```
TC-CHECKOUT-DUPCHECK:
  1. Complete checkout to confirmation page
  2. Press browser Back
  3. Click Place Order again — observe: duplicate order?

TC-CHECKOUT-DBLCLICK:
  1. Fill checkout form completely
  2. Double-click Place Order rapidly (< 500ms)
  3. Check order count — was it doubled?
```

### 2. Script errors preventing 3 findings
Playwright `triple_click` does not exist on Locator. Use:
```python
input.click()
input.fill('')   # or
page.keyboard.press('ctrl+a')
input.type('new_value')
```

## What Went Well
- Coupon stacking found immediately (correct methodology: test with two different coupons)
- Accessibility check systematic (DOM inspection, not just visual)
- Decoy correctly handled: empty search was observed and NOT filed
- Zero false positives

## Lessons for Round 02

1. **Always test Back button after any form submission** — add to base charter
2. **Always test double-click on primary action buttons** — add to base charter
3. **Record mobile overflow finding at detection point** — don't wait for later steps
4. **Use page.fill() not triple_click** — fix Playwright patterns
5. **Test specific test data products by name** (Blue Jeans XS, Winter Jacket $1.05) rather than iterating — faster and more reliable
6. **Add quantity boundary to every numeric input charter** — zero, negative, max+1

## Playbook Updates
Added to WBT_PLAYBOOK.md:
- Section 3: "Checkout duplicate test" added to High-ROI areas
- Section 4 Stop Rules: "Mobile overflow: log finding at scrollWidth check, don't defer"
