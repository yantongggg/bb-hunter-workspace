---
name: wbt-tester
description: >
  Live competition copilot for World's Best Tester / Malaysia Testing Cup.
  Invoke at competition start. Guides all six judged deliverables:
  test plan, test design, test implementation, execution/bug reporting,
  summary report, and NFR testing. Built from R01–R18 blind simulation evidence and
  an independently reviewed speed–accuracy protocol.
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
| Summary Test Report | 20 | Coverage, effort, defect stats, decision, four slides |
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
Stop exploration at T+140 OR when all P0 charters are exhausted.
```

**D.** Flag ambiguous requirements to clarify

### T+10–25 — Test Analysis & Design (20 pts)

Produce:
- 8–10 test conditions derived from business rules (what could go wrong)
- 5 full test cases with: TC-ID | Preconditions | Test Data | Steps (numbered) | Expected Result (cite rule)

**Test case table format**:
```
TC-ID | Preconditions           | Test Data           | Steps               | Expected Result (cite rule)
TC-01 | Logged in as Alice      | start=2020-01-01    | 1. Apply leave ...  | REJECT: past date not allowed per spec
TC-02 | 0 annual leave balance  | type=annual, days=5 | 1. Apply leave ...  | REJECT: insufficient balance
```

### T+25 — Test Implementation (20 pts)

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

Before execution, assign a TP-ID to every planned run and freeze the procedure
set with a UTC timestamp plus file hash (or a read-only export). Do not
retroactively call an improvised run "prewritten". A useful test discovered
during execution may be added as `EX-<n>` with its creation time and marked
exploratory. Before submission, require a one-to-one ledger audit: every
execution-log TP/EX-ID must map to its frozen or time-stamped procedure, and
every procedure must have a result or an explicit NOT RUN reason.

### T+25–100 — Core Execution & Reporting (20 pts)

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

Track live in the competition ledger:
```
COVERAGE: [page] ✅ | [page] ⬜
CONFIRMED: [ref] [title] [sev]
OPEN: [hypothesis being investigated]
```

Use eight-minute micro-charters. For each anomaly, allow three focused minutes
to establish an oracle, reproduction, control and evidence; otherwise park it.
Every 20 minutes, spend no more than two minutes identifying untested areas,
score gaps, overdue leads and the single highest-value next action.

**Execution log** (one row per TP run — judges score this):
```
TP-ID | Result | Actual Observation               | Defect ref
TP-01 | FAIL   | Past date accepted; LV-001 created | D-001
TP-02 | PASS   | Error shown; no record created     | —
```

### T+100–130 — NFR Sweep (20 pts)

Run all of these — they frequently hold High and Medium defects:

**Mobile** (375px):
```javascript
// Step 1 — body-level overflow
document.body.scrollWidth > window.innerWidth

// Step 2 — table / card containers (body may NOT show overflow even when inner wraps do)
document.querySelector('.table-wrap,.leave-wrap,.exp-wrap,[class*=wrap],[class*=scroll]')
  ?.scrollWidth > window.innerWidth
```
Both checks required. If the table is inside a named wrapper, the body may NOT scroll even when the
table overflows — always check the wrapper directly (R16 miss: `.leave-wrap` 680px min-width).

**CSS focus rings**:
```javascript
// Quick structural scan — any outline:none? Then keyboard-verify each hit
Array.from(document.styleSheets).flatMap(s=>{try{return[...s.cssRules]}catch(e){return[]}})
  .filter(r=>r.selectorText?.includes(':focus')&&r.style?.outline==='none')
  .map(r=>r.selectorText)
