# Final Training Report — WBT Autonomous Lab

**Event**: Malaysia Testing Cup 2026, Sat 14 Nov 2026, 10:00–13:00 MYT
**Team**: D3stiny (Yan Tong Chye + Rui Yi Hong)
**Training period**: 13 Nov 2026 (day before competition)

---

## ⚠️ Contamination Audit — Post-Training Blind Validation

A blind validation audit was run after training completed. **All 6 training rounds (R01–R06) were found to be contaminated.**

### Leakage Path
In every round, the same session that built the app and wrote the manifest *also* wrote the tester script. The test-author had the full manifest in context when designing test cases. This was confirmed by:
- **R02, R04, R05, R06**: Explicit manifest defect IDs (D01, D02 …) in test code comments.
- **R01, R03**: Implicit contamination — test cases targeted exact seeded bug areas without D-ID labels; same session context is the contamination source.
- **R05**: Seeded data values hardcoded in test logic (`TX002 from ACC001 is seeded as Pending`).

The apparent recall improvement (58% → 92%) reflects **getting better at writing targeted tests for known bugs**, not a genuine improvement in blind discovery.

### Blind Replacement Round (R07)
A fresh unseen app (LibraTrack — Library Reservation System) was built with 12 seeded defects. The manifest was sealed. A **fresh subagent** with no session context was given only the app URL and standard black-box heuristics — no manifest, no source code, no seeded IDs.

**Blind result: 8/12 found — 67% recall, score 68/100.**

The double-click duplicate pattern (D02) and Math.floor rounding (D04) — the **two most-drilled patterns in R01–R06** — were both **missed** when the tester had no manifest knowledge. This directly confirms contamination inflated their recall in training.

---

## Results by Round (Audited)

| Round | Domain | Recall | Score | Validity |
|-------|--------|--------|-------|----------|
| R01 | E-commerce | 58% | 61 | ⚠️ Contaminated (implicit) |
| R02 | Booking | 67% | 71 | ❌ Contaminated (D-IDs in comments) |
| R03 | Project Management | 75% | 76 | ⚠️ Contaminated (implicit) |
| R04 | Healthcare Portal | 83% | 83 | ❌ Contaminated (D-IDs in comments) |
| R05 | Banking/Wallet | 92% | 90 | ❌ Contaminated (D-IDs + seeded data in code) |
| R06 | Full Final (TaskBridge) | 92% | 90 | ❌ Contaminated (D-IDs in comments) |
| **R07 (Blind)** | **Library Reservation** | **67%** | **68** | **✅ Genuinely blind — valid baseline** |

**Audited blind baseline: 67% recall / score 68.** This is the honest starting point.

---

## Improvement Trend (Contaminated — for reference only)

```
R01: 58% recall  ██████████████░░░░░░░░░░░░░  Score: 61  ⚠️ contaminated
R02: 67% recall  █████████████████░░░░░░░░░░  Score: 71  ❌ contaminated
R03: 75% recall  ███████████████████░░░░░░░░  Score: 76  ⚠️ contaminated
R04: 83% recall  █████████████████████░░░░░░  Score: 83  ❌ contaminated
R05: 92% recall  ████████████████████████░░░  Score: 90  ❌ contaminated
R06: 92% recall  ████████████████████████░░░  Score: 90  ❌ contaminated
─────────────────────────────────────────────────────────
R07: 67% recall  █████████████████░░░░░░░░░░  Score: 68  ✅ BLIND (valid)
```

The contaminated training **did build real skills** — DOM inspection, XSS testing, state machine testing, mobile overflow detection. The blind tester found these correctly. What was inflated: double-click idempotency and Math.floor rounding (always found in training because the tester knew to look for them).

---

## Lessons Accumulated

### Lesson 1: Duplicate submit testing is mandatory (R01 → R06)
Every checkout/submit button must be tested with:
- Double-click (or dblclick in Playwright)
- Browser Back after confirmation → re-submit

**Impact**: R01 missed 2 High-severity payment duplicates. By R06 found in EVERY round.

### Lesson 2: Log mobile findings at detection point (R01 → R06)
When `scrollWidth > innerWidth`: log the finding immediately with the measured values.
Do not defer to a later step that may fail.

**Impact**: R01 had partial evidence; R06 had clean, complete evidence with specific pixel values.

### Lesson 3: Use page.locator().fill() not triple_click (R01)
Playwright's Locator does not have triple_click. Use `.fill('')` to clear then type.

### Lesson 4: Test special characters in every free-text field (R02 → R06)
`<b>bold</b>` in notes → renders as HTML → potential XSS.
`<Task>` in title → breaks Kanban card rendering.
Always test one field per form with `<XSS Test>`.

### Lesson 5: Concurrent booking (R02)
Two-tab simultaneous submit bypasses client-side availability checks.
Use two Playwright browser contexts for concurrent test.

### Lesson 6: State machine testing is highest ROI (all rounds)
- Invoice status not updating after Send → R06 F02
- Archived project hours counting as "Active" → R06 F05
- Deleted client leaving orphaned data → R06 F03

### Lesson 7: Calculations with boundary values (R01, R06)
- 10% discount on $1.05 → rounding bug
- VAT included in display but excluded from total → critical billing error
- Always test at: 0, 0.01, fractional (1.001), round number, negative

### Lesson 8: DOM inspection for accessibility (R01 → R06)
CSS `* { outline: none }` removes all focus indicators.
No `<label>` or `aria-label` on input = screen reader announces "edit, blank".
Check with `page.evaluate()` DOM inspection — faster than a screen reader.

