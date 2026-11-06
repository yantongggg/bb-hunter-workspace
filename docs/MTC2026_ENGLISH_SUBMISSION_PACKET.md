# Malaysia Testing Cup 2026 — English Submission Packet

Copy this file at the start of the competition. Replace every `<...>` field
with observed information. Delete unused guidance before submission. Never turn
an improvement request, scanner warning or AI suggestion into a defect without
an observable failure and a reproducible oracle.

## 1. Risk-based test plan

**Application/build:** `<name or visible build identifier>`  
**Environment:** `<browser/version, viewport, OS, account/role>`  
**Test window:** `<start–end MYT>`  
**Team roles:** `<Explorer; Challenger/Reporter>`

**Objective**

`<What release decision or product risk will this test session inform?>`

**Scope**

- In scope: `<browser UI, observed APIs, roles, workflows>`
- Out of scope: `<load, destructive actions, unsupported browsers, etc.>`

**Ranked product risks**

| Rank | Product risk | Impact | Likelihood | Planned coverage |
| --- | --- | --- | --- | --- |
| 1 | `<risk>` | `<H/M/L + reason>` | `<H/M/L>` | `<condition/charter>` |
| 2 | `<risk>` | `<H/M/L + reason>` | `<H/M/L>` | `<condition/charter>` |
| 3 | `<risk>` | `<H/M/L + reason>` | `<H/M/L>` | `<condition/charter>` |

**Approach and techniques**

- Exploratory charters: `<areas>`
- Equivalence partitioning / boundary value analysis: `<inputs>`
- Decision tables: `<rules or combinations>`
- State transitions: `<states and invalid transitions>`
- Use-case testing: `<primary personas/workflows>`
- Non-functional coverage: `<accessibility/usability/responsive/recovery/timing/security>`

**Constraints and assumptions**

`<time, data, roles, unavailable browsers, supplied requirements/oracles>`

**Schedule**

`00–10 plan; 10–30 design; 30–100 core execution; 100–130 depth/NFR; 130–155 reproduction; 155–172 summary; 172–180 submission audit.`

**Exit criteria and evidence rules**

- Every executed case has an actual result and PASS / FAIL / BLOCKED / INCONCLUSIVE.
- Every retained defect is reproduced, has expected-versus-actual evidence and a control where relevant.
- No finding is promoted solely from AI or scanner output.
- At T−8, discovery stops and submission validation begins.

## 2. Analysis and design matrix

| ID | Persona/feature/state | Risk | Technique | Test condition | Oracle | Priority |
| --- | --- | --- | --- | --- | --- | --- |
| COND-01 | `<area>` | `<risk>` | `<ISTQB technique>` | `<what to test>` | `<observable expected result>` | `<P0/P1/P2>` |

## 3. Executable test case or charter

**ID:** `TC-<NNN>`  
**Title:** `<specific behavior>`  
**Related risk/condition:** `<risk; COND-NN>`  
**Preconditions/test data:** `<role, owned fixture, starting state>`

**Steps**

1. `<minimal action>`
2. `<one changed variable>`
3. `<fresh readback or visible verification>`

**Expected:** `<observable oracle>`  
**Actual:** `<observed result; no interpretation-only wording>`  
**Result:** `<PASS / FAIL / BLOCKED / INCONCLUSIVE>`  
**Evidence:** `<screenshot/log/response/hash reference>`  
**Persisted state:** `<fresh readback, unchanged, N/A, or not verified>`

## 4. Live coordination board

Keep one row per work item and exactly one owner. Default work-in-progress
limit: one `ACTIVE`, `RETEST` or `REPORTING` item per person. Update the board
at each 25-minute sync and whenever ownership changes.

| Item | Owner | State | Claim stage | Last evidence | Next action | Due minute | Peer reviewer / status | Submission |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `<TC/BUG-ID>` | `<tester>` | `<QUEUED / ACTIVE / HANDOFF / RETEST / REPORTING / CLOSED>` | `<NONE / CANDIDATE / REPRODUCED / REJECTED>` | `<ref or none>` | `<one exact action>` | `<0–180>` | `<different teammate; PENDING / IN_PROGRESS / COMPLETE>` | `<NOT_READY / READY / SUBMITTED / REJECTED>` |

**Handoff record**

- From / to: `<registered tester A>` → `<registered tester B>`
- Observed: `<direct result, not an interpretation>`
- Oracle: `<why this differs from expected behavior>`
- Evidence and residual state: `<references; cleanup/restoration status>`
- Exact next check: `<fresh-state reproduction, control or report action>`

`READY` requires a reproduced claim, checked evidence and peer review by a
different registered teammate. AI assistance and a simulated role do not count
as the second reviewer.

## 5. Execution ledger

