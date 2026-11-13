# Four-Slide Summary Example — ShopNow

This example is intentionally short. It is designed for a human judge or product
stakeholder to understand the release decision in under two minutes.

---

## Slide 1 — Overall App Feedback

**Assessment**: Poor
**Recommendation**: **CONDITIONAL-GO for desktop; NO-GO for mobile**

The desktop purchase path works, but duplicate order creation, inventory
enforcement, and mobile checkout create material financial and conversion risk.

**Top release risks**

1. Duplicate order on double-click — customers may be charged twice.
2. Out-of-stock products can be ordered — fulfilment and refund risk.
3. Checkout overflows at 375px — narrow-screen users may not complete payment.

**Confidence**: Moderate. Chrome desktop and mobile emulation were covered;
other browsers, real payment processing, and load behavior were not.

---

## Slide 2 — Feature Coverage and Effort

| Feature area | Tests executed | Defects | Minutes | Residual risk |
|---|---:|---:|---:|---|
| Catalogue / search | 8 | 1 | 12 | Low |
| Cart / quantity / stock | 14 | 3 | 24 | Medium |
| Coupons / totals | 12 | 2 | 22 | Medium |
| Checkout / payment | 18 | 4 | 38 | High |
| Orders / history | 7 | 1 | 13 | Medium |
| Mobile / keyboard | 9 | 2 | 21 | High on mobile |
| Reproduction / reporting | — | — | 40 | All filed defects reproduced |

**Not covered**: Safari, Firefox, screen-reader operation, real payment gateway,
and concurrent load.

---

## Slide 3 — Defect Statistics

**Total filed: 13**

| Severity | Count | Visual |
|---|---:|---|
| Critical | 0 | |
| High | 5 | █████ |
| Medium | 8 | ████████ |
| Low | 0 | |

| Type | Count |
|---|---:|
| Functional / business logic | 5 |
| Data integrity / calculation | 3 |
| Security / privacy | 1 |
| Usability / accessibility | 2 |
| Responsive / performance | 2 |

**Highest-impact defect**: Duplicate order creation — one user action creates
two persistent orders with the same cart and amount.

---

## Slide 4 — Test Environment and Limitations

- **Session**: 14 Nov 2026, 10:00–13:00 MYT
- **Team**: D3stiny
- **Browser / OS**: Chrome 130, macOS 15.1
- **Viewports**: 1280×800 desktop; 375×812 mobile emulation
- **Approach**: Risk-based exploratory testing with boundary-value analysis,
  state-transition testing, error guessing, and targeted NFR checks
- **Evidence**: Screenshots and exact observed values retained for every filed
  defect
- **AI use**: AI helped risk-rank areas, suggest controls, and edit report
  structure. Human testers executed every test and verified every observation.
- **Limitations**: No Safari/Firefox, real assistive technology, production
  payment processing, or representative load test
