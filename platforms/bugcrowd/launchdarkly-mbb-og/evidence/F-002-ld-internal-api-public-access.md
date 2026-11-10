# F-002 — LaunchDarkly Internal API Root Accessible Without Authentication

**Status:** LEAD  
**Confirmed:** 2026-11-11  
**Platform:** Bugcrowd — launchdarkly-mbb-og  
**Target:** app.launchdarkly.com  
**Category:** Sensitive Data Exposure / Information Disclosure  
**Bugcrowd VRT:** Server Security Misconfiguration > Sensitive Data Exposure > Internal Path/Directory Disclosure  
**Severity estimate:** P4 ($0–informational on most programs; potential P3 if infrastructure flags actionable)

---

## Finding A — Unauthenticated Internal API Root

**Route:** `GET https://app.launchdarkly.com/internal/`  
**Auth required:** None

**Response (HTTP 200):**
```json
{
  "_links": {
    "account": {"href": "/internal/account", "type": "application/json"},
    "actions": {"href": "/internal/actions", "type": "application/json"},
    "self": {"href": "/internal/", "type": "application/json"}
  }
}
```

The unauthenticated GET returns an HAL-style resource root disclosing:
- Internal API namespace and structure
- Two live sub-endpoints: `/internal/account` (account management) and `/internal/actions` (enumeration of all account actions)

When probed without auth, sub-endpoints return `{"code":"unauthorized","message":"Invalid account ID header"}` — a confusing error message suggesting an alternative auth mechanism that may invite brute-force or header manipulation attempts.

---

## Finding B — Anonymous Config Endpoint Exposes 2,779 Internal Feature Flags

**Route:** `GET https://app.launchdarkly.com/internal/config/anonymous`  
**Auth required:** None  
**Response size:** 328 KB (HTTP 200)

Returns all client-side flags for anonymous sessions. Contains **95 infrastructure-revealing flags** including:

| Flag key | Value (observed 2026-11-11) |
|---|---|
| `fdcore.redis.replica-read-timeout` | `0s` |
| `fdcore.redis.update-replica-read-percent` | `0` |
| `read-global-models-from-crdb` | `true` (CockroachDB) |
| `live-events-clickhouse` | `true` |
| `ai-evaluator-enable-split-clickhouse-tables` | `false` |
| `use-clickhouse-for-application-version-adoption` | `true` |
| `fdcore.obj-cache.defeat-shortlist` | `true` |
| `mfa-enforcement` | `false` |

Also discloses:
- **Internal dogfood environment**: `app.ld.catamorphic.com`, `stream.ld.catamorphic.com`, `events.ld.catamorphic.com`
- **LaunchDarkly's own SDK client-side ID**: `5866f3891cd8810a42ce5281`
- **secureModeContextHash** for anonymous session

Technology stack inferred: Redis (replica reads), CockroachDB (`crdb`), ClickHouse (events/analytics), internal infra domain `catamorphic.com`.

---

## Reproduction

```bash
# Finding A: Internal API root (unauthenticated)
curl -s "https://app.launchdarkly.com/internal/"

# Finding B: Anonymous config with internal flags
curl -s "https://app.launchdarkly.com/internal/config/anonymous" | \
  python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d['allClientSideFlags']), 'flags exposed')"
```

---

## Impact

- Reveals internal technology stack and infrastructure configuration to any unauthenticated attacker
- Internal domain `catamorphic.com` exposed (could be targeted for phishing, certificate mis-issuance)
- Knowing `mfa-enforcement: false` helps attackers understand account takeover difficulty
- Flag values update in real-time as LaunchDarkly deploys changes — ongoing monitoring possible
- 95 infrastructure flags could inform targeted attack planning

---

## Notes

- Authenticated `/internal/account` and `/internal/actions` are properly scoped to session
- No BOLA demonstrated on member IDs (404 on adjacent IDs, proper account isolation)
- `isDomainMatchingEnabled: true` on test account; no cross-account member leakage observed
- Both findings are low-severity individually; combined they provide meaningful technology reconnaissance
