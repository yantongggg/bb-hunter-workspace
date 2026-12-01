# Target selection · 2026-12-01

Scores use [workspace rubric](../../../../docs/TARGET_SELECTION.md). Each metric is 0–3; these are opportunity estimates, not security findings. Source: signed-in official Bugcrowd briefs checked on 2026-12-01.

| Program | Freshness | Competition | API depth | Testability | Impact | Total | Decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CoinDesk Data API | 1 | 3 | 2 | 0 | 1 | 7 | Defer: official vendor announcement says free API access ended 2026-05-21 |
| Bitso | 1 | 1 | 3 | 2 | 3 | 10 | Defer: existing workspace already tried it; 49 rewarded issues, 380 joined; user reports poor yield |

The first pass favored CoinDesk Data for its 5 rewarded issues and 81 joined researchers, but a later [official vendor announcement](https://data.coindesk.com/blogs/changes-to-coindesk-data-indices-api-free-tier-access) established that accounts without a subscription stopped receiving data on 2026-05-21. Most documented routes serve public market data, so direct high-impact authorization chains are also less likely. This reverses the initial selection. No live target experiment was performed.

Nord Security is a newer paid bounty (2026-08-11; 8 rewarded issues), and its `api.nordlayer.com` has zero displayed known issues. Its official brief says full NordLayer functionality requires buying a plan and requesting a refund within 14 days; it also has a broad exclusion for NordLayer services/infrastructure. It is therefore **not selected** for a no-spend API sprint. Source: [Nord Security brief](https://bugcrowd.com/engagements/nord-security-mbb).

Sources: [CoinDesk Data brief](https://bugcrowd.com/engagements/CCData-mbb-og), [Bitso brief](https://bugcrowd.com/engagements/bitso-mbb-og), existing [Bitso local history](../../bitso-mbb-og/README.md).
