# Bug Report Examples — 5 Excellent + 3 Weak with Explanations

---

## EXCELLENT REPORTS

---

### REPORT 01 — High Quality

**Title**: [Cart] Two coupon codes apply simultaneously, causing unintended discount stacking

**Environment**
- Browser: Chrome 130.0.6723.91 (64-bit)
- OS: macOS 15.1
- Viewport: 1280×800
- Date: 2026-11-14 10:35 MYT

**Feature**: Cart — coupon/discount management

**Preconditions**
1. User is logged in (or guest checkout)
2. At least one item is in the cart

**Test Data**
- Product: Classic White T-Shirt (Small) — $19.99
- Coupon 1: `SAVE10` (10% discount = $2.00 off)
- Coupon 2: `FLAT5` ($5.00 flat discount)

**Steps to Reproduce**
1. Add "Classic White T-Shirt (Small)" to cart
2. Navigate to Cart
3. Enter coupon code `SAVE10` and click Apply
4. Observe: success message "SAVE10 applied"; discount shows -$2.00; total = $17.99
5. Enter coupon code `FLAT5` and click Apply
6. Observe: success message "FLAT5 applied"; discount shows -$7.00; total = $12.99

**Actual Result**: Both coupons are active simultaneously. The combined discount of $7.00 (10% + $5 flat) is applied. Total is $12.99 instead of the expected single-coupon total.

**Expected Result**: Applying a second coupon should either replace the first coupon, or display an error: "Only one coupon code may be applied per order." (Standard e-commerce behaviour; no specification exception found.)

**Reproducibility**: Always (reproduced 3/3 attempts)

**Business Impact**: Users can combine coupon codes to obtain unauthorized discounts. For a campaign with a 10% coupon and a $5 flat coupon, the combined discount exceeds either coupon's intended value. At scale this represents direct revenue loss.

**Affected Scope**: All cart checkout flows where more than one coupon code exists. Affects all user types.

**Severity**: High — no workaround prevents users from exploiting this; financial impact is direct and repeatable.

**Priority**: P0

**Evidence**: Screenshot: cart-coupon-stack-001.png (discount line = -$7.00, total = $12.99)

**Workaround**: None — user can always enter a second coupon after the first.

**Additional Notes**: The combination of a percentage coupon followed by a flat coupon is particularly exploitable; additional combinations should be verified.

---

### REPORT 02 — High Quality

**Title**: [Checkout] "Place Order" button double-click creates two identical orders (financial duplicate)

**Environment**
- Browser: Chrome 130
- OS: macOS 15.1
- Viewport: 1280×800

**Feature**: Checkout — order submission

**Preconditions**
1. Cart contains at least one item
2. All checkout fields (email, address, payment) are completed

**Test Data**
- Item: Cotton Socks 3-pack — $12.99
- Email: test@example.com
- Card: 4111 1111 1111 1111

**Steps to Reproduce**
1. Add item to cart and proceed to checkout
2. Complete contact and shipping details
3. On the Payment step, fill in card details
4. Double-click the "Place Order" button rapidly (< 500 ms between clicks)
5. Navigate to My Orders

**Actual Result**: Two orders appear in My Orders, both for the same item, same amount. The user would be charged twice.

**Expected Result**: The first click should disable the "Place Order" button to prevent re-submission. Only one order should be created per checkout session.

**Reproducibility**: Always (3/3 attempts) — timing-independent; any double-click triggers two submits.

**Business Impact**: Users are charged twice for one order. This creates financial harm, requires refund processing, and damages user trust. Payment processors may flag this as a duplicate charge.

**Affected Scope**: Any user who double-clicks (intentionally or accidentally) during checkout.

**Severity**: High — direct financial impact, no user-side workaround.

**Priority**: P0

**Evidence**: Screenshot: order-list-duplicate-001.png (two entries ORD-7F3A and ORD-2B9C, same item, same date/time)

**Workaround**: None. User must contact support for refund.

---

### REPORT 03 — High Quality

**Title**: [Mobile/Checkout] Checkout form overflows at 375px viewport — "Place Order" button unreachable without horizontal scroll

