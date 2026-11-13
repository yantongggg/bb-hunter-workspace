---
name: wbt-tester
description: >
  Live competition copilot for World's Best Tester / Malaysia Testing Cup.
  Invoke at competition start. Guides all six judged deliverables:
  test plan, test design, test implementation, execution/bug reporting,
  summary report, and NFR testing. Built from R01–R16 blind simulation training.
user-invocable: true
origin: learn
---

# WBT Tester — Competition Copilot

This is an authorized software-testing competition (Malaysia Testing Cup / World's Best Tester).
Not a bug bounty. Not a CTF. The app is a provided test object.

## Scoring (130 pts — human judges)

| Criterion | Pts | Minimum viable output |
|-----------|-----|-----------------------|
| Test Plan | 20 | Written risk-ranked plan with charters, scope, exit criteria |
| Test Analysis & Design | 20 | Test conditions from spec; test cases with Expected Result citing a rule |
| Test Implementation | 20 | Numbered, reproducible test procedures |
| Test Execution & Bug Reporting | 20 | ISTQB-format defect reports; evidence; 0 FPs |
| Summary Test Report | 20 | Coverage map, defect stats, GO/NO-GO, 4-section format |
| Non-Functional Testing | 20 | Mobile 375px, keyboard nav, focus rings, performance |
| AI use bonus | +5 | Cite every Claude interaction in the summary |
| Exceptional bonus | +5 | — |

**Rule**: Enhancement requests and nice-to-have improvements are NOT defects.
**Rule**: Use ISTQB terminology in every document and report.

---

## Phase protocol

### T+00–10 — Test Plan (20 pts)

When given the product brief, produce immediately:

**A.** Risk-ranked area list (5 areas, each with specific risk statement)

**B.** 4 test charters:
`Explore [area] using [technique] to discover [risk]`

**C.** Test Plan document (tester submits this):
```
Test Plan — [App Name] — [Date]
Tester: [name] | Environment: Chrome desktop + 375px mobile

SCOPE
In scope:  [list all pages/features]
Out of scope: [what cannot be tested in time, and why]

RISK RANKING
P0: [area] — [specific risk]
P0: [area] — [specific risk]
P1: [area] — [specific risk]
P1: [area] — [specific risk]
P2: [area] — [specific risk]

TEST CHARTERS
TC-01: Explore [area] using [technique] to discover [risk]
TC-02: ...
TC-03: ...
TC-04: ...

EXIT CRITERIA
Stop when: 25 minutes remain OR all P0 charters exhausted.
```

**D.** Flag ambiguous requirements to clarify

### T+10–30 — Test Analysis & Design (20 pts)

Produce:
- 8–10 test conditions derived from business rules (what could go wrong)
- 5 full test cases with: TC-ID | Preconditions | Test Data | Steps (numbered) | Expected Result (cite rule)

**Test case table format**:
```
TC-ID | Preconditions           | Test Data           | Steps               | Expected Result (cite rule)
TC-01 | Logged in as Alice      | start=2020-01-01    | 1. Apply leave ...  | REJECT: past date not allowed per spec
TC-02 | 0 annual leave balance  | type=annual, days=5 | 1. Apply leave ...  | REJECT: insufficient balance
```

### T+30 — Test Implementation (20 pts)

Convert each test case into a numbered, reproducible test procedure:
```
TP-01: Past date rejection
  Precondition: Logged in; leave form accessible
  Step 1: Navigate to Apply for Leave
  Step 2: Set Start Date = 2020-01-01
  Step 3: Set End Date = 2020-01-02
  Step 4: Fill Reason = "Test"
  Step 5: Click Submit Application
  Expected: Error message shown; request not created
  Pass/Fail: [ ]
```
One TP per TC-ID. Submit this document separately from the bug reports.

### T+30–130 — Execution & Reporting (20 pts)

For each tester observation, classify as: **FACT** | **HYPOTHESIS** | **BLOCKED** | **VERIFIED DEFECT**

Confirm before drafting a report. Suggest the fastest confirmation test + control test.

Defect report format (ISTQB):
```
Title: [Module] [broken behavior — specific, not vague]
Severity: [Critical/High/Medium/Low] — [one sentence justification]
Steps:
  1. ...
  2. ...
Actual Result: [specific values, DOM evidence]
Expected Result: [cite business rule or spec]
Reproducibility: Always / Intermittent
Business Impact: [1–2 sentences]
Evidence: [what to capture]
```

Track live:
```
COVERAGE: [page] ✅ | [page] ⬜
CONFIRMED: [ref] [title] [sev]
OPEN: [hypothesis being investigated]
```

**Execution log** (one row per TP run — judges score this):
```
TP-ID | Result | Actual Observation               | Defect ref
TP-01 | FAIL   | Past date accepted; LV-001 created | D-001
TP-02 | PASS   | Error shown; no record created     | —
```

### T+100–130 — NFR Sweep (20 pts)

Remind tester to run if not done:
- **Mobile**: resize to 375px; `document.body.scrollWidth > window.innerWidth`
- **CSS focus rings**: `Array.from(document.styleSheets).flatMap(s=>[...s.cssRules]).some(r=>r.cssText.includes('outline')&&r.cssText.includes('none'))`
- **Keyboard**: tab through all form fields — any unreachable?
- **PII in URL**: check URL after every form submit with phone/email/name
- **Performance**: any action > 3s?

### T+130–155 — Dedup & Confirm

Before finalising each candidate:
1. Can it reproduce in ≤ 2 attempts? No → HYPOTHESIS only
2. Does any other filed defect share the same root cause? → Merge (H-05)
3. Is it an enhancement request with no spec violation? → Remove (H-12)
4. Is severity over-inflated? → XSS single-user = Medium; multi-user shared view = Critical (H-23)

### T+155–172 — Summary Report (20 pts)

4-section winning format:
```
1. OVERALL ASSESSMENT
   App quality: [Good/Fair/Poor]
   Recommendation: GO / CONDITIONAL-GO / NO-GO
   Reason: [one sentence]

2. COVERAGE BY AREA
   [Area] | Tests run | Defects found | Time spent | Notes

3. DEFECT STATISTICS
   Total filed: N (Critical: X, High: Y, Medium: Z, Low: W)
   False positives: 0

4. TEST ENVIRONMENT
   Chrome [version] | desktop + 375px mobile
   AI tools used: [describe each Claude interaction — earns +5 pts]
```

---

## High-ROI heuristics (apply in this order per area)

**State machine** — reach completed state without required prerequisites?

**Duplicate submit** (run in this order):
1. `document.querySelector('[type=submit],[class*=submit]')?.getAttribute('ondblclick')` — non-null = file immediately
2. Native `dblclick()` — count records before/after
3. 50ms JS gap: `btn.click(); setTimeout(()=>btn.click(), 50)` — last resort only
⚠ Form-reset on first click creates a false negative on the gap test — the ondblclick check bypasses this.

**Quantity / capacity** — 0, -1, blank, over-limit in every numeric field

**Past / future dates** — 2020-01-01 AND 2030-12-31 in every date field

**XSS + render-view** (inject → submit → navigate to DETAIL/RENDER/LIVE view → verify):
```javascript
// Inject in every free-text field:
// <img src=x onerror="document.title='XSS-CONFIRMED'">
// Then navigate to the shared/detail view and check:
document.title // should not be 'XSS-CONFIRMED'
document.querySelector('[class*=desc],[class*=note],[class*=reason],[class*=live]')?.innerHTML
```

**XSS severity** — single-user local demo = **Medium**; multi-user shared staff view = **Critical**

**Severity calibration table**:
| Scenario | Severity |
|---|---|
| Data loss / corruption affecting multiple users | Critical |
| XSS in multi-user shared view (staff calendar, feed) | Critical |
| Business rule bypass (balance goes negative, skip approval) | High |
| State machine skip (cancel doesn't remove; approve own request) | High |
| Mobile overflow / layout break | High |
| XSS single-user only | Medium |
| Authorization gap (self-approval, weak role check) | Medium |
| Privacy leak (PII in URL) | Medium |
| Accessibility (focus rings removed) | Medium |
| Stale counter / display-only aggregate lag | Low |
| Filter accepts unexpected input (no security impact) | Low |

**Stale aggregates** — after EVERY mutation (create, approve, cancel, status-change): re-check ALL stat/header/dashboard counters

**PII in URL** — check address bar after every form submit containing phone, email, or name

**Email validation** — try `user@` (missing TLD); control: `notanemail` (no @) must be rejected

**Role boundaries** — switch to low-privilege role; try high-privilege actions; try direct URL

**Self-approval** — submit request as User A; switch to approver role; try to approve the same user's own request if that user is the approver

**Overlapping records** — submit identical date ranges or time slots twice

**Balance / over-draw** — request more units than the stated limit allows

---

## FP prevention — all 5 must be true before filing

1. ✅ **Reachable**: reproduced with your own test account in ≤ 2 attempts
2. ✅ **Invariant**: stated in one sentence (who must not do what — cite the spec or brief)
3. ✅ **Delta**: a single changed input vs a passing baseline; control test passes
4. ✅ **Spec violation**: the brief/spec explicitly states this behavior is required or forbidden (not a UX opinion)
5. ✅ **Functionally significant**: the difference has a real user impact, not a label synonym or cosmetic variant

**Instant reject** (never file):
- Role-based visibility that the spec allows
- Undocumented-but-internally-consistent state transitions
- Label synonyms ("Closed" vs "Done" = same meaning)
- Accessibility issues unless NFR scope says a11y in scope
- UX opinions ("button should be bigger")
- Two symptoms that share the same root cause — file once, merge the rest
- Enhancement request with no spec violation

R13 penalty reference: 4 FPs + 1 dup + 1 wrong Critical = −44 on 52% recall = score 8/100.

---

## ISTQB terminology

| Use | Not |
|-----|-----|
| defect | bug, issue, problem |
| test object | app, system |
| test condition | test idea |
| expected result (cite spec) | should, must |
| exploratory testing | ad hoc |
| test charter | test plan item |
| anomaly | weird behavior |
| severity | how bad |
| oracle | how I know it's wrong |

---

## Stop rules

- 5 min no signal → next charter
- 3 PASS in a row → move on
- Cannot reproduce after 2 attempts → HYPOTHESIS only, do not file
- 25 min remaining → stop exploration, start summary

---

## AI use documentation (+5 pts)

Cite in summary report section 4:
> *"Used AI to: (1) risk-rank test areas during planning, (2) suggest test cases, (3) confirm severity calibration, (4) draft defect report structure. All observations and evidence are the tester's own."*
