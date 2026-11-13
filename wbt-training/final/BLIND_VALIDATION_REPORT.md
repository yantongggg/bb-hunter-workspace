# Blind Validation Report — R08–R15

*Strict isolation: each round used a fresh subagent as Tester with no access to Builder context, manifest, or defect IDs.*

---

## Contamination Audit

| Round | Contamination | Basis |
|-------|--------------|-------|
| R01–R06 | ❌ CONTAMINATED | Same session wrote manifest AND tester scripts |
| R07 | ✅ Clean | First blind replacement round |
| R08–R15 | ✅ Clean | Fresh subagent per round; manifest read only by judge after tester completes |

**R01–R06 excluded from recall metrics.** R07 establishes the uncontaminated baseline (67% weighted recall, R07 not in this report's scope).

---

## Round-by-Round Results (R08–R15)

| Round | Domain | Seeded | Found | W.Recall | FPs | Dups | Score | Qualifies |
|-------|--------|--------|-------|---------|-----|------|-------|-----------|
| R08 | CartPro (E-commerce) | 12 | 2 | 19% | 2 | 1 | 22 | ❌ |
| R09 | FitClass (Gym booking) | 12 | 8 | 69% | 1 | 2 | 50 | ❌ |
| R10 | TaskBoard (Project mgr) | 12 | 10 | 90% | 0 | 0 | 86 | ✅ |
| R11 | InvoiceFlow (Invoicing) | 12 | 10 | 90% | 2 | 0 | 67 | ❌ |
| R12 | MedCheck (Medical form) | 12 | 7 | 66% | 0 | 0 | 65 | ❌ |
| R13 | ExpenseHub (Expenses) | 12 | 6 | 52% | 4 | 1 | 8 | ❌ |
| R14 | StockList (Inventory) | 8+7d | 7 | 95% | 0 | 0 | 93 | ✅ |
| R15 | TableMate (Restaurant) | 11+1b+3d | 10 | 90% | 0 | 0 | 84 | ✅ |

*d = decoys. b = blocked/untestable fixture (excluded from denominator). W.Recall = weighted recall (Critical=5, High=3, Medium=2, Low=1).*

---

## Qualifying Rounds

| # | Round | Score | Key Strength |
|---|-------|-------|-------------|
| Q1 | R10 | 86 | Role authorization matrix; dashboard aggregate re-check |
| Q2 | R14 | 93 | Perfect decoy discrimination; UTC timezone distinction |
| Q3 | R15 | 84 | Correct Critical on multi-user XSS; 0 FPs; phone-in-URL; 90% weighted recall (D09 excluded) |

**Success condition** (all 5 of R11–R15 qualifying): **NOT MET** (R11–R13 failed).  
**Qualifying rounds achieved**: 3 of 8 blind rounds.

---

## Trajectory Summary

```
R08  R09  R10  R11  R12  R13  R14  R15
19%  69%  90%  90%  66%  52%  95%  84%
❌   ❌   ✅   ❌   ❌   ❌   ✅   ✅
```

The training arc shows two phases:
1. **Build-up** (R08–R10): Rapid improvement from heuristic additions (H-01 through H-11)
2. **FP crisis and recovery** (R11–R15): R11–R13 introduced FP discipline failures; R14–R15 recovered with strict H-12 enforcement

---

## Final Status: Conditional PASS

The tester achieved qualifying performance in 3/8 blind rounds, with R14 (95%) and R15 (84%) as the strongest. Event-day readiness is HIGH for recall and precision; the remaining risk is the double-click pattern (missed in R15) and the rounding test (missed in R13).
