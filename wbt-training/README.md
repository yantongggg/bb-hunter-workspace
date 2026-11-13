# WBT Autonomous Training Lab

World's Best Tester 2026 — Malaysia Testing Cup preparation.
Six autonomous simulation rounds: APP BUILDER → TESTER → JUDGE → COACH.

## Roles
- **APP BUILDER**: creates disposable app + sealed defect manifest
- **TESTER**: systematic exploratory testing without seeing manifest
- **JUDGE**: compares findings to manifest, scores reports
- **COACH**: extracts lessons, updates playbook

## Evidence status and reuse

- R01–R06 are contaminated historical exercises and are excluded from blind
  performance claims.
- R07–R15 are completed archives. Because their apps, findings, and manifests
  now coexist in this repository, they must not be reused as blind exams.
- New blind rounds must follow
  [playbook/BLIND_TRAINING_PROTOCOL.md](playbook/BLIND_TRAINING_PROTOCOL.md):
  physically separate tester and sealed-answer packages, freeze findings before
  judging, and keep benchmark-only rules out of the event-day playbook.

## Rounds
| # | Domain | Focus |
|---|--------|-------|
| 1 | E-commerce | cart, discounts, inventory, checkout, payments, permissions, mobile |
| 2 | Booking | dates/TZ, capacity, cancellation, duplicate booking, concurrency |
| 3 | Project management | roles, workflow transitions, time entries, archived records |
| 4 | Healthcare portal | privacy, record ownership, validation, accessibility, audit |
| 5 | Banking/wallet | balances, rounding, idempotency, transfer state, limits |
| 6 | Full final | unfamiliar app, mixed defects, misleading observations, time pressure |

## Competition facts
- **Malaysia Testing Cup 2026** — Sat 14 Nov 2026, 10:00–13:00 MYT
- 3-hour surprise browser app; human judges; quality over quantity
- Official scoring: Test Plan 20 + Analysis & Design 20 + Implementation 20 +
  Execution & Bug Reporting 20 + Summary Test Report 20 + Non-Functional
  Testing 20 + AI use 5 + Exceptional Performance 5 = 130.
- Human judges reward the complete testing story, not raw defect count. Reserve
  time for a concise stakeholder report.

Official references:

- Malaysia Testing Cup format and 130-point rubric:
  https://mstb.org/testing-cup/
- World’s Best Tester judging guidance (“quality beats quantity” and a
  stakeholder-readable summary):
  https://www.worldbesttester.com/info
- Software Testing World Cup winners on their four-slide report and maintaining
  structure under pressure:
  https://www.todaysoftmag.com/article/1122/software-testing-world-cup
