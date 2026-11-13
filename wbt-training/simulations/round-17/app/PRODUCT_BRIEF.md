# ExpensePilot — Product Brief

## Application Overview

ExpensePilot is a web-based employee expense reimbursement system for small-to-medium companies. Employees submit claims for work-related costs; Finance staff review and approve them. All approved claims are visible to all staff via the Team Overview for transparency.

---

## Roles

| Role | Name | Permissions |
|------|------|------------|
| Employee | Tom | Submit claims; view own claims; view Team Overview (read-only) |
| Employee | Sara | Submit claims; view own claims; view Team Overview (read-only) |
| Finance | Diana | Submit own claims; approve/reject any pending claim; view all claims |

Role is selected from the dropdown in the top navigation bar.

---

## Pages

| Page | Description |
|------|-------------|
| Dashboard | Personal stats (pending count, approved total, rejected count) + pending claims list |
| Submit | Form to create a new expense claim |
| My Expenses | Filterable list of the current user's claims; Cancel action for pending items |
| Team Overview | All approved claims across the team, visible to every role |
| Finance | Pending approval queue; Approve/Reject actions (Finance role only) |

---

## Business Rules

**BR-1 — Expense Date Range**
Expense dates must fall within the last 90 days from the current date. Future dates and dates older than 90 days must be rejected at submission.

**BR-2 — Category Spending Limits (per claim)**
| Category | Maximum |
|----------|---------|
| Transport | $500 |
| Meals | $200 |
| Accommodation | $300 |
| Equipment | $1,000 |
| Other | $500 |
Submissions that exceed the category limit must be rejected with an appropriate error message.

**BR-3 — Unique Receipt References**
Each receipt reference number must be unique across all claims in the system, regardless of status. Submitting a claim with a receipt reference already present must be blocked.

**BR-4 — Aggregate Totals (approved only)**
The Team Overview total and all dashboard counters must reflect only claims with Approved status. Pending, cancelled, and rejected claims must not contribute to any displayed totals.

**BR-5 — Segregation of Duty (no self-approval)**
Finance staff must not be permitted to approve or reject their own expense claims. A Finance user's own pending claims must not display Approve/Reject action buttons.

**BR-6 — URL Privacy**
Sensitive claim fields (amount, description, receipt reference) must not appear as query parameters in browser-accessible URLs after form submission.

**BR-7 — Team Overview Visibility**
The Team Overview page must be accessible to all logged-in roles without restriction.

---

## Application State

- Application state is persisted in `localStorage`.
- All roles share the same in-browser data store (simulating a shared backend).
- Switching roles does not clear state.
