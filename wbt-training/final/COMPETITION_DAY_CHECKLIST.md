# Competition Day Checklist
*One page. Keep this open the whole time.*

---

## Before 10:00

- [ ] Open `EVENT_DAY_PROMPT.md` in a fresh Claude session and paste it
- [ ] Open `RAPID_REFERENCE.md` in a pinned tab
- [ ] Open `BUG_REPORT_TEMPLATE.md` in a pinned tab
- [ ] Open `LIVE_LEDGER.md`; start feature, evidence and AI-use logs
- [ ] Set browser to 1280px desktop
- [ ] DevTools open (Console + Elements ready)
- [ ] Timer started

---

## T+00–10 — Test Plan (20 pts)

- [ ] Read the product brief completely
- [ ] Identify all pages and roles
- [ ] Ask Claude: "Give me a risk-ranked list of 5 areas and 4 test charters"
- [ ] **Write the test plan document** (use 10-min template from RAPID_REFERENCE)
- [ ] Save/submit the plan — it's judged separately

---

## T+10–25 — Test Conditions & Cases (20 pts)

- [ ] 8–10 test conditions derived from business rules
- [ ] 5 test cases with numbered steps and Expected Results citing the spec
- [ ] Identify which test cases cover NFR (mobile, accessibility, performance)
- [ ] Freeze planned procedures with UTC timestamp + hash before first execution

---

## T+25–100 — Core Execution (20 pts)

- [ ] Happy path first on each charter
- [ ] Every defect candidate: reproduce before writing up
- [ ] Keep coverage ledger current (which pages tested)
- [ ] Record tests executed, defects found, and minutes spent for each feature area
- [ ] Use 8-minute micro-charters; move when the timer expires without a lead
- [ ] Use a 3-minute evidence gate for each anomaly; park unresolved leads
- [ ] Duplicate submit: 2 native dblclick trials + 50ms control; record persistent counts
- [ ] Every date field/filter: past + boundary/today + 9999-12-31
- [ ] Run a 2-minute score/coverage control check every 20 minutes
- [ ] Screenshot evidence immediately on each find
- [ ] After every create/cancel/update: re-check all stats/headers

---

## T+100–120 — NFR Sweep (20 pts)

- [ ] Mobile: resize to 375px, check `scrollWidth > innerWidth` on every page
- [ ] Keyboard reachability: record Tab sequence and unreachable controls
- [ ] Visible focus: separately Tab to reachable controls and capture indicator
- [ ] PII: check URL after every form submit with phone/email
- [ ] Performance: measure 3 representative actions and record milliseconds

---

## T+120–140 — Dedup & Confirm

- [ ] Every candidate reproduces? (3 FP rule: if 2 tries fail → HYPOTHESIS, don't file)
- [ ] Any two findings share a root cause? → merge into one report
- [ ] Any finding is an enhancement request? → remove
- [ ] Any severity over-inflated? → XSS single-user = Medium, not Critical
- [ ] Role visibility has an explicit confidentiality oracle, not only an action restriction
- [ ] Allowed-view omission alone was not treated as an explicit deny
- [ ] Future-filter findings cite an explicit maximum or demonstrated wrong result
- [ ] Self-approval/aggregate/mobile severities match demonstrated impact

---

## T+140–175 — Summary Report (20 pts; protected time)

Write four slide-sized sections:
- [ ] Overall app feedback + GO/NO-GO + top risks
- [ ] Each feature area: tests, defects, minutes, residual risk
- [ ] Defect statistics by severity **and type**, with compact chart/table
- [ ] Test environment, limitations, confidence + **AI use description**

---

## T+175–180 — Final Audit

For each defect report:
- [ ] Title names the broken behavior specifically
- [ ] Steps are numbered
- [ ] Actual result includes specific values / evidence
- [ ] Expected result cites a business rule or spec line
- [ ] Severity is justified
- [ ] ISTQB terminology used
- [ ] No enhancement requests filed as defects
- [ ] Every execution TP-ID has a prewritten procedure and final status
- [ ] Procedure freeze timestamp/hash is present; late tests are time-stamped EX-IDs
- [ ] Keyboard reachability, visible focus and performance each have measured results
- [ ] AI-use disclosure is present in slide 4

---

## AI Use — Cite Everything (+5 pts)

Write in the summary report:
> *"Used AI to: (1) risk-rank test areas during planning, (2) suggest test cases, (3) draft defect report titles and structure. All observations and evidence are my own."*

---

## Three Reminders

1. **Bugs are 1 of 6 criteria.** The plan and summary are worth as much as the bugs.
2. **3–6 great reports beats 15 thin ones.**
3. **0 false positives beats 5 extra medium bugs.**
