# CoinDesk Data — official Bugcrowd brief snapshot

Read from the signed-in [official engagement](https://bugcrowd.com/engagements/CCData-mbb-og) on 2026-12-01. Ongoing bounty since 2025-05-13; brief last updated 2025-06-13.

## In-scope table

- `http://data-api.coindesk.com/` (target link resolves to `data-api.coindesk.com`; official documentation specifies HTTPS base URL). This workspace enables only `https://data-api.coindesk.com`.
- `https://tools-api.cryptocompare.com/` is also listed and was explicitly added in the 2025-06-13 announcement. It is **not enabled locally** because the out-of-scope prose says APIs outside `https://data-api.coindesk.com/` are excluded. Resolve this discrepancy before testing that host.

The brief says testing is authorized only on listed in-scope targets, with all unlisted subdomains excluded. `developers.coindesk.com`, documentation, `www.coindesk.com`, `uat.coindesk.com`, `data.coindesk.com`, and events sites are out of scope for active testing. Public documentation may be read passively.

Use a real `@bugcrowdninja.com` researcher email to register at CryptoCompare and create an API key. Most functionality needs a key. Do not store credentials or keys in Git. Focus areas: unauthorized admin/back-end access, vertical privilege escalation, user data access, and the APIs themselves. DoS, spam, and disruptive testing are excluded. Rewards: P1 $3,500–7,500; P2 $1,500–3,500; P3 $500–1,500; P4 $250–500.

## Competition indicators

The brief showed 5 rewarded vulnerabilities and 81 joined researchers. On the Data API host, known-issues panel showed 2 unique server misconfigurations and 1 unique IDOR (2 reports); authentication/session showed 0 unique and 1 total. The Tools API showed 4 known issues in the table; details not inspected. These counts can change and do not prove novelty of any candidate.

## Interpretation

The official table and 2025 announcement are more specific than the contradictory general exclusion, but first-phase testing stays on exact `data-api.coindesk.com`. No permission is inferred for `cryptocompare.com` account pages beyond ordinary account setup described by the brief.