**Environment**
- Browser: Chrome 130 (DevTools device emulation: iPhone SE, 375×667)
- OS: macOS 15.1

**Feature**: Checkout — responsive layout

**Preconditions**
1. Browser viewport set to 375×667 (iPhone SE or any narrow mobile)
2. Cart contains at least one item

**Test Data**: Any product, any user data.

**Steps to Reproduce**
1. Set browser viewport to 375px width (Chrome DevTools → Toggle device toolbar)
2. Add any item to cart
3. Proceed to Checkout
4. Navigate to the Payment step (step 3)
5. Observe the "Place Order" button position

**Actual Result**: Page overflows horizontally (measured: `document.body.scrollWidth` = 466px > `window.innerWidth` = 375px). The "Place Order" button is rendered off-screen to the right. Users cannot complete a purchase without horizontal scrolling.

**Expected Result**: The checkout form must be fully usable at 375px viewport width. All interactive elements including the submit button must be visible and reachable without horizontal scrolling. (WCAG 2.1 SC 1.4.10 Reflow requires content to be presentable at 320px without horizontal scroll.)

**Reproducibility**: Always at ≤ 420px viewport width.

**Business Impact**: Mobile users (375px viewport is the standard for iPhone SE, the most common test width) cannot complete checkout. This represents a complete conversion failure on mobile.

**Affected Scope**: All users on narrow-viewport mobile devices (iPhone SE, older Androids).

**Severity**: High — complete checkout failure on mobile; no workaround except switching to desktop.

**Priority**: P1

**Evidence**: Screenshot: mobile-checkout-overflow-001.png | DevTools console: `scrollWidth=466, innerWidth=375`

**Workaround**: Switch to desktop browser or rotate to landscape.

---

### REPORT 04 — High Quality

**Title**: [Booking] Booking form accepts end time before start time, creating negative-duration reservations

**Environment**
- Browser: Chrome 130
- OS: macOS 15.1
- Viewport: 1280×800

**Feature**: Booking form — time validation

**Preconditions**
1. User is logged in
2. At least one room is available

**Test Data**
- Room: Conference Room A
- Meeting title: "Validation Test"
- Start time: 14:00
- End time: 09:00 (earlier than start)

**Steps to Reproduce**
1. Navigate to New Booking
2. Select Conference Room A
3. Enter meeting title "Validation Test"
4. Select a future date
5. Set Start Time to 14:00 and End Time to 09:00
6. Enter 5 attendees and organizer name
7. Click Confirm Booking

**Actual Result**: Booking is created with start=14:00 and end=09:00. No validation error is shown. The booking appears in My Bookings with an apparent negative duration of -5 hours.

**Expected Result**: The form should reject bookings where End Time ≤ Start Time with an error message such as "End time must be after start time."

**Reproducibility**: Always

**Business Impact**: Negative-duration bookings corrupt room scheduling data. Other users may be incorrectly blocked from or granted access to the room during the affected period. Meeting calendar invites sent with invalid times cause confusion.

**Affected Scope**: All users creating bookings; all rooms.

**Severity**: High — data integrity failure affecting scheduling logic.

**Priority**: P0

**Evidence**: Screenshot: booking-invalid-time-001.png (booking confirmed with end=09:00, start=14:00)

**Workaround**: None — the system accepts the booking without warning.

---

### REPORT 05 — High Quality

**Title**: [Accessibility] Coupon code input field has no accessible label — screen reader announces empty edit field

**Environment**
- Browser: Chrome 130 with NVDA 2024.4 (simulated via DOM inspection)
- OS: macOS 15.1

**Feature**: Cart — coupon code form field

**Preconditions**
1. Cart contains at least one item

**Test Data**: Any item in cart.

**Steps to Reproduce**
1. Add any item to cart
2. Navigate to Cart
3. Inspect the coupon code input field:
   - `document.querySelector('#coupon-input')` — no `<label for>` element associated
   - `getAttribute('aria-label')` → null
   - `getAttribute('aria-labelledby')` → null
   - `getAttribute('placeholder')` → "Enter coupon code"