```
CSS absence alone is a lead — keyboard-tab to the control and confirm no visible replacement
indicator exists before filing. Severity = Medium.

**Keyboard nav**: tab through all form fields — any unreachable? Any tab-order skip?

**PII in URL**: check address bar after every form submit containing phone, email, name, or ID.
Also check response URLs: `location.href` after submit.

**Performance**: any action > 3s?

**R18 NFR closure gates**:

- **Keyboard reachability**: record the Tab sequence and separately identify any interactive control that cannot receive keyboard focus.
- **Visible focus**: for reachable controls, use styles only as a lead, then Tab to the control and capture the visible replacement indicator. Reachability and focus visibility are two independent results; one does not close the other.
- **Performance measurement**: measure at least three representative actions with `performance.now()` or Navigation Timing and record milliseconds, action and environment. "Feels fast" is not a result.
- **Future-date oracle**: test forms, filters and search controls. Future-filter acceptance is a clarification unless an explicit maximum, semantic contradiction or demonstrated harm supplies the oracle.

**Aria / color-only indicators** (accessibility — R12):
```javascript
// Date picker aria-hidden — check parent containers, not just top-level widget
document.querySelector('[class*=date],[class*=picker]')?.getAttribute('aria-hidden')
document.querySelectorAll('[aria-hidden=true]').length  // compare: too many = containers hidden

// Color-only required field asterisk — check ::before pseudo-element
getComputedStyle(document.querySelector('label[for]'), '::before').content
// If content = '"*"' and color is red but no text label = colorblind inaccessible
```

**Grid at 768px** (R12):
```javascript
// Section heading must span full width — check gridColumn
getComputedStyle(document.querySelector('h2,h3,[class*=section]')).gridColumn
// Expected: "1 / -1" or spanning value; "1" alone = only-first-column = layout defect
```

**Select truncation** (R12):
```javascript
// Options cut off without title attribute = screen-reader / mouse-hover inaccessible
document.querySelectorAll('select option').forEach(o=>{
  if(o.textContent.trim().length > 20 && !o.closest('select').title)
    console.warn('Truncation candidate:', o.textContent)
})
```

**sessionStorage persistence** (R12):
Fill every multi-step form, navigate away (browser Back), return — verify fields retained their
values. Loss = Low–Medium depending on effort to re-enter.

### T+120–140 — Dedup & Confirm

Before finalising each candidate:
1. Can it reproduce in ≤ 2 attempts? No → HYPOTHESIS only
2. Does any other filed defect share the same root cause? → Merge (H-05)
3. Is it an enhancement request with no spec violation? → Remove (H-12)
4. Is severity over-inflated? → XSS single-user = Medium; multi-user shared view = Critical (H-23)

### T+140–175 — Four-Slide Summary Report (20 pts)

Stakeholder-readable winning format:
```
SLIDE 1 — OVERALL APP FEEDBACK
   App quality: [Good/Fair/Poor]
   Recommendation: GO / CONDITIONAL-GO / NO-GO
   Reason + top 3 release risks + key limitation

SLIDE 2 — FEATURE COVERAGE AND EFFORT
   [Area] | Tests executed | Defects | Minutes | Residual risk

SLIDE 3 — DEFECT STATISTICS
   Total filed: N (Critical: X, High: Y, Medium: Z, Low: W)
   Type distribution: Functional | Data | Security | Usability | NFR
   Add one compact graph/table.

SLIDE 4 — TEST ENVIRONMENT AND LIMITATIONS
   Chrome [version] | desktop + 375px mobile
   Tested/not tested | constraints | confidence
   AI tools used: [describe each verified AI contribution — earns +5 pts]