| Case | Risk | Result | Verification | Actual result | Evidence | Follow-up |
| --- | --- | --- | --- | --- | --- | --- |
| TC-001 | `<risk>` | `<status>` | `<VERIFIED/UNVERIFIED>` | `<one sentence>` | `<ref>` | `<bug/retest/none>` |

Totals: `PASS <n> | FAIL <n> | BLOCKED <n> | INCONCLUSIVE <n> | UNTESTED <n>`

## 6. Defect report

Do not create this section when no defect was observed.

**ID:** `BUG-<NNN>`  
**Title:** `<component/condition> — <observable incorrect outcome>`  
**Status:** `<CANDIDATE / REPRODUCED / REJECTED / DUPLICATE>`  
**Severity / priority:** `<level with one-sentence user/business rationale>`  
**Frequency:** `<n/n attempts>`

**Environment and role**

`<build, browser/version, viewport, OS, persona>`

**Preconditions and test data**

`<starting state and owned data; no secrets>`

**Minimal reproduction steps**

1. `<action>`
2. `<action>`
3. `<fresh verification>`

**Expected result**

`<requirement, invariant or consistent product behavior>`

**Actual result**

`<directly observed behavior>`

**Impact**

`<affected user and concrete consequence; avoid severity inflation>`

**Controls and reproduction**

- Attempt 1: `<result/evidence>`
- Attempt 2: `<result/evidence>`
- Negative or adjacent control: `<result/evidence>`
- Persisted state: `<fresh readback>`
- Peer review: `<different teammate; evidence checked; outcome>`

**Evidence:** `<references that visibly support the prose>`  
**Workaround/residual state:** `<if known>`

## 7. Non-functional observation

**ID/category:** `NFR-<NNN> — <ACCESSIBILITY / USABILITY / RESPONSIVE / COMPATIBILITY / ERROR_RECOVERY / RELIABILITY / SECURITY / PERFORMANCE>`  
**Method:** `<exact test method and environment>`  
**Result:** `<measurement or observation>`  
**Oracle/baseline:** `<requirement, standard, comparator, or “none supplied”>`  
**Classification:** `<PASS / FAIL / INCONCLUSIVE / observation only>`  
**Evidence:** `<reference>`  
**Limitations:** `<what this does not prove>`

Three timings without an SLA are observations, not automatically performance
defects. Automated accessibility output remains a candidate until DOM and
accessibility-tree evidence support it.

## 8. AI-use log

| Time | AI contribution | Input boundary | Human validation | Accepted output | Rejected/changed output |
| --- | --- | --- | --- | --- | --- |
| `<HH:MM>` | `<boundary matrix/report edit/coverage challenge>` | `<no secrets; supplied observations only>` | `<what was manually checked>` | `<useful result>` | `<hallucination or correction>` |

AI use is process evidence, not execution evidence. Never say that AI executed,
reproduced or observed a test unless an independently preserved tool artifact
proves it.

## 9. Final test summary

**Scope and approach**

`<two to four sentences>`

**Coverage**

`<personas, features, workflows, states and techniques covered>`

**Execution results**

`PASS <n> | FAIL <n> | BLOCKED <n> | INCONCLUSIVE <n> | UNTESTED <n>`

**Defect summary**

`<counts by severity/status; “No defect observed in tested scope” is valid>`

**Critical findings**

`<ordered list, or “None observed”>`

**Non-functional results**

`<methods and bounded observations, not unsupported general claims>`

**Blocked and deliberately untested areas**

`<list>`

**Residual product risks**

`<what could still fail and why>`

**Release recommendation:** `<GO / CONDITIONAL-GO / NO-GO>`  
**Confidence:** `<High/Moderate/Low, explicitly limited to evidence>`  
**Rationale:** `<one short stakeholder-facing paragraph>`

## 10. T−8 submission audit

- [ ] The plan and design predate the first execution.
- [ ] Every case has exactly one honest outcome; untested is not PASS.
- [ ] Every FAIL has a disposition: reproduced defect, rejected claim, duplicate or explicit unresolved risk.
- [ ] The live board has one owner and next action per open item; no tester exceeds the active WIP limit.
- [ ] Every report-ready defect has a distinct teammate's peer review and checked-evidence reference.
- [ ] Every defect title states the failing outcome, not an opinion.
- [ ] Expected and actual results are observably different.
- [ ] Severity and priority have a concrete rationale.
- [ ] Primary evidence visibly supports every submitted claim.
- [ ] Feature requests are not labelled defects.
- [ ] Non-functional methods, environment and limitations are recorded.
- [ ] Totals reconcile between ledger and final summary.
- [ ] AI assistance and human validation are documented without invented execution.
- [ ] Blocked/untested areas and residual risks are explicit.
- [ ] Final recommendation and confidence match the evidence.
- [ ] Required fields are saved/submitted before the hard deadline.
