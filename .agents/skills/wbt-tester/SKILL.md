---
name: wbt-tester
description: >
  Live competition copilot for World's Best Tester / Malaysia Testing Cup.
  Invoke at competition start. Guides all six judged deliverables:
  test plan, test design, test implementation, execution/defect reporting,
  summary report, and NFR testing. Built from R01–R18 blind simulation evidence and
  an independently reviewed speed–accuracy protocol.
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

### T+100–120 — NFR Sweep (20 pts)

Remind tester to run if not done:
- **Mobile**: resize to 375px; `document.body.scrollWidth > window.innerWidth`
- **Keyboard reachability**: record the Tab sequence and separately identify
  any interactive control that cannot receive keyboard focus
- **Visible focus**: for reachable controls, use a stylesheet/computed-style
  scan only as a lead, then Tab to the control and capture whether a visible
  replacement indicator exists. Reachability and focus visibility are two
  independent results; one does not close the other.
- **PII in URL**: check URL after every form submit with phone/email/name
- **Performance**: measure at least three representative actions with
  `performance.now()` or Navigation Timing and log milliseconds, action and
  environment. "Feels fast" is not a result.
- **Date controls, including filters**: past, today/boundary, and extreme
  future (`9999-12-31`); inspect browser `min`/`max` only as a lead, then
  execute the behavior. Future-filter acceptance is a clarification unless an
  explicit maximum, semantic contradiction or demonstrated harm supplies the
  oracle.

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

**State machine** — reach completed state without required prerequisites?

**Cancel cross-check** — after every CANCEL/DELETE action: navigate to EVERY other view that shows that record (calendar, dashboard, shared feed) and confirm the record is gone. A cancelled record appearing as approved in a shared view = High defect.

**Duplicate submit** (run in this order):
1. Inspect click/double-click handlers to identify a lead, never as proof.
2. Record the persistent baseline count.
3. Use a native double-click and count records/transactions before and after.
4. Repeat the native double-click once because duplication may be intermittent.
5. Run a 50ms two-click control and count persistent side effects again.
6. A form-reset message after the first click does **not** close the lead. Mark
   PASS only after both native trials and the timing control produce a delta of
   at most one; handler attributes alone remain non-finding evidence.
⚠ Form reset can create a false negative. A handler attribute still does not
prove duplicate side effects.

**Quantity / capacity** — 0, -1, blank, over-limit in every numeric field

**Past / future dates** — use 2020-01-01, the stated boundary/today, and
9999-12-31 in **every** date field, including filters and search controls

**XSS + render-view** (inject → submit → navigate to DETAIL/RENDER/LIVE view → verify):
```javascript
// Inject in every free-text field:
// <img src=x onerror="document.title='XSS-CONFIRMED'">
// Then navigate to the shared/detail view and check:
document.title // should not be 'XSS-CONFIRMED'
document.querySelector('[class*=desc],[class*=note],[class*=reason],[class*=live]')?.innerHTML
```

**XSS severity** — single-user local demo = **Medium**; multi-user shared staff view = **Critical**

**Run this table before filing every defect. Business narrative does not override it.**

