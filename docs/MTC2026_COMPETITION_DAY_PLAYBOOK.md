# Malaysia Testing Cup 2026 — Competition-Day Playbook

Event: Saturday 14 November 2026, 10:00-13:00 MYT. Official language: English.
The official score has six 20-point core categories plus two 5-point bonuses.
Quality, reproducibility and the complete testing process matter more than raw
defect volume.

Primary references:

- <https://mstb.org/testing-cup/>
- <https://www.worldbesttester.com/info>

## Non-negotiable rules

1. Work only as the registered team. AI tools are allowed and encouraged, but
   outside human assistance and collaboration with other teams are not.
2. The surprise browser application is not a flag CTF. Security is one product
   risk and one non-functional angle, not the whole strategy.
3. A feature request or improvement is not a defect.
4. Never submit an AI/scanner claim without reproducing and observing it.
5. Submit a few strong reports continuously; do not save every report for the
   final minutes.
6. At T-8 minutes, stop discovery and validate existing submissions.

## 09:30-10:00 preflight

- Log into the competition platform and organizer meeting space; the platform
  has no built-in chat for announcements.
- Confirm both team members can access the account and understand who submits.
- Open the evidence folder, English templates, clock, browser profiles and
  screenshot/recording tool.
- Pin `MTC2026_ENGLISH_SUBMISSION_PACKET.md`; duplicate it rather than drafting
  plan, ledger, reports and summary from a blank page.
- Confirm the exact start/stop time and any scope/rule updates from the briefing.
- Do not prepare application-specific cases: the SUT must remain unknown.

Treat preflight as two separate gates. The local gate covers the English packet,
playbook, browser, screenshot tool, MYT clock, writable evidence directory and
offline backup. The external gate covers an actual credential test, competition
platform, organizer meeting, current briefing and both registered team members.
A local dry-run may pass earlier, but it must remain `EXTERNAL PENDING`; only the
day-before window with every external confirmation can be called `READY`.
Record confirmation booleans only—never put passwords, tokens or meeting secrets
in the preflight receipt.

## Three-hour execution clock

| Time | Primary outcome | Required artifact |
| --- | --- | --- |
| 00-10 | Understand objective, scope, constraints and top product risks | One-page risk-based test plan |
| 10-30 | Map personas, features, data, workflows and states; select techniques | Risk/feature matrix, 12-20 test conditions, executable cases/charters |
| 30-100 | Execute highest-risk end-to-end workflows and report verified failures continuously | Execution ledger, evidence and submitted reports |
| 100-130 | Boundary, negative, state, permissions, recovery and deliberate non-functional sweep | Functional depth plus accessibility/usability/responsive/performance observations |
| 130-155 | Reproduce, run controls, consolidate duplicates and improve top reports | Two-attempt evidence for every retained defect |
| 155-172 | Write stakeholder summary and release judgement | Final summary with coverage, counts, risks and confidence |
| 172-180 | No new exploration; inspect every required field and submit | Submission audit and immutable evidence manifest |

## First 30 minutes: artifacts before execution

The test plan must state:

- objective and scope;
- ranked product risks;
- approach and named techniques;
- environment, data and role assumptions;
- constraints and exclusions;
- 180-minute schedule;
- exit criteria and evidence rules.

The design artifact must connect each high risk to a test condition and an
oracle. Prefer equivalence partitioning, boundary value analysis, decision
tables, state transitions and use-case testing. Every executable case needs
preconditions, minimal steps and an expected result.

If Competition Mode is used, record plan and design before the first execution.
The first `execute` automatically freezes their hashes. A `PENDING` or
`TAMPERED` planning baseline means execution must stop until resolved.

## Two-person split

**Explorer**

- core happy paths, personas, workflow/state and data integrity;
- establishes trustworthy baseline fixtures;
- reproduces and verifies persisted state.

**Challenger/Reporter**

- boundaries, negative cases, authorization, recovery and non-functional work;
- challenges oracles and false positives;
- files reports continuously and maintains the summary/coverage ledger.

Swap or peer-review critical findings. For a solo run, alternate 25-minute
exploration blocks with 5-minute evidence/report blocks.

Use one live control board as the coordination source of truth. Give every
item exactly one owner, one next action and one due minute, and limit each
tester to one active item. Sync at least every 25 minutes and immediately when
an item changes owner. A handoff is incomplete unless it states the observed
result, oracle, evidence reference and exact next check; narration alone is not
a handoff.

The teammate who originated a defect candidate cannot be its only peer
reviewer. Before `REPORT READY`, a different registered teammate must inspect
the primary evidence and either repeat the critical check or document why the
available independent control is sufficient. AI can edit or challenge the
report but cannot satisfy this human peer-review field. Keep a candidate
pending rather than inventing independence. The copy-ready board and handoff
record are in `MTC2026_ENGLISH_SUBMISSION_PACKET.md`.

## Fast risk model

Prioritize by impact × likelihood × observability:

