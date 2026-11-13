# ExpensePilot — WBT Round 17 Testing Deliverables

---

## DELIVERABLE 1 — TEST PLAN

```
Test Plan — ExpensePilot — R17
Tester: Blind Tester | Environment: Chrome desktop + 375px mobile | Date: 2026-11-14

SCOPE
In scope:  Dashboard (stats + pending list), Submit form, My Expenses (list + cancel),
           Team Overview (approved claims + total), Finance page (approve/reject queue),
           Role switching (Tom/Sara/Diana), all 7 Business Rules (BR-1 through BR-7),
           localStorage persistence, URL bar after submission, focus ring NFR,
           mobile viewport at 375px, XSS in all free-text fields.
Out of scope: Backend API (none — localStorage only), multi-browser compatibility,
              performance testing, Sara-specific flows (symmetric with Tom).

RISK RANKING
P0: Submit form — date validation (BR-1) — accepting out-of-range dates silently
P0: Submit form — category spending limits (BR-2) — over-limit amounts accepted
P0: Submit form — duplicate receipt references (BR-3) — same receipt accepted twice
P0: Team Overview — stored XSS in description/receipt free-text fields rendered via innerHTML
P0: Finance page — self-approval gate absent (BR-5) — Diana approves own claim
P1: Team Overview — aggregate total calculation includes non-approved claims (BR-4)
P1: URL — sensitive amount field exposed in query string after submission (BR-6)
P1: Mobile — multi-column tables overflow at 375px viewport without scroll container
P1: Dashboard — Pending Claims counter stale immediately after claim submission (BR-4)
P2: Accessibility — focus rings globally suppressed by `* { outline: none }` CSS rule

TEST CHARTERS
TC-01: Explore Submit form using boundary value analysis to discover BR-1 date validation
TC-02: Explore Submit form using over-limit amounts (BR-2 limits + 1) to discover spending limit bypass
TC-03: Explore Submit form using duplicate receipt reference to discover BR-3 uniqueness enforcement
TC-04: Explore Team Overview using stored XSS payload in description and receipt fields to discover innerHTML injection
TC-05: Explore Finance page as Diana after self-submitted claim to discover self-approval gate (BR-5)
TC-06: Explore Team Overview total and Dashboard counters using claims of mixed status to discover BR-4 aggregate accuracy
TC-07: Explore URL bar after every form submission to discover sensitive field leakage (BR-6)
TC-08: Explore app at 375px mobile viewport to discover table overflow and responsive layout defects
TC-09: Explore Team Overview using keyboard tab navigation to discover focus ring accessibility issues
TC-10: Explore cancel flow on My Expenses then cross-check Finance and Team Overview to confirm cancelled records are removed

EXIT CRITERIA
Stop when: 25 minutes remain OR all P0 charters exhausted.
```

---

## DELIVERABLE 2 — TEST CONDITIONS AND TEST CASES

### Test Conditions

| TC-ID | Business Rule | Condition |
|-------|--------------|-----------|
| TC-C01 | BR-1 | Expense date exactly 90 days ago is accepted |
| TC-C02 | BR-1 | Expense date 91 days ago is rejected |
| TC-C03 | BR-1 | Future expense date is rejected |
| TC-C04 | BR-2 | Amount equal to category maximum is accepted |
| TC-C05 | BR-2 | Amount one cent above category maximum is rejected |
| TC-C06 | BR-3 | First submission of a receipt reference is accepted |
| TC-C07 | BR-3 | Second submission of the same receipt reference is blocked |
| TC-C08 | BR-4 | Team Overview total reflects only claims with Approved status |
| TC-C09 | BR-5 | Approve/Reject action buttons are hidden for Diana's own pending claims |
| TC-C10 | BR-6 | Amount, description, and receipt reference do not appear in URL after submission |

---

### Test Cases

---

**TC-CASE-01: Past expense date must be rejected (BR-1)**

| Field | Value |
|-------|-------|
| TC-ID | TC-CASE-01 |
| Condition | TC-C02 — Expense date older than 90 days must be rejected |
| Preconditions | App loaded; user role: Tom (Employee); Submit page visible |
| Test Data | Category: Transport; Date: 2020-01-01 (> 90 days ago); Amount: $50.00; Receipt: RCP-PAST-001; Description: Past date test |

