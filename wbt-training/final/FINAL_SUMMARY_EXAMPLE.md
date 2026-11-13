# Test Summary Example — Judge-Quality Stakeholder Report

---

## Test Summary Report — ShopNow E-Commerce Platform

**Product**: ShopNow v2.3
**Test Session**: Malaysia Testing Cup 2026 Simulation
**Test Period**: 2026-11-14 10:00–13:00 MYT (3 hours)
**Tester**: Team D3stiny (Yan Tong Chye + Rui Yi Hong)
**Environment**: Chrome 130, macOS 15.1, 1280×800 desktop; Chrome 375px mobile emulation

---

## 1. Coverage

| Area | Status | Notes |
|------|--------|-------|
| Product catalogue (browse, search, filter) | Fully tested | 2 defects |
| Shopping cart (add, update qty, remove) | Fully tested | 3 defects |
| Discount / coupon system | Fully tested | 2 defects |
| Checkout flow (3 steps: contact, shipping, payment) | Fully tested | 4 defects |
| Order management (create, view) | Tested | 1 defect |
| Mobile responsive (375px) | Tested (Chrome DevTools emulation) | 1 defect |
| Keyboard accessibility | Spot-checked (5 form fields) | 1 defect |
| Performance | Not tested (no server available) | — |
| Safari / Firefox | Out of scope (single-browser session) | — |

---

## 2. Results Summary

| Severity | Count | Titles |
|----------|-------|--------|
| Critical | 0 | — |
| High | 4 | Coupon stacking, Out-of-stock cart, Duplicate order, Mobile checkout blocked |
| Medium | 7 | Email validation, Qty boundary, Stale cart total, Variant price, Rounding, Shipping hidden, Coupon label |
| Low | 0 | — |
| **Total filed** | **11** | |

**Top 3 defects by business impact:**
1. **Duplicate order on double-click** (High) — users charged twice; direct financial harm; no user-side workaround
2. **Out-of-stock item can be added to cart** (High) — order fulfilment failures, customer disappointment, refund cost
3. **Coupon stacking** (High) — unauthorized revenue loss; exploitable by any user; campaign cost multiplied

---

## 3. Key Risks to Release

1. **Payment duplicate (double-click + Back+resubmit)**: Two separate mechanisms can charge a customer twice. Combined risk is P0. No server-side idempotency guard.

2. **Inventory boundary not enforced**: Adding out-of-stock variants to cart leads to orders that cannot be fulfilled. No stock check on form submission. Customer experience and operational cost impact.

3. **Mobile checkout failure**: The checkout form is inaccessible at 375px. The Place Order button requires horizontal scroll. This blocks a significant proportion of mobile users from completing purchase.

---

## 4. Recommendation

**✅ CONDITIONAL-GO for desktop users**

The core purchase flow works correctly on desktop Chrome. Eleven defects were found, all reproducible, none blocking desktop workflow.

Recommended conditions before broad release:
- Fix payment duplicate (double-click debounce) — P0
- Fix out-of-stock cart enforcement — P0
- Fix mobile checkout layout — P1

**❌ NO-GO for mobile users until checkout layout is fixed.**

Confidence: Moderate
Limiting factor: Safari, Firefox, real screen reader, and performance not tested. Server-side behavior (actual payment processing, database integrity) not in scope.

---

## 5. What Was Not Tested

- **Safari / Firefox**: No cross-browser testing performed; layout and JS behavior may differ
- **Performance / load testing**: No server infrastructure available; page load times and concurrent user handling untested
- **Real payment processing**: Test environment only; actual charge deduplication at payment provider level not verified
- **Internationalization**: Only English locale tested; MM/DD vs DD/MM date format not tested
- **Screen reader with assistive technology**: DOM inspection only; real NVDA/VoiceOver behavior not confirmed