```

---

## High-ROI heuristics (apply in this order per area)

### H-01 — Duplicate submit

Run in this order:

1. Inspect click/double-click handlers to identify a lead, never as proof.
2. Record the persistent baseline count.
3. Use a native double-click and count records/transactions before and after.
4. Repeat the native double-click once because duplication may be intermittent.
5. Run a 50ms two-click control and count persistent side effects again.
6. A form-reset message after the first click does **not** close the lead. Mark PASS only after both native trials and the timing control produce a delta of at most one; handler attributes alone remain non-finding evidence.

Also test Back-button resubmit after a successful form. Severity is High only for a confirmed duplicate durable effect; otherwise do not file a duplicate-submit defect.

---

### H-02 — State machine (skip prerequisites)

Reach the completed/approved state without required prerequisites?
- Skip approval step: open approved-record URL directly while only Pending
- Skip balance check: apply for more than available
- Skip role gate: low-privilege user tries privileged URL directly

---

### H-03 — Cancel cross-check

After every CANCEL / DELETE / REJECT action: navigate to EVERY other view that shows that record
(calendar, dashboard, shared feed, team overview, audit log) and confirm the record is gone.
A cancelled record appearing as approved in a shared calendar/feed = **High**.

---

### H-04 — Quantity / capacity

0, -1, blank, over-limit in every numeric field. Test per-type limits explicitly even when
displayed balance > limit (a "max 3 days" label is a business rule — test it).
Duplicate manifestations of the same root cause → merge into ONE report with two STR examples.

---

### H-05 — Past / future dates

```
Form fields: 2020-01-01 AND 9999-12-31 in EVERY date input (past and future)
Filter fields: also 9999-12-31 — MANDATORY
```

**Filter no-max check** (R16/R17 persistent miss — 3 rounds in a row):
```javascript
// Run on every filter date input:
document.querySelector('input[type=date]')?.getAttribute('max')
// null → test with 9999-12-31 → if accepted with no error → Low defect
// A filter with no upper bound accepts nonsensical future queries.
```
Test every date-bearing surface, including filters and search controls. Both form AND filter fields — do not skip filter fields.

---

### H-06 — XSS + render-view

Inject in every free-text field, then navigate to the DETAIL / RENDER / SHARED / LIVE view:
```javascript
// Payload (use event handler, NOT script tag — innerHTML strips script but fires onerror):
// <img src=x onerror="document.title='XSS-CONFIRMED'">

// After navigating to the detail/shared view:
document.title  // should NOT be 'XSS-CONFIRMED'
document.querySelector('[class*=desc],[class*=note],[class*=reason],[class*=live]')?.innerHTML
```
If the DETAIL view is never visited, XSS will not trigger — always visit it (R11 miss: detail view skipped).
One finding per root cause — if the same un-escaped field renders in multiple views, file once with
both locations as evidence (R09).

**XSS severity**: single-user local demo = **Medium**; multi-user shared staff view (calendar, feed, dashboard) = **Critical**.

---

### H-07 — Stale aggregates

After EVERY mutation (create, approve, cancel, reject, status-change, delete):
immediately re-check ALL stat headers, dashboard counters, and total/balance displays.
Stale display-only aggregate = **Low** (never Medium). (R16 calibration trap)
After state-machine tests (archived project creation), also re-check dashboard active counts. (R10)

---

### H-08 — PII in URL

Check address bar after every form submit containing phone, email, name, or ID.
Also check: `location.href` after submit; network tab URL for GET parameters.
PII exposed in URL = **Medium**. (R04, R15)

---

### H-09 — Email validation

Try `user@` (missing TLD) — should be rejected.
Control: `notanemail` (no @) must also be rejected.
If `user@` is accepted = Medium.

---

### H-10 — Role boundaries

Switch to low-privilege role; try high-privilege actions; try direct URL to privileged resource.
XSS via shared view in multi-user context = **Critical**.

---

### H-11 — Self-approval

Submit request as User A; switch to approver role that is ALSO User A; try to approve own request.
Severity = **Medium** (authorization gap), **NEVER Critical**, **NEVER High**. (R16 calibration trap)

---

### H-12 — FP discipline (H-12 strict)

**Never file** without passing all five FP gates (see FP section below).
**Always skip**:
- Role-based visibility the spec allows
- Undocumented-but-internally-consistent state transitions (R11)
- Label synonyms ("Closed" vs "Done" = same meaning) (R11, R13)
- Accessibility claims with no demonstrated barrier (R12 — source text alone is not enough)
- UX opinions without spec citation
- Two symptoms sharing one root cause — file once (R09, R13)
- Enhancement request with no spec violation

---

### H-13 — Overlapping records

Submit identical date ranges or time slots twice. Concurrently in two tabs for booking conflicts. (R02)

---

### H-14 — Concurrent booking (two tabs)

Open the same booking slot in two browser tabs simultaneously; submit both. (R02)
Only one slot should be allocated — second submit should be rejected.

---

### H-15 — Special characters in text inputs

Try `<script>`, `'OR 1=1--`, `%00`, `../`, `";DROP TABLE` in every free-text field. (R02)
Filed as Medium (input validation bypass) if accepted and reflected unsanitized.

---

### H-16 — Non-member data isolation

