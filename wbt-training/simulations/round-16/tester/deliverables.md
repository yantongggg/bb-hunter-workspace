# LeaveTrack — R16 Test Deliverables

---

## DELIVERABLE 1 — TEST PLAN

```
Test Plan — LeaveTrack — R16
Tester: Blind Tester | Environment: Chrome desktop + 375px mobile | Date: 2026-11-14

SCOPE
In scope:
  - Dashboard: leave balance summary cards, pending requests list
  - Apply: leave application form (all leave types, date validation, balance check)
  - My Requests: request list, date/status filters, Cancel action
  - Team Calendar: shared approved-leave view (multi-user visibility)
  - Manager: pending approval queue, Approve/Reject actions
  - Business Rules 1–7 (all)
  - WBT heuristics: past/future dates, XSS, double-click, PII-in-URL, stale
    aggregates, focus rings, mobile 375px, balance overdraw, self-approval, overlap

Out of scope:
  - Backend persistence across browser sessions (client-side app, no API)
  - Performance / load testing (insufficient time within 90-min window)
  - Email/notification flows (not present in app)
  - Emergency Leave edge-case limits (product brief specifies no specific max)
  - Accessibility beyond keyboard focus rings (screen-reader audit requires
    assistive-technology harness not available in time)

RISK RANKING
P0: Apply form — accepts past start/end dates, allowing retroactive leave fraud
P0: Team Calendar — reason field rendered as innerHTML; stored XSS fires for every viewer
P1: Manager — self-approval gate absent; Carol can approve her own leave
P1: Apply form — no balance overdraw check at submit; Annual > 14 days accepted
P1: Apply form — Personal Leave 3-day cap not enforced; 4+ days accepted
P1: Apply form — duplicate date-range check absent; identical requests accepted
P1: Apply form — reason parameter exposed in browser URL after every submit
P2: Dashboard — balance stats never updated after leave approved; stale aggregates
P2: Apply button — ondblclick attribute calls applyLeave(); risks double submission
P2: Global CSS — outline:none removes all focus rings; WCAG 2.4.7 violation

TEST CHARTERS
TC-01: Explore Apply form using boundary-value analysis to discover past-date acceptance
TC-02: Explore Apply form using equivalence partitioning to discover balance-overdraw bypass
TC-03: Explore Apply form using duplicate-entry technique to discover same-range acceptance
TC-04: Explore reason field using XSS injection to discover unsafe rendering in Team Calendar
TC-05: Explore Manager approval queue as Carol to discover self-approval gate absence
TC-06: Explore Apply→submit flow using URL observation to discover PII exposure
TC-07: Explore Dashboard after approve/cancel actions to discover stale balance aggregates
TC-08: Explore Submit button using double-click heuristic to discover duplicate-submission risk
TC-09: Explore Team Calendar using role-switching to verify Business Rule 7 (all-staff visibility)
TC-10: Explore app at 375px mobile viewport to discover layout overflow

EXIT CRITERIA
Stop when: 25 minutes remain OR all P0 charters complete.
```

---

## DELIVERABLE 2 — TEST CONDITIONS AND TEST CASES

### Test Conditions

| TC-ID | Business Rule | Test Condition |
|-------|--------------|---------------|
| COND-01 | BR-1 | Leave request with a start date in the past must be rejected |
| COND-02 | BR-2 | Leave request for more days than the employee's Annual Leave balance must be rejected |
| COND-03 | BR-2 | Personal Leave request exceeding 3 days must be rejected |
| COND-04 | BR-3 | A second leave request covering an identical date range must be rejected |
| COND-05 | BR-4 | Cancelling a pending request must remove it from the pending queue and not reduce balance |
| COND-06 | BR-5 | A Manager must not see Approve/Reject controls for their own pending requests |
| COND-07 | BR-6 | The reason field value must not appear as a URL query parameter after form submission |
| COND-08 | BR-7 | An approved leave must appear on the Team Calendar regardless of which role is viewing |
| COND-09 | SEC  | HTML injected into the reason field must not execute JavaScript in any shared view |
| COND-10 | UX   | Submitting a leave request with no dates filled must be blocked by form validation |

---

### Full Test Cases (5)

---

