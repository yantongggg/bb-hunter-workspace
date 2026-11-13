# RAPID REFERENCE — Competition Day Cheat Sheet
*Print or pin this tab before 10:00 MYT*

Also open `LIVE_LEDGER.md`. The summary must be assembled from live records,
not reconstructed at the end.

---

## Real Scoring (130 pts)

| # | Criterion | Pts | Your job |
|---|-----------|-----|---------|
| 1 | Test Plan | 20 | Write it in the first 10 min |
| 2 | Test Analysis & Design | 20 | Conditions from brief; test cases with expected results |
| 3 | Test Implementation | 20 | Numbered, reproducible procedures |
| 4 | Test Execution & Bug Reporting | 20 | ISTQB reports, evidence, 0 FPs |
| 5 | Summary Test Report | 20 | Coverage + stats + GO/NO-GO |
| 6 | Non-Functional Testing | 20 | Mobile, keyboard, a11y, perf |
| — | AI use bonus | +5 | Document every Claude interaction |
| — | Exceptional bonus | +5 | — |

**Finding bugs is 1 of 6 criteria.** A great plan + 4 solid reports beats 15 thin ones.

---

## Three-Hour Clock

| When | What |
|------|------|
| T+00–10 | READ brief. MAP pages/roles/objects. Write TEST PLAN (20 pts). Lock charters. |
| T+10–25 | 8–10 conditions, 5 cases, then freeze procedures with UTC time + hash. |
| T+25–100 | Execute P0→P1 charters. Track tests, defects, and minutes by area. |
| T+100–120 | NFR sweep: mobile, keyboard, focus, perf, PII in URL. |
| T+120–140 | Reproduce every candidate. Kill duplicates and unsupported claims. |
| T+140–175 | Build the four-slide stakeholder summary. Protect this time. |
| T+175–180 | Final report audit and submit. |

## Fast Control Loop

- **8 minutes per micro-charter**; continue only with a strong lead.
- **3 minutes per anomaly** to establish oracle, reproduction, control and
  evidence; otherwise park it.
- **Every 20 minutes, 2-minute check**: untested areas, score gaps, overdue
  leads, single highest-value next action.
- Explorer tests; Controller/Reporter logs, drafts and challenges evidence.
- Never have both people explore the same area unless reproducing a Critical or
  High finding.

---

## 10-Minute Test Plan Template

```
Test Plan — [App Name] — 14 Nov 2026 — Team D3stiny

SCOPE
In scope:  [list all pages from brief]
Out of scope: [what you can't test in 3hrs, and why]

RISK RANKING
P0: [area] — [specific risk]
P0: [area] — [specific risk]
P1: [area] — [specific risk]
P1: [area] — [specific risk]
P2: [area] — [specific risk]

TEST CHARTERS
TC-01: Explore [area] using [technique] to discover [risk]
TC-02: Explore [area] using [boundary analysis] to discover [risk]
TC-03: Explore [area] using [error guessing] to discover [risk]
TC-04: Explore NFR (mobile, accessibility, performance) across all pages

EXIT CRITERIA
Stop testing when: 25 minutes remain OR all P0 charters exhausted.
```

---

## Always Test These (Every App)

**State machines**: reach Done without required prerequisites?

**Duplicate submit — in this order**:
1. Inspect click/double-click handlers to identify a lead (not evidence).
2. Record the baseline count; perform a native `dblclick()`; count again.
3. Repeat the native `dblclick()` once; duplication can be intermittent.
4. Run a 50ms two-click control and count persistent records again.
5. A reset/empty-field message after click one does not prove idempotency.
6. File only when one user action produces more than one persistent side effect.

**Quantity boundaries**: 0, -1, blank, max+1 in every numeric field.

**Capacity rules**: party/quantity 1 over the stated limit.

**Past/future dates**: 2020-01-01, boundary/today, and 9999-12-31 in every date
field — including filters/search controls.

**XSS + render-view**: `<img src=x onerror="document.title='XSS-CONFIRMED'">` → save → navigate to **DETAIL/RENDER view** → check `document.title`.

**XSS severity**: single-user = **Medium**. Multi-user shared view = **Critical**.

**Mobile 375px**: `scrollWidth > innerWidth` → overflow.

**Keyboard + focus (two results)**: first record which controls are unreachable
by Tab. Separately, for reachable controls, inspect CSS/computed style and Tab
to each control to verify a visible focus indicator. One result never substitutes
for the other; CSS text alone is only a lead.