Switch to a user who is NOT assigned to a project/team/record; verify they cannot see or access it. (R03)
Direct URL bypass attempt.

---

### H-17 — Type=number bypass

For `input[type=number]` fields: use JS to change type before injecting non-numeric. (R05)
```javascript
let f = document.getElementById('fieldId');
f.setAttribute('type', 'text');
f.value = 'abc';
// Now submit — server must still validate
```

---

### H-18 — Idempotency / promo codes

Apply the same coupon or promo code twice in the same session. (R08)
Submit the same checkout/order twice (also test with Back button after success page). (R08)
Expected: second application rejected or no double-discount applied.

---

### H-19 — Rounding (money apps)

For any app handling money: test multiply / divide scenarios that produce fractions. (R13)
Example: 3 items at $1.33 each = $3.99, not $4.00.
Rounding discrepancy = **Medium** (financial impact).

---

### H-20 — Category / status initial state

For every select/dropdown with status or category options: test each option, not just the default. (R13)
Example: "Other" category may auto-approve when "Transport" requires manager sign-off.

---

### H-21 — Pagination off-by-one

If the list has pagination: create enough items to fill 3 pages; verify the first item of page 3
is the correct record (not duplicated from page 2, not skipped). (R13)

---

### H-22 — Focus ring (CSS scan then keyboard-verify)

```javascript
// Find rules that remove focus outline:
Array.from(document.styleSheets).flatMap(s=>{try{return[...s.cssRules]}catch(e){return[]}})
  .filter(r=>r.selectorText?.includes(':focus')&&r.style?.outline==='none')
  .map(r=>r.selectorText)
```
CSS absence alone is NOT enough — keyboard-tab to each matching control and confirm no visible
replacement ring exists (custom box-shadow counts as a valid ring). (R13)
If truly missing: **Medium**.

---

### H-23 — XSS severity calibration

| Context | Severity |
|---|---|
| Single-user local demo / only you can see it | **Medium** |
| Multi-user shared staff view (team calendar, feed, dashboard) | **Critical** |

---

### H-24 — Role-switch audit log

Mid-session: switch role, perform an action (approve, delete, create), then verify audit log
attributes the action to the correct account — not "undefined" or the previous role. (R10)

---

### H-25 — Phone / ID in URL

Specifically check for phone numbers, national IDs, and SSNs in URL after any profile / appointment
/ patient form submit. (R15)

---

### H-26 — Inline status toggle scan

Scan table rows for clickable status badges, toggle buttons, or inline controls. (R14)
These are easy to miss during top-level navigation. After toggling status of a row item:
re-check all header/summary counts (H-07 stale aggregate).

---

### H-27 — Mobile: test EVERY page (not just landing)

At 375px: navigate to every page, not just the main view. (R08)
Overflow in secondary pages (expense detail, leave history, admin panel) is commonly missed.

---

### H-28 — Compound refund budget

After any partial refund, do **not** reset the object. Exercise each remaining terminal action
(child cancel, parent cancel, full refund, sold out, void) and sum the durable ledger movements.

```text
refund budget = captured amount - all prior refunds
assert next refund <= refund budget
assert sum(all refunds) <= captured amount
```

Control: run the same terminal action on a fresh payment with no prior refund. A later action that
reuses the original amount can over-credit even when every individual screen looks plausible.

### H-29 — Parent/child race plus forbidden follow-up

Race two different actions that converge on the same child (for example diner cancel vs kitchen
sold out). Then inspect the parent, child, balance/ledger, queue and both role-specific views.
Finally attempt one safe action that finality should forbid, such as Start cooking after refund.

The defect is the forbidden durable state or accepted follow-up — not two HTTP successes. A parent
that says Complete while a refunded child remains actionable is a Critical money/state-integrity lead.

### H-30 — Inclusive and discontinuous boundaries

For `at most N`, test N-1, N and N+1. For rollover rules, test the exact predecessor and successor
(for example 999 → 001). For non-contiguous ranges, test every segment edge and an interior control;
the server may be using numeric ranges instead of the stored category or service type.

### Live competition provenance