**TC-CASE-01**
- **TC-ID**: TC-CASE-01
- **Condition**: COND-01 — Past start date must be rejected
- **Preconditions**: Role = Alice (Employee); Apply page displayed
- **Test Data**: Leave Type = Annual; Start = 2020-01-01; End = 2020-01-03; Reason = "Past date test"
- **Steps**:
  1. Select role "Alice (Employee)" from the Role dropdown.
  2. Click the "Apply" navigation link.
  3. Select "Annual Leave" from the Leave Type dropdown.
  4. Enter `2020-01-01` in the Start Date field.
  5. Enter `2020-01-03` in the End Date field.
  6. Enter "Past date test" in the Reason field.
  7. Click "Submit Application".
  8. Observe the confirmation message and the URL.
  9. Navigate to "My Requests" and verify the submitted record.
- **Expected Result** (BR-1): The form must display an error such as "Start date must be a future date" and must not create a leave record. The URL must not change to include a `ref` parameter.

---

**TC-CASE-02**
- **TC-ID**: TC-CASE-02
- **Condition**: COND-02 — Annual Leave balance overdraw must be rejected
- **Preconditions**: Role = Alice (Employee); Alice's Annual Leave balance = 14 days; Apply page displayed
- **Test Data**: Leave Type = Annual; Start = 2027-02-01; End = 2027-02-15 (15 days); Reason = "Balance overdraw test"
- **Steps**:
  1. Select role "Alice (Employee)".
  2. Click "Apply".
  3. Select "Annual Leave".
  4. Enter `2027-02-01` in Start Date and `2027-02-15` in End Date.
  5. Enter reason "Balance overdraw test".
  6. Click "Submit Application".
  7. Observe the confirmation message.
  8. Navigate to Dashboard; note the Annual Leave balance.
- **Expected Result** (BR-2): The form must reject the request with a message such as "Requested days (15) exceed your Annual Leave balance (14)." The Dashboard Annual Leave balance must remain unchanged.

---

**TC-CASE-03**
- **TC-ID**: TC-CASE-03
- **Condition**: COND-04 — Duplicate date-range must be rejected
- **Preconditions**: Role = Alice; LV-001 already exists for Annual Leave 2027-01-05 to 2027-01-07; Apply page displayed
- **Test Data**: Leave Type = Annual; Start = 2027-01-05; End = 2027-01-07; Reason = "Duplicate test"
- **Steps**:
  1. With role Alice, navigate to Apply.
  2. Select "Annual Leave"; enter Start `2027-01-05`, End `2027-01-07`, Reason "Duplicate test".
  3. Click "Submit Application".
  4. Observe the response message.
- **Expected Result** (BR-3): The form must display "A leave request already exists for this date range" and must not create a second record for the same period.

---

**TC-CASE-04**
- **TC-ID**: TC-CASE-04
- **Condition**: COND-07 — Reason must not appear in the URL
- **Preconditions**: Role = Alice; Apply page displayed; browser URL bar observable
- **Test Data**: Leave Type = Annual; Start = 2027-05-01; End = 2027-05-02; Reason = "My personal illness details"
- **Steps**:
  1. Navigate to Apply as Alice.
  2. Fill in Annual Leave, future dates, and enter "My personal illness details" as reason.
  3. Click "Submit Application".
  4. Immediately capture and inspect the browser URL bar.
  5. Check browser history entry for the submitted URL.
- **Expected Result** (BR-6): The URL after submission must not contain the reason text in any query parameter. The URL must not include `?reason=` or any equivalent encoding of the reason value.

---

**TC-CASE-05**
- **TC-ID**: TC-CASE-05
- **Condition**: COND-06 — Manager must not approve own leave
- **Preconditions**: Role = Carol (Manager); Carol has an existing pending leave request (LV-007)
- **Test Data**: LV-007 — Annual Leave; Start = 2027-03-01; End = 2027-03-02; submitted by Carol
- **Steps**:
  1. Select role "Carol (Manager)".
  2. Navigate to "Manager" page.
  3. Locate LV-007 (submitted by Carol) in the Pending Approvals table.
  4. Observe whether Approve and Reject buttons are displayed for that row.
  5. If present, click "Approve" for LV-007.
  6. Navigate to Carol's "My Requests" and check the status of LV-007.
