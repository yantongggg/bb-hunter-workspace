# Speed–Accuracy Protocol

The objective is not “find the most defects.” It is to maximize the official
score while leaving a report that a stakeholder can trust.

## 1. Score-first, not bug-first

Six core criteria are worth 20 points each. At all times, ask:

1. Which criterion does this action strengthen?
2. What evidence will remain after the action?
3. Is this the cheapest next step?

Do not spend 20 minutes chasing one Medium lead while the plan, NFR evidence, or
summary remains empty.

## 2. Map → Probe → Prove

### Map (first 10 minutes)

- pages, roles, objects, states and irreversible actions;
- top three business losses;
- one happy path per primary object;
- feature/time ledger opened immediately.

### Probe (eight-minute micro-charters)

Each charter has one risk and one timer:

> Explore [feature] using [technique] to discover [specific loss].

At eight minutes: continue only if there is a strong lead. Otherwise record
coverage and move.

### Prove (three-minute lead gate)

For every anomaly:

1. Name the oracle.
2. Reproduce the observed delta.
3. Run the cheapest happy-path/control test.
4. Capture evidence.
5. Decide CONFIRMED, DISPROVED, BLOCKED, or PARKED.

If proof cannot be obtained in three focused minutes, park it. It can be resumed
only when higher-value gaps are covered.

Three fragile leads have stricter closure gates:

- **Duplicate submit:** two native double-click trials plus one 50ms two-click
  control, each measured against persistent before/after counts. Form reset
  after the first click is not proof of idempotency.
- **Dates:** past, stated boundary/today and `9999-12-31` on every date input,
  including filters.
- **Role visibility:** require an explicit confidentiality oracle; a mutation
  restriction does not automatically prohibit read-only visibility. Omission
  from a can-view list is not an explicit deny; require must-not-see,
  restricted, confidential or equivalent policy language.
- **Keyboard accessibility:** record Tab reachability and visible focus as two
  independent results. A reachable control may still lack focus indication;
  an unreachable control does not prove global focus-ring removal.
- **Filters:** an accepted extreme-future date is a clarification unless the
  brief defines a maximum or the result demonstrably contradicts semantics.

## 3. Two-person operating model

### Explorer

- executes one micro-charter at a time;
- narrates exact observations and values;
- captures screenshots immediately;
- does not write long reports during discovery.

### Controller / Reporter

- maintains the live ledger and official-score coverage;
- converts confirmed findings into report drafts;
- challenges oracle, severity and duplicate root cause;
- gives a two-minute status check every 20 minutes.

Both testers reproduce Critical/High findings. They do not explore the same area
simultaneously unless performing that independent control.

## 4. Twenty-minute control check

Use no more than two minutes:

- Which features and roles remain untouched?
- Which official criterion has no evidence?
- Which lead has exceeded its time cap?
- Which report lacks an oracle/control/evidence?
- Are defect counts and feature minutes current?
- What is the single highest-value next action?

## 5. Evidence gate

A formal defect requires all five:

1. specific observed behavior;
2. named oracle;
3. reproducible steps;
4. control or comparison;
5. user/business impact.

Source, DOM, CSS, handler attributes, HTTP status and AI output are leads only.
Put additional plausible concerns in observations instead of risking a weak
formal report.

## 6. Report while testing

The Controller drafts confirmed defects immediately and updates:

- feature tests/defects/minutes;
- severity and type counts;
- top release risks;
- untested areas and limitations;
- verified AI use.

Freeze the planned procedure set with a UTC timestamp plus hash before the
first execution. Every TP-ID added to the execution ledger must map to that
frozen set; later discoveries use time-stamped EX-IDs. Audit this one-to-one
mapping before summary assembly.

At T+140 the summary is assembly, not recollection.

## 7. Ruthless stop rules

- 3 minutes without proof on a lead → PARK.
- 8 minutes without signal in a charter → MOVE.
- 2 failed reproductions → do not file.
- Same root cause → one report with multiple evidence points.
- Missing oracle → observation only.
- T+140 → no new exploratory work unless it is a near-certain Critical.
- T+175 → freeze content; perform submission audit only.
- Before freeze: calibrate severity from demonstrated impact, not hypothetical
  business consequences; verify the AI-use disclosure is present.