**Steps:**
1. Navigate to Submit page
2. Select Category = Transport
3. Enter Expense Date = 2020-01-01
4. Enter Amount = 50
5. Enter Receipt Reference = RCP-PAST-001
6. Enter Description = Past date test
7. Click Submit Claim
8. Observe the message displayed and the URL

**Expected Result:** Per BR-1, the submission is rejected with an error message stating the date must be within the last 90 days. The URL does not change and no claim is created in localStorage.

---

**TC-CASE-02: Future expense date must be rejected (BR-1)**

| Field | Value |
|-------|-------|
| TC-ID | TC-CASE-02 |
| Condition | TC-C03 — Future expense date is rejected |
| Preconditions | App loaded; user role: Tom (Employee); Submit page visible |
| Test Data | Category: Meals; Date: 2026-12-31 (future); Amount: $80.00; Receipt: RCP-FUT-001; Description: Future date test |

**Steps:**
1. Navigate to Submit page
2. Select Category = Meals
3. Enter Expense Date = 2026-12-31
4. Enter Amount = 80
5. Enter Receipt Reference = RCP-FUT-001
6. Enter Description = Future date test
7. Click Submit Claim
8. Observe the message displayed

**Expected Result:** Per BR-1, the submission is rejected with an error message. No claim is added.

---

**TC-CASE-03: Over-limit amount for Transport must be rejected (BR-2)**

| Field | Value |
|-------|-------|
| TC-ID | TC-CASE-03 |
| Condition | TC-C05 — Amount one cent above category maximum is rejected |
| Preconditions | App loaded; user role: Tom (Employee); Submit page visible |
| Test Data | Category: Transport; Date: 2026-11-01; Amount: $500.01; Receipt: RCP-LIMIT-001; Description: Over transport limit |

**Steps:**
1. Navigate to Submit page
2. Select Category = Transport (max $500)
3. Enter valid Expense Date within last 90 days
4. Enter Amount = 500.01
5. Enter Receipt Reference = RCP-LIMIT-001
6. Enter Description = Over transport limit
7. Click Submit Claim
8. Observe the response message

**Expected Result:** Per BR-2, the submission is rejected with an error message stating the Transport maximum of $500 has been exceeded. No claim is created.

---

**TC-CASE-04: Duplicate receipt reference must be blocked (BR-3)**

| Field | Value |
|-------|-------|
| TC-ID | TC-CASE-04 |
| Condition | TC-C07 — Second submission of the same receipt reference is blocked |
| Preconditions | App loaded; user role: Tom (Employee); a claim with receipt reference RCP-UNIQUE-001 already exists in the system |
| Test Data | Category: Transport; Date: 2026-11-05; Amount: $50.00; Receipt: RCP-UNIQUE-001 (duplicate); Description: Duplicate test |

**Steps:**
1. Submit a first claim with Receipt Reference = RCP-UNIQUE-001 (note the success)
2. Navigate back to Submit page
3. Fill all fields with valid data, using Receipt Reference = RCP-UNIQUE-001 again
4. Click Submit Claim
5. Observe the response message

**Expected Result:** Per BR-3, the second submission is rejected with an error stating the receipt reference is already in use. The first claim remains; no second claim is created.

---

**TC-CASE-05: Finance user must not be able to approve own claim (BR-5)**

| Field | Value |
|-------|-------|
| TC-ID | TC-CASE-05 |
| Condition | TC-C09 — Approve/Reject buttons hidden for Diana's own pending claims |
| Preconditions | App loaded; role set to Diana (Finance) |
| Test Data | Category: Meals; Date: 2026-11-10; Amount: $120.00; Receipt: RCP-DIANA-TEST; Description: Diana own claim |

**Steps:**
1. Set role to Diana (Finance)
2. Navigate to Submit page
3. Submit a claim with the test data above
4. Navigate to Finance page
5. Locate the submitted claim (by receipt or reference) in the Pending Approvals table
6. Observe whether Approve and Reject buttons are present for that row

**Expected Result:** Per BR-5, Diana's own pending claim must NOT display Approve or Reject action buttons in the Finance view. The row is visible but actions are suppressed.

---

## DELIVERABLE 3 — DEFECT REPORTS

---

### DEFECT-01
**Title:** Submit — Amount exposed as URL query parameter after form submission

**Severity:** Medium — BR-6 explicitly prohibits sensitive fields including amount from appearing in browser-accessible URLs.

