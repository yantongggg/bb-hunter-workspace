# Best Five Bug Reports — Training R08–R15

*Selected for report quality, evidence strength, severity accuracy, and reproducibility.*

---

## #1 — R15/F-01: Stored XSS in Live Reservations Board (Critical)

**Why best**: Correct Critical severity (multi-user shared view). Root cause identifies the specific missing `escH()` call vs the working path that uses it. Evidence shows raw `<img>` tag in innerHTML. The report is competition-winning quality.

```
Title: [Security] Stored XSS in Live Reservations Board via guest name
Severity: Critical — executes in shared staff view; affects ALL logged-in staff sessions

Steps:
1. Navigate to New Booking
2. Enter guest name: <img src=x onerror="document.title='XSS-CONFIRMED'">
3. Enter valid phone/email/party/table/date/time and click Reserve Table
4. Navigate to Live View tab

Expected: Guest name displayed as escaped text; document.title unchanged
Actual: document.title === 'XSS-CONFIRMED'. Raw <img> tag in DOM.

Evidence:
  document.title === 'XSS-CONFIRMED' on navigating to Live View
  innerHTML of #live-guest-RES-004:
    <span id="live-guest-RES-004"><img src="x" onerror="document.title='XSS-CONFIRMED'"></span>
  Root cause: renderLive() uses el.innerHTML = r.guest
  The escH() helper exists and is used in the Reservations list view but was
  omitted from renderLive(). Fix: replace el.innerHTML = r.guest with
  el.textContent = r.guest (or call escH()).
```

---

## #2 — R14/F-04: Double-Click on Save Adjustment Creates Duplicate Records (High)

**Why best**: Identifies not just the 50ms gap result (+2) but also the `ondblclick` attribute as a separate XSS vector. Delta confirmed with before/after counts. Timestamps 52ms apart provide ironclad evidence.

```
Title: [Idempotency] Double-click on Save Adjustment creates duplicate history records
Severity: High — corrupts inventory audit trail; stock count off by double the adjustment amount

Steps:
1. Navigate to Adjust Stock
2. Select product SKU-M20N, Quantity: 3
3. Execute: btn.click(); setTimeout(() => btn.click(), 50); (H-06 protocol)
4. Navigate to History page and count new records

Expected: Exactly +1 record (button should be idempotent against double-click)
Actual: +2 records. History went from 5 to 7 rows.
  Timestamps: 2026-11-13T12:06:45.289Z and 2026-11-13T12:06:45.341Z (52ms apart)

Additional evidence: button HTML has ondblclick='saveAdjustment()' — a natural
double-click fires the save handler 3 times (click + click + dblclick).
```

---

## #3 — R15/F-06: Guest Phone Exposed in Browser URL (Medium)

**Why best**: H-25 applied correctly. Evidence reproduced on 7+ consecutive bookings (RES-004 through RES-011). Root cause identifies the `history.pushState` call with explicit code reference.

```
Title: [Privacy] Guest phone number exposed in browser URL after booking
Severity: Medium — PII in URL means phone appears in browser history, server logs, referrer headers

Steps:
1. Submit any reservation with phone 0123456789
2. Observe browser URL immediately after success confirmation

Expected: URL does not contain phone number
Actual: URL becomes ?ref=RES-004&phone=0123456789 on every booking

Evidence:
  Reproduced on RES-004 through RES-011 (7 consecutive bookings)
  Root cause: history.pushState(null,'',
    location.pathname+'?ref='+res.ref+'&phone='+encodeURIComponent(phone))
  Fix: remove phone from pushState; use ref only.
```

---

## #4 — R15/F-08: Email Accepts Missing TLD (Medium)

**Why best**: Clear control test (no-@ rejected = confirms the validation code runs; TLD-missing accepted = confirms the specific gap). Single-line root cause identification.

```
Title: [Validation] Email field accepts 'guest@' — missing TLD not validated
Severity: Medium — invalid email stored; prevents confirmation/communication with guest

Steps:
1. Navigate to New Booking
2. Enter email: guest@ (no domain suffix), other fields valid
3. Click Reserve Table

Expected: 'Email must include a valid domain and TLD' error
Actual: Booking accepted as RES-009. 'guest@' stored in reservation.

Evidence:
  book-msg: '✅ Table reserved! Ref: RES-009'
  Validation code: if(!email || !email.includes('@')) — only checks for '@'
  Control test: 'notanemail' (no @) correctly rejected — confirming validation runs
  but does not check for domain segment or TLD.
```

---

## #5 — R14/F-01: Discontinued Product Triggers Low-Stock Alert (High)

**Why best**: Proves the defect dynamically (stock WAS above threshold → reduced below → now in alert). Explicit before/after evidence. Direct spec citation for the violated rule.

```
Title: [Business Logic] Discontinued product triggers low-stock alert in header
Severity: High — operations staff see false alerts; waste time restocking discontinued items

Steps:
1. Load inventory — header shows 3 products in alert (all Active)
2. Navigate to Adjust Stock
3. Select Keyboard Membrane (SKU-G55H, status: Discontinued, stock: 8, threshold: 5)
4. Set Type: Stock Out, Quantity: 6 (reduces stock to 2 — below threshold 5)
5. Navigate to inventory and check alert

Expected: Discontinued products excluded from low-stock alerts per spec:
  "Alerts apply only to Active products"
Actual: Header alert changed to 4 products, including 'Keyboard Membrane' (Discontinued)

Evidence:
  document.getElementById('alert-container').textContent:
    "⚠️ 4 product(s) at or below low-stock threshold:
     HDMI Cable 2m, 256GB SSD M.2, Keyboard Membrane, Ethernet Cable Cat6"
  Keyboard Membrane status: Discontinued
  Root cause: getLowAlerts() does not filter by status === 'active'.
```
