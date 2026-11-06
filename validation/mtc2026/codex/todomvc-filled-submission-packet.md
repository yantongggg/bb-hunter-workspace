# Filled competition packet — TodoMVC planning-first rehearsal

This is a sanitized worked example from `MTC-TODOMVC-001`. It demonstrates a
valid clean run; no defect report is manufactured.

## 1. Risk-based test plan

**Application/build:** Playwright TodoMVC public training demo  
**Environment:** Google Chrome 156, isolated browser context, 1280×800 and 375×812  
**Test window:** 6 November 2026, bounded 30-minute rehearsal  
**Objective:** Assess task-state integrity, boundary handling, keyboard operation and small-screen usability.

**Scope:** Browser UI and client-side persistence for an owned localStorage
profile. Load, destructive, cross-user and server-side testing were excluded.

| Rank | Product risk | Technique | Planned coverage |
| --- | --- | --- | --- |
| 1 | Task text or state is lost across reload | State transition | Unicode task create → reload → readback |
| 2 | Invalid empty task is persisted | Equivalence partitioning/BVA | Empty and whitespace-only values |
| 3 | Primary workflow is inaccessible by keyboard or at 375×812 | Use case/responsive observation | Keyboard completion/filter and overflow check |

Exit required explicit outcomes and evidence for all four cases, a frozen
planning baseline and a bounded summary with residual risks.

## 2. Analysis and design matrix

| ID | Area | Risk | Technique | Oracle | Priority |
| --- | --- | --- | --- | --- | --- |
| COND-01 | Task creation | Invalid data | Equivalence partitioning/BVA | No task for empty or whitespace input | P0 |
| COND-02 | Persistence | Data/state loss | State transition | Exact Unicode text and active count survive reload | P0 |
| COND-03 | Completion/filter | Keyboard operability | Use case | Space completes; Completed filter exposes the task | P1 |
| COND-04 | Mobile layout | Horizontal overflow | Responsive observation | `scrollWidth <= clientWidth` at 375×812 | P1 |

## 3. Execution ledger

| Case | Result | Verification | Actual result | Evidence |
| --- | --- | --- | --- | --- |
| TC-001 | PASS | VERIFIED | Empty and three-space submissions left task count at 0 | `evidence/TC-001.json` |
| TC-002 | PASS | VERIFIED | `Buy teh tarik ☕ 测试` and `1 item left` survived reload | `evidence/TC-002.json` |
| TC-003 | PASS | VERIFIED | Keyboard-only toggle and filter showed the completed Unicode task | `evidence/TC-003.json` |
| TC-004 | PASS | VERIFIED | App visible; scrollWidth=375 and clientWidth=375 | `evidence/TC-004.json`, mobile screenshot |

Totals: **PASS 4 | FAIL 0 | BLOCKED 0 | INCONCLUSIVE 0 | UNTESTED 0**

The event order was `RUN_INITIALIZED → TEST_PLAN_RECORDED →
TEST_DESIGN_RECORDED → PLANNING_BASELINE_FROZEN → TEST_EXECUTED`. Plan and
design integrity both passed.

## 4. Defect summary

No defect was observed in the four tested behaviors. No defect report was
created. This is not proof that the application is defect-free.

## 5. Non-functional observation

**NFR-001 — RESPONSIVE**  
**Method:** Reloaded the completed-task workflow at 375×812, measured document
scroll width and client width, and captured a full-page screenshot.  
**Result:** The application remained visible; both widths were 375 pixels.  
**Classification:** PASS for this viewport and workflow only.  
**Limitations:** Other devices, zoom levels, orientation changes, browsers and
assistive technologies were not tested.

## 6. AI-use log

| AI contribution | Human/tool validation | Disposition |
| --- | --- | --- |
| Structured risks into ISTQB-named techniques and normalized English wording | Browser execution produced separate JSON evidence; counts and hashes were checked independently | Accepted after verification |
| Suggested that a clean run should not require a reproduced defect | Red test reproduced the scorecard failure; minimal fix retained an INCONCLUSIVE gate for unresolved FAILs; 229-test isolated regression passed | Accepted after TDD |

## 7. Final test summary

Four risk-based cases covered invalid-input partitions, Unicode persistence,
active-to-completed state transition, keyboard-only operation and a 375×812
responsive observation. All four cases passed with separate evidence.

No defect was observed in this bounded scope. Other browsers, assistive
technologies, very long values, multi-tab concurrency, storage exhaustion,
network failures and server-side behavior were not tested.

**Release recommendation:** CONDITIONAL-GO  
**Confidence:** Moderate for the four tested client-side behaviors only.  
**Rationale:** The tested workflow behaved consistently, but the small sample
does not support a general production-readiness claim.
