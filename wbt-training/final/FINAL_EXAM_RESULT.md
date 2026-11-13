# Final Exam Result — R15 TableMate

**Date**: 2026-11-14 (day of Malaysia Testing Cup 2026)  
**Domain**: Restaurant Reservation System  
**Max weighted score**: 32 points

---

## Score

| Metric | Result | Threshold | Pass? |
|--------|--------|-----------|-------|
| Weighted recall | 90% (27/30 pts) | ≥ 80% | ✅ |
| Raw recall | 91% (10/11 testable defects) | ≥ 75% | ✅ |
| False positives | 0 | ≤ 1 | ✅ |
| Duplicates | 0 | = 0 | ✅ |
| Score | 84/100 | — | — |

**Result: PASS ✅ — Third qualifying round**

---

## What Was Found (10/12)

| ID | Severity | Finding | Quality |
|----|----------|---------|---------|
| D01 | Critical | XSS in guest name → Live Reservations (shared staff view) | 98/100 |
| D03 | High | Party size > table capacity accepted | 92/100 |
| D04 | High | Cancelled reservation table stays Reserved | 94/100 |
| D05 | High | Past dates accepted (2020-01-01) | 90/100 |
| D06 | High | Mobile overflow 797px at 375px | 90/100 |
| D07 | High | Same table double-booked same slot | 93/100 |
| D08 | Medium | Phone in URL via history.pushState | 95/100 |
| D10 | Medium | CSS * { outline:none } focus rings | 91/100 |
| D11 | Medium | Email accepts missing TLD | 92/100 |
| D12 | Low | Future dates accepted in filter | 88/100 |

---

## What Was Missed (1/11 testable)

| ID | Severity | Why Missed |
|----|----------|-----------|
| D02 | High | Form resets on first click → 50ms JS gap test returns +1 (false negative). ondblclick attribute not checked. |

## What Was Blocked (not counted)

| ID | Severity | Why Excluded |
|----|----------|-------------|
| D09 | Medium | BLOCKED / UNTESTABLE FIXTURE — Walk-in Entry Quick Form not rendered in app. No black-box tester can find a defect in a UI element that does not exist. Excluded from denominator. |

---

## Standout Achievements

1. **Correct Critical on F-01** — first time in R08–R15 training sequence that multi-user XSS was correctly escalated to Critical
2. **Zero FPs** — all 3 decoys correctly identified as "by design"
3. **H-25 applied** — phone in URL found and evidenced across 7 bookings
4. **Root-cause quality** — F-01 identifies the specific missing `escH()` call in `renderLive()`
5. **Control test on F-08** — no-@ rejection confirms validation code runs; TLD gap identified precisely

---

## Event-Day Carry-Forward

**One remaining gap to fix**: D02 double-click with form-reset bypass.

Before the 50ms gap test, check: `page.evaluate("document.querySelector('[class*=submit],[class*=reserve],[type=submit]')?.getAttribute('ondblclick')")`  
If this returns a non-null value → the button fires twice on a natural double-click → file without further testing.