1. irreversible data loss, wrong money/status, privacy or cross-user exposure;
2. broken primary workflow or state transition;
3. permission/persona inconsistency and stale/replayed actions;
4. boundary validation and error recovery;
5. accessibility, responsive layout, usability and performance observations;
6. cosmetic issues only when they materially affect use.

For a security/authorization candidate, use owner, cross-owner, no-token,
invalid-token, adjacent-endpoint and persisted-state controls. For a UI
candidate, inspect primary evidence at native resolution and reproduce in a
fresh state before promotion.

## Stateful execution discipline

- Establish one benign happy-path fixture with a conservative valid data
  partition before interpreting validation errors. A length, character-set or
  format mistake in the test data can mimic a product failure.
- When a case uses client formatting, encoding or derived identifiers, inspect
  the final submitted representation. Revalidate constraints after every
  transformation; a safe source value can produce an invalid wire value.
- For an accepted multi-field record, vary one field at a time and trace actual
  dependencies. A value being displayed, stored or returned after acceptance is
  not proof that it participated in validation.
- Wait for the business state that proves readiness (for example, a populated
  account row or visible result panel), not merely DOM load or the presence of
  an empty table/container.
- If a prerequisite fails, mark dependent cases `BLOCKED`; do not let one setup
  error create a chain of apparent product failures.
- Treat an exact expected status as part of the oracle only when the requirement
  actually promises that status. If a control returns an unexpected result,
  inspect whether it proves a stronger failure before classifying the case; a
  non-200, byte-distinct nonexistent-object response may distinguish the target
  even when its error handling is separately poor.
- Capture the screenshot, response or state snapshot while the claimed state is
  still visible. Recheck every evidence path before report finalization.
- For asynchronous logs or UI, mark the exact assertion boundary (message,
  timestamp or state). Do not treat a later prompt or refresh as a different
  result unless the tested invariant actually changed.
- Record the primary product assertion separately from runner exit, teardown,
  restoration and cleanup. A teardown timeout is its own execution issue; it
  cannot upgrade or downgrade an already captured product-state assertion.
- For a state-changing negative test, record before-state, apply one delta,
  record after-state, restore the owned fixture when possible, and verify the
  restoration. A confirmation message alone is not proof of persisted impact.
- Reproduce retained defects with a fresh identity or fixture and an independent
  path. Correct asynchronous waits before promoting a missing-message or
  validation candidate.
- Never blindly replay a timed-out state-changing request. First inspect the
  authoritative state; if completion remains ambiguous, preserve the blocked
  receipt and retry with a fresh owned fixture.

## Defect report gate

A report is ready only when it has:

- specific outcome-focused title;
- environment, role, preconditions and test data;
- numbered minimal reproduction steps;
- expected versus actual result;
- frequency/reproduction count;
- business/user impact;
- justified severity and priority;
- evidence that shows the claimed state;
- a distinct teammate's peer-review outcome and checked evidence;
- workaround or residual state when relevant.

Reject or reclassify the report if evidence contradicts the prose. Do not use
majority voting or AI confidence as proof.

## Non-functional minimum

Reserve a deliberate block and record methods, not just impressions:

- keyboard traversal and accessible names;
- one narrow mobile viewport and document overflow;
- error feedback and recovery after invalid/duplicate actions;
- three bounded timing observations with environment caveats;
- privacy/security checks only within the organizer's rules.

No SLA means timing is an observation, not automatically a performance defect.
Automated accessibility results are candidates until the DOM and accessibility
tree support them.

## AI use worth documenting

- expand boundary partitions and decision-table combinations;
- challenge coverage and missing controls;
- normalize execution notes into English reports;
- compare expected/actual wording and detect contradictions;
- summarize residual risk after human-verified execution.

Record the useful AI contribution and the human validation. Never submit
generated evidence, invented execution, or an unverified severity claim.

## Final summary skeleton

1. Scope, environment and approach
2. Features/personas/workflows covered
3. Executed totals: PASS, FAIL, BLOCKED, INCONCLUSIVE and untested
4. Defects by severity/status, with critical findings first
5. Non-functional observations
6. Blocked and deliberately untested areas
7. Residual product risks
8. GO / CONDITIONAL-GO / NO-GO recommendation and confidence

The copy-ready English fields and T−8 audit are in
`MTC2026_ENGLISH_SUBMISSION_PACKET.md`. The worked TodoMVC packet demonstrates
that a clean run should state “no defect observed” instead of manufacturing a
report; the worked Nextcloud report demonstrates expected/actual, controls and
limitations for a reproduced accessibility failure.

## Abort conditions

- Do not spend more than five minutes fixing optional tooling.
- Stop a hypothesis after two unsupported attempts unless new evidence changes it.
- Stop broad scanners, brute force, load tests or destructive actions unless the
  organizer explicitly authorizes them.
- Stop all testing at the hard deadline even if a candidate is unfinished.