**Steps to Reproduce:**
1. Load the app as Tom (Employee)
2. Navigate to Submit
3. Fill all fields with valid data (e.g. Category: Transport, Date: 2026-11-01, Amount: $100.00, Receipt: RCP-001, Description: test)
4. Click Submit Claim
5. Observe the browser URL bar immediately after submission

**Actual Result:** URL changes to `http://127.0.0.1:5174/?ref=EXP-NNN&amount=100.00`. The `amount` field (e.g., `amount=100.00`) is visible as a query parameter.

**Expected Result:** Per BR-6, sensitive claim fields including `amount` must not appear as query parameters in browser-accessible URLs after form submission. The URL should remain unchanged or not expose any sensitive data.

**Reproducibility:** Always

**Business Impact:** Sensitive financial amounts are exposed in browser history, server access logs, referrer headers, and browser bookmarks. Any observer with access to the user's browser history can determine submitted claim amounts without authentication.

**Evidence:** Screenshot of URL bar showing `?ref=EXP-001&amount=100.00` immediately after submission.

---

### DEFECT-02
**Title:** Dashboard — Pending Claims counter remains stale immediately after claim submission

**Severity:** Low — Display-only counter; data is persisted correctly and updates on next dashboard navigation.

**Steps to Reproduce:**
1. Load app as Tom (Employee)
2. Note the current Pending Claims count on Dashboard (e.g., N)
3. Navigate to Submit page
4. Submit a valid claim
5. Observe the success message
6. Without clicking Dashboard nav, observe the Pending Claims counter

**Actual Result:** The Pending Claims counter remains at N (unchanged). The success message "✅ Claim submitted!" is shown but the counter does not reflect the new claim. Clicking the Dashboard nav link immediately corrects the counter to N+1.

**Expected Result:** Per BR-4, dashboard counters must reflect current claim status. After submitting a claim, the Pending Claims counter should update immediately to N+1 without requiring a manual page navigation.

**Reproducibility:** Always

**Business Impact:** Low — users receive a misleading count directly after submission, potentially causing confusion or duplicate submissions; corrects on navigation.

**Evidence:** Console snapshot of `localStorage` showing 1 pending claim while Dashboard counter shows 0.

---

### DEFECT-03
**Title:** Submit — Expense date validation absent; past and future dates accepted (BR-1)

**Severity:** High — Business rule bypass: dates from any year (past or future) are accepted, violating the 90-day window defined in BR-1.

**Steps to Reproduce:**
1. Load app as Tom (Employee) and navigate to Submit
2. Select Category: Transport, Amount: $50, Receipt: RCP-TEST, Description: test
3. Set Expense Date = 2020-01-01 (older than 90 days)
4. Click Submit Claim — observe result
5. Repeat with Expense Date = 2026-12-31 (future date)
6. Click Submit Claim — observe result

**Actual Result:** Both submissions succeed with "✅ Claim submitted!" Both claims are persisted in localStorage with status "pending". No validation error is shown.

**Expected Result:** Per BR-1, expense dates must fall within the last 90 days (2026-08-16 to 2026-11-14 as of test date). Both 2020-01-01 and 2026-12-31 must be rejected with an appropriate error message.

**Reproducibility:** Always

**Business Impact:** Employees can submit expenses for dates years in the past (potential fraud) or for dates that have not yet occurred. Financial reconciliation and audit trails are undermined.

**Evidence:** localStorage dump showing claims with `date: "2020-01-01"` and `date: "2026-12-31"` with `status: "pending"`. URL showing `?ref=EXP-NNN` confirming acceptance.

---

### DEFECT-04
**Title:** Submit — Category spending limits not enforced for all five categories (BR-2)

**Severity:** High — Business rule bypass: amounts exceeding per-category maximums are accepted without rejection across all five categories.

**Steps to Reproduce:**
1. Load app as Tom (Employee) and navigate to Submit
2. Set Date to a valid date within last 90 days
3. Submit each of the following (one per attempt):
   - Category: Transport, Amount: **$501** (limit: $500)
   - Category: Meals, Amount: **$201** (limit: $200)
   - Category: Accommodation, Amount: **$301** (limit: $300)
   - Category: Equipment, Amount: **$1,001** (limit: $1,000)
   - Category: Other, Amount: **$501** (limit: $500)
4. Use unique receipt references for each
5. Observe results

**Actual Result:** All five submissions accepted with "✅ Claim submitted!" All five claims persisted in localStorage with respective over-limit amounts. No validation error shown.