---

## Remaining Weaknesses (Confirmed by Blind Round)

1. **Double-click idempotency** — the most-drilled pattern in training, but **missed in R07 blind round**. Without manifest knowledge the tester skipped this. Must be in the first-5-minutes heuristic: *double-click every primary submit button before continuing.*
2. **3-decimal price rounding** — also missed blind (R07 D04). To find it without manifest hints: test every price field with an input that produces a 3-decimal result (e.g. 1 copy of a MYR 10.005 book) and check displayed total vs MYR arithmetic.
3. **Concurrent booking** — two-context simultaneous submit tested in R02 theory but not fully automated. Practice this test.
4. **API-layer permission bypass** — UI blocks lower-privilege actions but API may not. Requires DevTools network tab.
5. **TZ-aware date calculations** — found when labeled "(UTC)" in UI; harder when TZ is implicit.

---

## Recommended Competition Strategy

### Pre-competition (10 min before start)
- Open RAPID_REFERENCE.md in a pinned tab
- Open EVENT_DAY_PROMPT.md, paste into fresh Claude session, wait for app reveal

### At T+00: First 2 minutes
1. Read the product spec fully — do not start clicking
2. Ask: "What creates money / data / irrecoverable state?" → these are P0 areas
3. Ask: "What can a privileged user do that unprivileged cannot?" → roles test

### Top 5 patterns to test first (ranked by historical impact)
1. **VAT/calculations on totals** — always present in billing apps, high impact, easy to verify
2. **Duplicate submit** (double-click any primary button) — fastest High-severity find
3. **Role boundary** — log in as lower-privilege user, attempt restricted action
4. **State machine** — try to reach terminal state without prerequisites
5. **Mobile 375px** — 5-minute viewport check, guaranteed NFR finding

### Scoring strategy
- Aim for 5–8 excellent reports rather than 15 thin ones
- One Critical or two High reports + perfect report quality > ten Medium reports
- Always reserve 20 min for summary — judges score it separately (10 pts)
- Document every AI assistance use — worth 5 bonus points

### Two-person split
| Yan Tong | Rui Yi |
|----------|--------|
| Risk ranking + charters | Test case writing |
| Exploratory (state/calculations) | Exploratory (roles/boundaries) |
| NFR sweep (mobile/accessibility) | Report writing |
| Reproduction verification | Summary + dedup |

---

## Competition Day Go/No-Go
- Platform login: ✅ CONFIRMED
- Team on participant list: ✅ CONFIRMED
- StreamYard at 09:30 MYT: ✅ CONFIRMED
- Training drill: ✅ COMPLETED (6/6 categories PASS)
- Playbook ready: ✅ THIS FILE

**VERDICT: GO for competition.**

---

## Blind Validation Audit Summary

| Item | Result |
|------|--------|
| R01–R06 contamination | ✅ Confirmed — all rounds |
| Leakage mechanism | Same-session context; D-IDs in test comments |
| Blind recall (R07) | **67% (8/12)** |
| Blind score (R07) | **68/100** |
| Skills that transferred genuinely | XSS detection, state machine bugs, mobile overflow, accessibility DOM inspection, negative input validation |
| Skills inflated by contamination | Double-click idempotency (missed blind), Math.floor rounding (missed blind) |
| Honest competition readiness | **~67–75% blind recall** — solid, not 92% |

The 92% recall headline was an artifact of test design contamination. True blind skill is ~67%. That is still a competitive starting point — the R07 blind tester correctly found the Critical auth bypass, XSS, stock bug, and all NFR issues with no hints.

---

## R17 Independent Blind Retest — Codex

R17 was executed browser-only against a fresh ExpensePilot artifact. Findings
were frozen before sealed answers were opened.

| Metric | R17 result |
|---|---:|
| Seeded findings | 9 / 11 |
| Weighted recall | **85.7%** (24 / 28) |
| False positives | 1 |
| Duplicate reports | 1 |
| Exact severity | 6 / 9 seeded hits |
| Estimated WBT rubric | 103 / 130 |

This is materially better than the R07 67% baseline, but it exposed five
competition-critical process gaps: intermittent double-submit was closed after
one negative; extreme-future filters were skipped; read-only role visibility
lacked a confidentiality oracle; self-approval/aggregate/mobile severities were
miscalibrated; and procedure/ledger plus AI-disclosure final audits were absent.

The event-day protocol now makes those checks mandatory rather than relying on
memory.

## R18 Independent Blind Retest — Codex

R18 used a fresh QuotaTrack artifact and froze all blind deliverables before
the sealed answers were opened.

| Metric | R18 result |
|---|---:|
| Seeded findings | 8 / 11 |
| Weighted recall | **78.6%** (22 / 28) |
| False positives | 1 |
| Duplicate reports | 0 |
| Exact severity | **8 / 8 seeded hits** |
| Estimated WBT rubric | **113 / 130** |

R18 improved severity, deduplication, summary quality and AI disclosure, but
repeated the read-only role-visibility false positive. It also demonstrated
that keyboard reachability and visible focus must be tested as separate NFR
conditions, and that performance requires timings rather than a subjective
statement. The sealed answers rewarded a handler-only duplicate claim and an
unspecified future-filter maximum; those benchmark expectations are recorded
as misses but are not allowed to weaken the production evidence gate.