H-28 through H-30 were added after the authorized Meja Marmar competition run on 2026-11-14.
Their reusable records are `TECH-COMPOUND-REFUND-BUDGET`,
`TECH-CROSS-RECORD-FINALITY-RACE`, and `TECH-BOUNDARY-OFF-BY-ONE`. The source submissions remain
`submitted-not-adjudicated`; this provenance does not convert them into judge-accepted findings.

---

## Severity calibration table

| Scenario | Severity |
|---|---|
| Data loss / corruption affecting multiple users | Critical |
| XSS in multi-user shared view (staff calendar, feed) | Critical |
| Business rule bypass (balance goes negative, skip approval) | High |
| State machine skip (cancel doesn't remove; approve skips prereq) | High |
| Mobile layout makes a core action unreachable | High |
| Duplicate submit — confirmed duplicate record | High |
| Mobile overflow with a usable workaround | Medium |
| XSS single-user only | Medium |
| Self-approval / authorization gap with local/demo status only | Medium |
| Self-approval changes only local/demo status, with no payment or cross-user corruption proved | Medium |
| Self-approval triggers payment, irreversible workflow, or cross-user corruption | High |
| PII in URL | Medium |
| Keyboard focus absent with no visible replacement | Medium |
| Rounding discrepancy in money calculation | Medium |
| Duplicate-submit handler attribute with no durable duplicate | Lead only; do not file |
| Stale counter / display-only aggregate lag | **Low — NEVER Medium** |
| Stale/wrong display-only aggregate with no demonstrated downstream action | Low |
| Page-level 375px overflow pushes core transaction columns/actions off-screen | High |
| Future filter accepts a date with no explicit maximum or demonstrated harm | Clarification, not a defect |
| Future filter violates an explicit maximum or produces a demonstrated wrong result | Low or higher by impact |
| sessionStorage loss on back-navigation | Low–Medium |
| Select option truncation without title attribute | Low |

---

## FP prevention — all 5 must be true before filing

1. ✅ **Reachable**: reproduced with your own test account in ≤ 2 attempts
2. ✅ **Invariant**: stated in one sentence (who must not do what — cite the spec or brief)
3. ✅ **Delta**: a single changed input vs a passing baseline; control test passes
4. ✅ **Oracle**: the brief is primary; an applicable standard, internal
   consistency rule, or demonstrated data corruption/user harm may also support
   the finding
5. ✅ **Functionally significant**: the difference has a real user impact, not a label synonym or cosmetic variant

For role visibility, name the confidentiality oracle. “Only role X may approve” restricts mutation, not necessarily read-only visibility. Omission from a list of roles that *can view* is not itself an explicit deny. File only when the brief says `must not see`, `restricted`, `confidential`, or an applicable data-classification/access policy supplies the same invariant. If none exists, record a requirement clarification regardless of how sensitive the fields appear.

**Instant reject** (never file):
- Role-based visibility that the spec allows
- Undocumented-but-internally-consistent state transitions
- Label synonyms ("Closed" vs "Done" = same meaning)
- Accessibility claims based only on CSS/ARIA source text without a demonstrated
  barrier or applicable criterion
- UX opinions ("button should be bigger")
- Two symptoms that share the same root cause — file once, merge the rest
- Enhancement request with no spec violation
- Missing confirmation dialog unless spec requires one (R11)
- Dashboard label naming mismatch unless semantically different and functionally impactful (R11, R13)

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

- 8 min no signal in a micro-charter → move
- 3 min without closing the evidence gate on a lead → park
- 3 PASS in a row → move on
- Cannot reproduce after 2 attempts → HYPOTHESIS only, do not file
- T+140 → stop exploration except a near-certain Critical; build the summary
- T+175 → freeze content and perform the submission audit

The final audit must verify TP-ID/procedure parity, one report per root cause,
severity against demonstrated (not hypothetical) impact, four slide-sized
summary sections, and the verified AI-use disclosure. It must also verify the
pre-execution procedure freeze receipt, separate keyboard reachability and
visible-focus results, and measured performance timings.

---

## AI use documentation (+5 pts)

Cite in summary report slide 4:
> *"Used AI to: (1) risk-rank test areas during planning, (2) suggest test cases, (3) review severity calibration, and (4) draft report structure. Human testers executed every test and verified every observation and item of evidence."*