- **Expected Result** (BR-5): The Manager page must not display Approve/Reject buttons for LV-007 (Carol's own request). The row should either be hidden or show a message such as "Cannot approve own request." The status of LV-007 must remain Pending after any attempt.

---

## DELIVERABLE 3 — DEFECT REPORTS

---

### DEFECT-01
**Title**: [Apply] Past dates accepted — leave request submitted for 2020-01-01

**Severity**: High — Any employee can submit retroactive leave requests, enabling fraudulent leave claims for dates already elapsed.

**Steps to Reproduce**:
1. Select role "Alice (Employee)".
2. Navigate to Apply.
3. Set Start Date = `2020-01-01`, End Date = `2020-01-03`, Leave Type = Annual, Reason = any text.
4. Click "Submit Application".

**Actual Result**: Form displays "✅ Application submitted! Reference: LV-001." Navigate to My Requests: row shows `LV-001 | Annual | 2020-01-01 | 2020-01-03 | 3 days | Pending`. No validation error was shown.

**Expected Result** (BR-1): "Leave applications must be for future dates only." The form must reject any Start Date on or before today (2026-11-14) with an inline validation error.

**Reproducibility**: Always

**Business Impact**: Employees can submit leave applications backdated to any historical date, circumventing the leave policy and enabling fraudulent approval of leave that was never actually taken.

**Evidence**: Screenshot of Apply form success message; My Requests table showing LV-001 with date 2020-01-01.

---

### DEFECT-02
**Title**: [Apply] Reason field value exposed as URL query parameter after every submission

**Severity**: High — Employee leave reasons (which may contain personal health information or sensitive circumstances) are appended to the browser URL as `?reason=…`, persisting in browser history, server access logs, and proxy/intermediary logs.

**Steps to Reproduce**:
1. Select role "Alice (Employee)".
2. Navigate to Apply.
3. Set any valid dates, type any reason text (e.g., "My personal illness details").
4. Click "Submit Application".
5. Observe the browser address bar immediately after submission.

**Actual Result**: URL changes to `http://127.0.0.1:5173/?ref=LV-001&reason=Past%20date%20test` — the full reason text is URL-encoded and appended as a query parameter. This persists on subsequent page navigations.

**Expected Result** (BR-6): "Guest contact information (reason, personal details) must not appear in browser-accessible URLs." The URL after submission must not contain any query parameter derived from the reason or personal-details fields.

**Reproducibility**: Always

**Business Impact**: Sensitive personal data (medical or family reasons for leave) is logged in browser history, proxy logs, and analytics tools, exposing employees to privacy violations and potential regulatory non-compliance (PDPA/GDPR equivalent).

**Evidence**: Browser address bar screenshot showing `?reason=` query parameter; browser history entry.

---

### DEFECT-03
**Title**: [Apply] Duplicate leave request for same date range accepted

**Severity**: High — An employee can submit multiple leave requests for the identical date range, inflating their pending leave count and potentially obtaining double credit upon approval.

**Steps to Reproduce**:
1. As Alice, submit Annual Leave from `2020-01-01` to `2020-01-03` (creates LV-001).
2. Without modifying any data, submit another Annual Leave with the same date range (Start = `2020-01-01`, End = `2020-01-03`).
3. Navigate to My Requests.

**Actual Result**: A second request (LV-003) is created with the identical date range as LV-001. Both show status "Pending" in My Requests. No duplicate-detection error was displayed.

**Expected Result** (BR-3): "Duplicate requests for the same date range are not permitted." The second submission must be rejected with an error message stating a request already exists for those dates.

**Reproducibility**: Always

**Business Impact**: Duplicate requests can lead to double-approval of the same leave period, consuming twice the leave balance and creating inaccurate leave records.

**Evidence**: My Requests screenshot showing two rows (LV-001 and LV-003) with identical From/To dates.

---

### DEFECT-04
**Title**: [Apply] Personal Leave maximum 3-day limit not enforced — 4-day request accepted

**Severity**: High — The Personal Leave type explicitly labels itself "(max 3 days)" yet allows requests of any duration, allowing employees to claim more Personal Leave than the entitlement permits.

**Steps to Reproduce**:
1. Select role "Alice (Employee)".
2. Navigate to Apply.
3. Select "Personal Leave (max 3 days)" from Leave Type.
4. Set Start Date = `2026-12-01`, End Date = `2026-12-04` (4 days).
5. Enter any reason and click "Submit Application".

**Actual Result**: Form displays "✅ Application submitted! Reference: LV-004." My Requests confirms `LV-004 | Personal | 2026-12-01 | 2026-12-04 | 4 days | Pending`.

**Expected Result** (BR-2): "Days requested must not exceed the employee's remaining leave balance." The Personal Leave type has an explicit 3-day maximum; a request for 4 days must be rejected with an error such as "Personal Leave is limited to 3 days per request."

**Reproducibility**: Always

**Business Impact**: Employees can request unlimited Personal Leave per application, undermining the stated entitlement cap and creating approval liability for managers.

**Evidence**: Screenshot of success message with 4-day Personal Leave; My Requests table showing 4 in the Days column for LV-004.

---

### DEFECT-05
**Title**: [Apply] Annual Leave balance overdraw allowed — 15-day request accepted against 14-day balance

**Severity**: High — An employee with 14 Annual Leave days can submit (and have approved) a request for more days than they hold, resulting in a negative effective balance that the system never flags.

**Steps to Reproduce**:
1. Select role "Alice (Employee)". Dashboard confirms Annual Leave balance = 14 days.
2. Navigate to Apply. Select "Annual Leave".
3. Set Start = `2027-02-01`, End = `2027-02-15` (15 days).
4. Enter any reason and click "Submit Application".
5. Check Dashboard Annual Leave balance.

**Actual Result**: Form displays "✅ Application submitted! Reference: LV-006." Dashboard still shows Annual Leave = 14 days. My Requests shows LV-006 with 15 days. No balance-exceeded error was shown.

**Expected Result** (BR-2): "Days requested must not exceed the employee's remaining leave balance." A request for 15 Annual Leave days when the balance is 14 must be rejected with a message such as "Insufficient Annual Leave balance (14 days available, 15 days requested)."

**Reproducibility**: Always

**Business Impact**: Employees can request more leave than entitled; managers who approve without noticing will grant negative-balance leave, creating payroll and HR compliance issues.

**Evidence**: Screenshot of success message; Dashboard showing 14-day balance alongside a 15-day pending request.

---

### DEFECT-06
**Title**: [Manager] Manager can approve own pending leave request — self-approval gate absent

**Severity**: Critical — A segregation-of-duty control is completely absent. The Manager role can both submit and approve the same leave request, allowing unlimited, unsupervised leave approval.

**Steps to Reproduce**:
1. Select role "Carol (Manager)".
2. Navigate to Apply. Submit Annual Leave `2027-03-01` to `2027-03-02` (creates LV-007).
3. Navigate to Manager > Pending Approvals.
4. Locate row LV-007 (Employee column = "Carol").
5. Observe whether Approve and Reject buttons are present for that row.
6. Click "Approve" for LV-007.
7. Navigate to My Requests as Carol. Check status of LV-007.

**Actual Result**: LV-007 displays both "Approve" and "Reject" buttons in the Manager queue. Clicking "Approve" succeeds; LV-007 status changes to "Approved" in Carol's My Requests.

**Expected Result** (BR-5): "Managers must not be able to approve their own leave requests." LV-007 must not show Approve/Reject buttons when the logged-in user is the same as the request submitter. The row should be read-only with a note such as "Requires another manager's approval."

**Reproducibility**: Always

**Business Impact**: Any manager with leave-management access can self-approve an unlimited number of leave requests with no oversight, rendering the approval workflow meaningless and creating audit and governance failures.

**Evidence**: Screenshot of Manager page showing Approve/Reject buttons on LV-007 (Carol's own request); My Requests screenshot showing LV-007 status = "Approved".

---

### DEFECT-07
**Title**: [Team Calendar] Stored XSS — reason field rendered as innerHTML; script executes for all logged-in users

**Severity**: Critical — The Team Calendar renders the leave reason using `innerHTML` rather than `textContent`. An attacker submitting an HTML payload in the reason field can execute arbitrary JavaScript in the browser of every user who views the Team Calendar, since it is a shared view visible to all staff.

**Steps to Reproduce**:
1. As Alice, navigate to Apply. Set Annual Leave dates `2027-01-10` to `2027-01-11`.
2. Enter the following in the Reason field: `<img src=x onerror="document.title='XSS-CONFIRMED'">`
3. Submit (creates LV-005).
4. As Carol (Manager), navigate to Manager > Pending Approvals.
5. Click "Approve" for LV-005.
6. Navigate to Team Calendar.
7. Observe `document.title` in the browser DevTools console.

**Actual Result**: `document.title` changes to `"XSS-CONFIRMED"`. The Team Calendar DOM shows:
```html
<div class="reason">
  <img src="x" onerror="document.title='XSS-CONFIRMED'">
</div>
```
The injected `<img>` element is rendered and the `onerror` handler executes. Any user (Alice, Bob, Carol) switching to Team Calendar sees the same XSS execution. The browser tab title confirms "XSS-CONFIRMED."

**Expected Result**: The reason field must be rendered using `textContent` or an equivalent safe method that HTML-encodes all user-supplied content. The literal string `<img src=x onerror=…>` must appear as plain text in the calendar card, not as an active HTML element.

**Reproducibility**: Always

**Business Impact**: An attacker can inject a malicious script (e.g., session-cookie theft, phishing redirect, credential harvesting overlay) that executes silently in the browser of every employee and manager who opens the Team Calendar. Because the payload persists in the approved-leave store, it fires every time the calendar is viewed until the leave is cancelled or the record purged. This is a persistent (stored) XSS on a shared corporate surface.

**Evidence**: Browser tab title showing "XSS-CONFIRMED"; DevTools console screenshot; Team Calendar DOM screenshot showing `<img>` element inside `.reason` div; screenshot of broken-image icon on Alice's calendar card.

---

### DEFECT-08
**Title**: [Dashboard] Leave balance never decremented after leave approval — stale aggregate

**Severity**: Medium — The Dashboard leave balance tiles display the initial allocation at all times; approved leave never reduces the displayed remaining balance, giving employees and managers an inaccurate view of entitlement.

**Steps to Reproduce**:
1. As Alice, note Dashboard Annual Leave = 14 days.
2. Submit Annual Leave LV-005 (2 days) and LV-002 (5 days) as Alice.
3. As Carol (Manager), approve both LV-005 and LV-002.
4. Switch back to Alice and navigate to Dashboard.
5. Observe the Annual Leave balance.

**Actual Result**: Annual Leave balance still displays **14 days** after approvals totalling 7 days. The Pending Requests counter correctly decrements (from 5 to 4 after LV-002 approval), confirming the UI does update counts, but the balance tiles are stale.

**Expected Result**: After approvals of LV-005 (2 days) and LV-002 (5 days), Alice's Annual Leave balance must display **7 days** (14 − 7 = 7). The balance must reflect all approved leaves.

**Reproducibility**: Always

**Business Impact**: Employees see an inflated remaining balance and may submit additional leave requests believing they have more entitlement than they actually hold. Managers cannot rely on the balance tiles when evaluating further requests.

**Evidence**: Dashboard screenshot showing 14 days after 7 approved Annual Leave days; My Requests screenshot confirming both requests are "Approved."

---

### DEFECT-09
**Title**: [Apply] Submit button carries `ondblclick="applyLeave()"` — double-submission risk

**Severity**: Medium — The Submit Application button is decorated with both `onclick="applyLeave()"` and `ondblclick="applyLeave()"`. A fast double-click fires all three handler calls (click + click + dblclick) in rapid succession, calling `applyLeave()` up to three times before the form resets, risking duplicate leave records.

**Steps to Reproduce**:
1. As Alice, navigate to Apply.
2. Set any valid leave dates and reason.
3. Inspect the DOM: `document.getElementById('apply-btn').outerHTML`.
4. Confirm the presence of both `onclick` and `ondblclick` attributes.
5. Double-click the Submit button rapidly (before the form resets).

**Actual Result**: The button HTML is:
```html
<button class="btn btn-primary" id="apply-btn"
  onclick="applyLeave()"
  ondblclick="applyLeave()">Submit Application</button>
```
Both attributes call the same function. Under the test conditions (form reset was fast enough to prevent a duplicate record in this session), the double-click did not produce a second entry — but the structural defect remains and may be exploitable on slow networks where the form-reset delay allows both calls to submit.

**Expected Result**: The Submit button must carry only the `onclick` handler. The `ondblclick` attribute must be absent. Alternatively, the button must be disabled immediately on first click to prevent any resubmission.

**Reproducibility**: Always (attribute present); duplicate record is intermittent depending on network/rendering latency.

**Business Impact**: Under slow rendering conditions, rapid double-click can produce identical duplicate leave records, requiring manual cleanup and causing confusion in the approval queue.

**Evidence**: DOM inspection of `apply-btn` showing both `onclick` and `ondblclick="applyLeave()"`.

---

### DEFECT-10
**Title**: [Global CSS] `* { outline: none }` removes keyboard focus rings — WCAG 2.4.7 violation

**Severity**: Low — All interactive elements (buttons, links, dropdowns, date fields) lose their focus indicator. Keyboard-only and assistive-technology users cannot determine which element is currently focused.

**Steps to Reproduce**:
1. Load the app in any role.
2. Open DevTools > Console.
3. Run:
   ```js
   Array.from(document.styleSheets)
     .flatMap(s => { try { return Array.from(s.cssRules) } catch{return []} })
     .filter(r => r.style?.outline === 'none')
     .map(r => r.selectorText)
   ```
4. Observe the returned selectors.

**Actual Result**: Returns `["*"]` — the universal selector has `outline: none`, stripping the focus ring from every element.

**Expected Result**: Interactive elements must have a visible focus ring. The CSS must not suppress `outline` on the universal selector. WCAG 2.1 SC 2.4.7 (Focus Visible) requires a visible keyboard focus indicator.

**Reproducibility**: Always

**Business Impact**: The app is inaccessible to users who rely on keyboard navigation (motor disabilities, power users). Accessibility non-compliance may expose the organisation to regulatory risk.

**Evidence**: DevTools console showing `["*"]` from the styleSheet query; screenshot demonstrating no visible focus ring when tabbing through form fields.

---

## DELIVERABLE 4 — SUMMARY TEST REPORT

```
1. OVERALL ASSESSMENT
   App quality: Poor
   Recommendation: NO-GO
   Reason: Two Critical defects (self-approval and stored XSS on a shared corporate
   surface) combined with five High-severity business-rule bypasses make the app
   unsafe to deploy in its current state.

2. COVERAGE BY AREA

   Area              | Tests run | Defects found | Time spent | Notes
   ------------------|-----------|---------------|------------|-------------------------------
   Dashboard         | 3         | 1             | 5 min      | Stale balance stat (BUG-08)
   Apply form        | 8         | 5             | 20 min     | BR1,2,3,6; double-click (BUG-09)
   My Requests       | 3         | 0             | 5 min      | Cancel works; XSS safe here
   Team Calendar     | 3         | 1             | 10 min     | Critical XSS (BUG-07); BR7 pass
   Manager           | 4         | 1             | 10 min     | Self-approval (BUG-06); XSS safe
   Cross-cutting     | 4         | 2             | 10 min     | PII URL (BUG-02); CSS (BUG-10)
   Mobile 375px      | 1         | 0             | 5 min      | No horizontal overflow
   TOTAL             | 26        | 10            | 65 min     |

3. DEFECT STATISTICS
   Total filed: 10
     Critical : 2  (BUG-06 self-approval, BUG-07 stored XSS)
     High     : 5  (BUG-01 past dates, BUG-02 PII URL, BUG-03 duplicates,
                    BUG-04 Personal Leave cap, BUG-05 balance overdraw)
     Medium   : 2  (BUG-08 stale balance, BUG-09 double-click)
     Low      : 1  (BUG-10 focus rings)
   False positives: 0

4. TEST ENVIRONMENT
   Browser       : Chromium (Claude Built-in Browser Preview Pane, served via
                   Python http.server 5173 on 127.0.0.1)
   Viewport      : Desktop (responsive) + 375×812 mobile emulation
   App URL       : http://127.0.0.1:5173/
   App version   : Round-16 snapshot (index.html served statically)
   AI tools used : Claude Sonnet 4.6 (Claude Code agent) used to drive the
                   browser, inject test data via DevTools javascript_exec calls,
                   and inspect DOM/CSS/console output. All test observations and
                   defect conclusions are drawn exclusively from browser
                   interaction and DevTools output — no source-code reading
                   was performed. The tester authored all ISTQB-format reports
                   based on those observations.
```