**Severity calibration table**:
| Scenario | Severity |
|---|---|
| Data loss / corruption affecting multiple users | Critical |
| XSS in multi-user shared view (staff calendar, feed) | Critical |
| Business rule bypass (balance goes negative, skip approval) | High |
| State machine skip (cancel doesn't remove) | High |
| Self-approval changes only local/demo status, with no payment or cross-user corruption proved | Medium |
| Self-approval triggers payment, irreversible workflow, or cross-user corruption | High |
| State-machine bypass with broad data loss/security impact | Critical only when demonstrated |
| Mobile layout makes a core action unreachable | High |
| Page-level 375px overflow pushes core transaction columns/actions off-screen | High |
| Localized cosmetic mobile overflow with the core workflow fully usable | Medium |
| XSS single-user only | Medium |
| Unauthorized state-changing action / sensitive data access | High or Critical by impact |
| Low-impact role presentation inconsistency | Low or observation only |
| Privacy leak (PII in URL) | Medium |
| Keyboard focus absent with no visible replacement | Medium |
| Stale/wrong display-only aggregate with no demonstrated downstream action | Low |
| Filter accepts a future date with no stated maximum or demonstrated harm | Clarification, not a defect |
| Filter violates an explicit maximum or produces a demonstrated wrong result | Low or higher by impact |

**Stale aggregates** — after EVERY mutation (create, approve, cancel, status-change): re-check ALL stat/header/dashboard counters

**PII in URL** — check address bar after every form submit containing phone, email, or name

**Email validation** — try `user@` (missing TLD); control: `notanemail` (no @) must be rejected

**Role boundaries** — switch to low-privilege role; try high-privilege actions; try direct URL

**Self-approval** — submit request as User A; switch to approver role; try to approve the same user's own request if that user is the approver. Severity = **Medium** (authorization gap), never Critical.

**Overlapping records** — submit identical date ranges or time slots twice

**Balance / over-draw** — request more units than the stated limit allows; also test per-type limits (a "max 3 days" label is a business rule — test it even if balance > 3). Duplicate manifestations of the same root cause → merge into ONE report with two STR examples; never file twice.

**Mobile overflow check** — at 375px, check BOTH:
1. `document.body.scrollWidth > window.innerWidth` (body-level)
2. For each scrollable container: `document.querySelector('.table-wrap, .leave-wrap, [class*=scroll]')?.scrollWidth > window.innerWidth`
If the table is inside a wrapper, the body may NOT scroll even when the table overflows — always check the wrapper directly.

---

## FP prevention — all 5 must be true before filing

1. ✅ **Reachable**: reproduced with your own test account in ≤ 2 attempts
2. ✅ **Invariant**: stated in one sentence (who must not do what — cite the spec or brief)
3. ✅ **Delta**: a single changed input vs a passing baseline; control test passes
4. ✅ **Oracle**: the brief is primary; an applicable standard, internal
   consistency rule, or demonstrated data corruption/user harm may also support
   the finding
5. ✅ **Functionally significant**: the difference has a real user impact, not a label synonym or cosmetic variant

For role visibility, name the confidentiality oracle. “Only role X may
approve” restricts mutation, not necessarily read-only visibility. Omission
from a list of roles that *can view* is not itself an explicit deny. File only
when the brief says `must not see`, `restricted`, `confidential`, or an
applicable data-classification/access policy supplies the same invariant. If
none exists, record a requirement clarification regardless of how sensitive
the fields appear.

**Instant reject** (never file):
- Role-based visibility that the spec allows
- **Role can SEE but not ACT** — if the spec says only Role A can perform an action, and Role B can see the queue/list (read-only) but cannot act, this is by design unless the spec explicitly says Role B must not see it. File as "clarification needed", not a defect. ← Codex R17 FP
- Undocumented-but-internally-consistent state transitions
- Label synonyms ("Closed" vs "Done" = same meaning)
- Accessibility claims based only on CSS/ARIA source text without a demonstrated
  barrier or applicable criterion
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

- 8 min no signal in a micro-charter → move
- 3 min without closing the evidence gate on a lead → park
- 3 PASS in a row → move on
- Cannot reproduce after 2 attempts → HYPOTHESIS only, do not file
- T+140 → stop exploration except a near-certain Critical; build the summary
- T+175 → freeze content and perform the submission audit

The final audit must also verify TP-ID/procedure parity, one report per root
cause, severity against demonstrated (not hypothetical) impact, four
slide-sized summary sections, and the verified AI-use disclosure. It must also
verify the pre-execution procedure freeze receipt, separate keyboard
reachability and visible-focus results, and measured performance timings.

---

## AI use documentation (+5 pts — mandatory, never omit)

**Codex R17 omitted this and lost 5 free points. Write it even if usage was minimal.**

Cite in summary report slide 4:
> *"AI tools used: Claude [version] — (1) risk-ranked test areas and drafted charters during planning, (2) suggested test cases and boundary values, (3) validated severity calibration against the rubric table, (4) structured defect report format. All test execution, observations, evidence capture, and defect conclusions are the tester's own."*