4. Focus the coupon input field with a screen reader

**Actual Result**: The input field has no accessible name. A screen reader announces it as "edit, blank" or "text field" with no context. Users relying on assistive technology cannot identify the purpose of this field.

**Expected Result**: Every form control must have a programmatically determinable accessible name. This should be a `<label>` element: `<label for="coupon-input">Coupon code</label>`, or `aria-label="Coupon code"` on the input. (WCAG 2.1 SC 1.3.1 Info and Relationships; SC 2.4.6 Headings and Labels.)

**Reproducibility**: Always (structural issue, not intermittent)

**Business Impact**: Users who rely on screen readers (estimated 7% of web users use assistive technology) cannot determine the purpose of this field without trial and error. This is a legal accessibility compliance risk in markets with WCAG-based regulations.

**Affected Scope**: All screen reader users attempting to apply a coupon code.

**Severity**: Medium — workaround exists (sighted users can see placeholder), but impairs assistive-technology users.

**Priority**: P2

**Evidence**: DOM inspection screenshot: coupon-aria-001.png | `{label: false, ariaLabel: null, ariaLabelledBy: null}`

**Workaround**: Sighted users can see the placeholder text. Screen reader users cannot.

---

## WEAK REPORTS (with explanations)

---

### WEAK REPORT A — Vague title and missing oracle

**Title**: Something wrong with the total

**Steps**: Added item, changed qty, total seemed wrong.

**Actual**: Total was $19.99 when it should have been more.

**Severity**: Critical

---

**Why this is weak:**

1. **Title is vague**: "Something wrong with the total" tells a developer nothing. Where? Under what conditions? A good title is: "[Cart] Order total does not recalculate when item quantity is changed."

2. **Steps are not reproducible**: "changed qty" — from what to what? Starting state unclear. Another tester cannot follow these steps.

3. **No oracle**: "Should have been more" — by how much? Based on what calculation? The expected result needs a specific number and its source.

4. **Severity over-inflated**: This is a UI refresh issue where the total updates after page reload. It is Medium, not Critical — a workaround exists (refresh the page).

5. **No evidence**: No screenshot, no DOM values captured.

---

### WEAK REPORT B — Theoretical security claim without proof

**Title**: [Security] XSS vulnerability in product title field

**Steps**: Entered `<script>alert(1)</script>` in search field. Page did not show an alert box.

**Actual**: No visible XSS. However, the value is probably stored in the DOM and could be exploited.

**Severity**: Critical

---

**Why this is weak:**

1. **No confirmed impact**: The report says "did not show an alert box" — meaning the XSS was NOT confirmed. Filing a Critical finding that was not reproduced is a false positive.

2. **"Could be exploited" is a hypothesis**: Only file findings where the impact is directly observed. "Probably stored" and "could be exploited" are speculation.

3. **Severity is completely wrong**: An unconfirmed theoretical XSS is not Critical. If confirmed, XSS in a search field with no stored output might be Low-Medium.

4. **Should be labelled HYPOTHESIS** if filed at all, with note: "Could not confirm reflection. Requires further testing (check network response, check DOM storage)."

---

### WEAK REPORT C — Subjective complaint, not a defect

**Title**: [UI] The blue color of the header is ugly and hard to look at

**Steps**: Opened the application.

**Actual**: Header is a dark blue (#2b6cb0) that I find unappealing.

**Expected**: A nicer color.

**Severity**: High

---

**Why this is weak:**

1. **Not a defect**: Aesthetic preferences are not defects. A defect is a deviation from a specified requirement or accepted standard. Color preference is subjective.

2. **No oracle**: There is no specification that the color must change, no accessibility contrast failure (dark blue on white text is typically fine), and no user research cited.

3. **If there were a defect**: The only valid accessibility angle would be contrast ratio below WCAG AA standard (4.5:1). That would require measuring contrast, not expressing a preference.

4. **Severity meaningless**: "High" on a color preference has no business impact justification.

5. **Judges penalize this type of finding** as it wastes report slots and shows poor judgment.
