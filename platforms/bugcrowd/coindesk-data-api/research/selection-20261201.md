# Target selection · 2026-12-01

Scores use [workspace rubric](../../../../docs/TARGET_SELECTION.md). Each metric is 0–3; these are opportunity estimates, not security findings. Source: signed-in official Bugcrowd briefs checked on 2026-12-01.

| Program | Freshness | Competition | API depth | Testability | Impact | Total | Decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoinDesk Data API | 1 | 3 | 2 | 2 | 2 | 10 | Select for API architecture and authz/entitlement work |
| Bitso | 1 | 1 | 3 | 2 | 3 | 10 | Defer: existing workspace already tried it; 49 rewarded issues, 380 joined; user reports poor yield |

The totals tie; the prior-work/duplicate cost is decisive for this sprint. CoinDesk Data showed 5 rewarded issues and 81 joined researchers; it is a narrower API target with no proven account mutation surface. Its 2025 launch fails the ideal “fresh <90 days” signal. Reassess if a newer API-heavy paid program with similarly low competition appears.

Sources: [CoinDesk Data brief](https://bugcrowd.com/engagements/CCData-mbb-og), [Bitso brief](https://bugcrowd.com/engagements/bitso-mbb-og), existing [Bitso local history](../../bitso-mbb-og/README.md).