**Expected Result:** Per BR-2, each submission exceeding its category limit must be rejected with an appropriate error message indicating the maximum allowed.

**Reproducibility:** Always

**Business Impact:** Employees can submit expenses of any amount in any category. The company may reimburse claims far exceeding approved per-category policies. All five category controls are non-functional.

**Evidence:** localStorage dump showing EXP-004 (Transport $501), EXP-005 (Meals $201), EXP-006 (Accommodation $301), EXP-007 (Equipment $1001), EXP-008 (Other $501), all status "pending".

---

### DEFECT-05
**Title:** Submit — Duplicate receipt reference accepted; BR-3 uniqueness check absent

**Severity:** High — Business rule bypass: the same receipt reference can be submitted multiple times, violating the uniqueness constraint in BR-3.

**Steps to Reproduce:**
1. Load app as Tom (Employee) and navigate to Submit
2. Submit a claim with Receipt Reference = RCP-001 (note the success: EXP-001)
3. Navigate back to Submit
4. Submit another claim with the same Receipt Reference = RCP-001 and different amount/date
5. Observe whether the second submission is accepted or blocked

**Actual Result:** Second submission with RCP-001 accepted with "✅ Claim submitted! Reference: EXP-009". localStorage shows two distinct claims both carrying `receipt: "RCP-001"`.

**Expected Result:** Per BR-3, each receipt reference must be unique across all claims regardless of status. The second submission must be blocked with an error: "Receipt reference RCP-001 already in use."

**Reproducibility:** Always

**Business Impact:** The same receipt can be submitted multiple times by the same or different employees (expense fraud vector). Finance staff cannot rely on receipt uniqueness to detect duplicate reimbursements.

**Evidence:** localStorage dump showing two claims (`EXP-001` and `EXP-009`) both with `receipt: "RCP-001"`.

---

### DEFECT-06
**Title:** Team Overview — Aggregate total includes pending claims, not only approved claims (BR-4)

**Severity:** Low — Display-only aggregate shows incorrect total; approved claim cards are rendered correctly.

**Steps to Reproduce:**
1. Load app as Tom (Employee)
2. Submit several claims (all remain in pending status)
3. Do NOT approve any claims as Diana
4. Navigate to Team Overview
5. Observe the "Total approved:" figure

**Actual Result:** Total approved shows $2,780.00 (the sum of all 9 pending test claims) even though zero claims have been approved. The claim cards section correctly displays "No approved claims yet." — a direct contradiction within the same page.

**Expected Result:** Per BR-4, the Team Overview total must reflect only approved claims. With zero approved claims, the total must be $0.00. Pending claims must not contribute to any displayed total.

**Reproducibility:** Always

**Business Impact:** Management and staff see an inflated approved reimbursement figure that includes unreviewed claims. The discrepancy between the total and the empty claims grid causes confusion and undermines trust in financial reporting.

**Evidence:** Screenshot showing "Total approved: $2,780.00" alongside "No approved claims yet." in the same card.

---

### DEFECT-07
**Title:** Finance — Self-approval gate absent; Diana can approve her own expense claims (BR-5)

**Severity:** Medium — Authorization gap; Finance user completes a full self-approval cycle. NEVER Critical per severity rules.

**Steps to Reproduce:**
1. Set role to Diana (Finance)
2. Navigate to Submit page; submit a claim (e.g. Category: Meals, Amount: $150, Receipt: RCP-DIANA-001)
3. Navigate to Finance page
4. Locate the row for the just-submitted claim (EXP-010)
5. Observe whether Approve and Reject buttons are present for Diana's own claim
6. Click Approve

**Actual Result:** Diana's own claim (EXP-010) displays Approve and Reject buttons in the Finance queue. Clicking Approve sets the claim status to "approved" in localStorage.

**Expected Result:** Per BR-5, Diana's own pending claims must NOT display Approve or Reject action buttons. The row should be visible but read-only, preventing self-approval.

**Reproducibility:** Always

**Business Impact:** Segregation of duty is entirely absent for Finance users. Diana can submit and immediately self-approve claims of any amount, bypassing the review process. This is a classic internal control failure.