**Performance**: time at least three representative actions with
`performance.now()` or Navigation Timing; record milliseconds and environment.

**Stale aggregates**: after EVERY mutation (create, approve, cancel, **status change**) re-check ALL stats.

**PII in URL**: check URL after every form submit with phone/email.

**Email validation**: try `user@` (missing TLD) — should reject.

**Back+resubmit**: Back → re-submit → count records.

---

## FP Prevention — All 3 Must Be True Before Filing

1. ✅ Spec explicitly states this behavior is required or forbidden
2. ✅ The difference is functionally significant (not a label synonym)
3. ✅ The defect category is in scope for this app

**NEVER FILE without an oracle**: role visibility, undocumented state
transitions, label synonyms, UX opinions, or two symptoms of one root cause.
Role, state, and accessibility defects are valid when a stated rule or measurable
barrier is demonstrated.

“Only role X may approve” restricts mutation, not necessarily read-only
visibility. Omission from an allowed-view list is not an explicit deny. Without
`must not see`, `restricted`, `confidential`, or an applicable access policy,
keep visibility as a clarification.

Future-filter acceptance is also a clarification unless an explicit maximum,
semantic contradiction or demonstrated wrong result provides the oracle.

---

## Severity Quick-Decision

```
Data loss / security breach / all users blocked, no workaround?
  → Critical

Core workflow broken for many, workaround exists?
  → High

Friction, subset of users, workaround exists?
  → Medium

Cosmetic, edge case?
  → Low
```

**XSS special rule**: single-user local demo = Medium. Multi-user shared staff/public view = Critical.

**Calibration traps**:
- local/demo self-approval status only = Medium; real payout/irreversible flow = High
- display-only stale/wrong aggregate = Low unless downstream harm is proved
- 375px page overflow hiding core transaction actions/columns = High

---

## Bug Report — 15 Required Fields

1. Title
2. Environment (browser, OS, viewport)
3. Feature
4. Preconditions
5. Test Data
6. Steps to Reproduce
7. Actual Result
8. Expected Result (+ oracle — cite spec)
9. Reproducibility
10. Business Impact
11. Affected Scope
12. Severity
13. Priority
14. Evidence
15. Workaround

**Missing any one → incomplete → penalty.**

Every TP-ID in the execution ledger must map to the pre-execution frozen
procedure set (timestamp + hash); later discoveries use time-stamped `EX-<n>`.
Every procedure needs PASS, FAIL, BLOCKED or NOT RUN.

---

## Summary Report — Winning Four-Slide Format

```
SLIDE 1 — OVERALL APP FEEDBACK
   App quality: [Good/Fair/Poor]
   Recommendation: GO / CONDITIONAL-GO / NO-GO
   Reason + top 3 release risks + key limitation

SLIDE 2 — FEATURE COVERAGE AND EFFORT
   Area | Tests executed | Defects | Minutes | Residual risk

SLIDE 3 — DEFECT STATISTICS
   Total: N (Critical: X, High: Y, Medium: Z, Low: W)
   By type: Functional | Data | Security | Usability | NFR
   Include one compact chart/table

SLIDE 4 — TEST ENVIRONMENT AND LIMITATIONS
   Chrome [version] | desktop 1280px + mobile 375px
   Tested/not tested, constraints, confidence
   AI: Claude — [describe how used — earns +5 pts]
```

---

## ISTQB Terminology

| Use this | Not this |
|----------|----------|
| defect | bug, issue |
| test object | app, system |
| test condition | test idea |
| expected result (cite spec) | should, must |
| exploratory testing | ad hoc |
| test charter | test plan item |
| anomaly | weird behavior |
| severity | how bad |
| oracle | how I know it's wrong |
| test procedure | test script |

---

## AI Use Documentation (+5 pts)

Cite every Claude interaction in your summary:

> *"Used AI to suggest risk-ranked test areas; verified each by executing tests myself."*
> *"Used AI to draft defect report structure; evidence and actual results are my own observations."*
> *"Used AI to perform CSS stylesheet scan for outline:none."*

Never let Claude invent evidence. All observations are yours.

---

## Stop Rules

- 5 min no signal → next charter
- 3 PASS in a row → move on
- Cannot reproduce after 2 tries → HYPOTHESIS, do not file
- 25 min left → STOP exploration, start summary