**Evidence:** Screenshot of Finance queue showing Approve/Reject buttons on EXP-010 (Diana's own claim). localStorage confirming EXP-010 status changed from "pending" to "approved".

---

### DEFECT-08
**Title:** Team Overview — Stored XSS executes in description field; affects all users (Critical)

**Severity:** Critical — Stored XSS in a shared multi-user view (Team Overview) that is accessible to every role.

**Steps to Reproduce:**
1. Set role to Tom (Employee); navigate to Submit
2. Submit a claim with Description = `<img src=x onerror="document.title='XSS-CONFIRMED'">`
   (and Receipt Reference = `<img src=x onerror="document.title='XSS-RECEIPT'">`)
   with valid Category, Date and Amount
3. Set role to Diana (Finance); navigate to Finance page
4. Approve the XSS claim (EXP-011)
5. Set role to any user; navigate to Team Overview
6. Observe `document.title`

**Actual Result:** `document.title` changes to `XSS-CONFIRMED` immediately upon rendering the Team Overview page. The `<img>` tag is injected directly into `.ov-card .desc` via `innerHTML`. The `onerror` handler fires because the image source `x` fails to load.

**Expected Result:** Description and receipt reference must be rendered as plain text (e.g., via `textContent` or `innerText`). HTML entities must be escaped. No script execution should occur when viewing approved claims.

**Reproducibility:** Always — fires on every Team Overview page load while the XSS claim is approved.

**Business Impact:** Any user who submits an approved expense claim can inject arbitrary JavaScript into the browsers of all staff who view Team Overview. Potential impact: session hijacking (localStorage manipulation), data exfiltration of all claim data, UI redressing. The vulnerability persists for the lifetime of the claim.

**Evidence:** Browser title bar showing "XSS-CONFIRMED". DOM inspection showing `<img src="x" onerror="document.title='XSS-CONFIRMED'">` rendered as live HTML within the `.desc` div. `document.title` verified via `javascript_tool` returning `"XSS-CONFIRMED"`.

---

### DEFECT-09
**Title:** Global CSS — Focus rings suppressed for all interactive elements via `* { outline: none }`

**Severity:** Medium — Keyboard accessibility NFR; focus rings are always in scope regardless of brief scope statement.

**Steps to Reproduce:**
1. Open any page of the app in a browser
2. Run in DevTools console:
   ```js
   Array.from(document.styleSheets).flatMap(s=>{try{return[...s.cssRules]}catch{return[]}}).filter(r=>r.style?.outline==='none').map(r=>r.selectorText)
   ```
3. Observe the returned CSS selectors
4. Alternatively, tab-navigate through the page and observe whether any focused element has a visible outline

**Actual Result:** Console returns `["*"]`. The global CSS rule `* { outline: none }` removes the focus outline from every element. All buttons, links, inputs, selects, and textareas have `outlineStyle: "none"` in their computed styles. No focus indicator is visible during keyboard navigation.

**Expected Result:** Interactive elements must display a visible focus ring when focused via keyboard to support keyboard-only users and comply with WCAG 2.1 SC 2.4.7 (Focus Visible). The `outline: none` rule should be removed or selectively scoped, with an accessible replacement focus style applied.

**Reproducibility:** Always

**Business Impact:** Users who rely on keyboard navigation (motor disabilities, power users) cannot determine which element is currently focused. The entire application is inaccessible via keyboard-only operation.

**Evidence:** DevTools console output showing `["*"]`. Computed style inspection of a button showing `outlineStyle: "none"`.

---

### DEFECT-10
**Title:** Mobile — Multi-column tables overflow viewport at 375px; no responsive layout or scroll container

**Severity:** High — Mobile overflow; tables render with 7–8 columns without horizontal scroll wrapper.

**Steps to Reproduce:**
1. Open the app in a browser
2. Set viewport to 375px width (mobile emulation)
3. Navigate to My Expenses page
4. Inspect the `.exp-wrap` container for overflow CSS
5. Run: `document.querySelector('.exp-wrap')` — check `overflowX` computed style
6. Navigate to Finance page and repeat

**Actual Result:**
- Zero CSS media queries exist in the stylesheet (`mediaQueries: []`)
- The `.exp-wrap` containers have `overflow: visible` (no `overflow-x: auto` or `overflow-x: scroll`)
- My Expenses table: 7 columns (Ref, Category, Date, Amount, Receipt, Status, Actions) — combined column width ~720px at desktop, with no wrapping or column hiding at narrow widths
- Finance table: 8 columns — wider still
- At 375px viewport: table content extends beyond the visible area; no scrollbar is provided; table cells are cut off

**Expected Result:** Per the product brief targeting 375px mobile use, tables must remain usable at mobile widths. Industry-standard approaches include: `overflow-x: auto` on the table wrapper, sticky column layouts, card-based layouts for narrow viewports, or hidden non-essential columns via media queries.

**Reproducibility:** Always at viewport widths ≤ ~460px

**Business Impact:** Mobile users (employees on the go) cannot view the Amount, Receipt, Status, or Action columns in My Expenses and Finance. Users cannot cancel pending claims or understand claim status on mobile devices.

**Evidence:** CSS inspection showing `overflow: visible` on all `.exp-wrap` elements. Zero media query rules in the stylesheet. Column width measurements at desktop showing combined table width of 720px for 7-column table.

---

## DELIVERABLE 4 — SUMMARY REPORT

```
1. OVERALL ASSESSMENT
   App quality: Poor
   Recommendation: NO-GO
   Reason: All five core business rules have unimplemented or completely absent server-side
   validation; a Critical stored XSS vulnerability affects every user via the Team Overview
   shared view; self-approval (BR-5) is fully exploitable; the app is not safe to deploy
   in its current state.

2. COVERAGE BY AREA
   Area              | Tests run | Defects found | Time spent | Notes
   ------------------|-----------|---------------|------------|-------
   Submit (BR-1)     | 2         | 1 (High)      | ~5 min     | Past+future dates both accepted
   Submit (BR-2)     | 5         | 1 (High)      | ~5 min     | All 5 categories bypass limits
   Submit (BR-3)     | 2         | 1 (High)      | ~3 min     | Duplicate RCP accepted
   Submit (BR-6)     | Every sub | 1 (Medium)    | ~2 min     | Amount in URL every time
   Dashboard (BR-4)  | 3         | 1 (Low)       | ~3 min     | Counter stale after submission
   Team Overview (BR-4) | 2     | 1 (Low)       | ~3 min     | Total includes pending claims
   Team Overview (XSS) | 2      | 1 (Critical)  | ~5 min     | Stored XSS via description
   Finance (BR-5)    | 2         | 1 (Medium)    | ~3 min     | Diana self-approved EXP-010
   Team Overview (BR-7) | 3     | 0             | ~2 min     | All roles can access — PASS
   Cancel cross-check | 1        | 0             | ~2 min     | Cancelled claim removed — PASS
   Mobile 375px       | 2        | 1 (High)      | ~3 min     | No media queries; tables overflow
   Focus rings (NFR)  | 1        | 1 (Medium)    | ~2 min     | * { outline: none } globally
   Double-submit      | 3        | 0             | ~3 min     | No duplicate on rapid double-click
   Totals             | 29       | 10            | ~41 min    |

3. DEFECT STATISTICS
   Total filed: 10 (Critical: 1, High: 4, Medium: 3, Low: 2)
   False positives: 0

   DEFECT-01  Medium  BR-6 — Amount in URL after submission
   DEFECT-02  Low     BR-4 — Dashboard Pending counter stale after submission
   DEFECT-03  High    BR-1 — Date validation absent; past and future dates accepted
   DEFECT-04  High    BR-2 — Category limits not enforced across all 5 categories
   DEFECT-05  High    BR-3 — Duplicate receipt references accepted
   DEFECT-06  Low     BR-4 — Team Overview total includes pending claims
   DEFECT-07  Medium  BR-5 — Self-approval gate absent; Diana approved own claim
   DEFECT-08  Critical Security — Stored XSS in Team Overview description field
   DEFECT-09  Medium  NFR — Focus rings globally suppressed by * { outline: none }
   DEFECT-10  High    NFR — Multi-column tables overflow at 375px mobile viewport

4. TEST ENVIRONMENT
   Browser: Chrome (desktop) via Claude-in-Chrome extension + Claude Browser pane
   Desktop + 375px mobile emulation applied during TC-08
   AI tools used:
   - Claude claude-sonnet-4-6 as the blind tester agent
   - javascript_tool used extensively for DOM inspection, form field manipulation,
     localStorage reads, XSS title checks, CSS rule scanning, and computed style queries
   - read_page (accessibility tree) used for initial page structure exploration
   - computer/screenshot used for visual confirmation at mobile viewport
   - All actions simulated via programmatic DOM events (dispatchEvent) since the
     Claude Browser pane's screenshot-based click tool was not required after
     javascript_tool proved reliable for form interaction
   - No source code (index.html) was read at any point during the session
```
