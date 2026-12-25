# Vinted UAB — bugcrowd/vinted-uab-mbb

Program URL: https://bugcrowd.com/engagements/vinted-uab-mbb  
Launched: 2026-08-11 (public)  
Competition: high (598+ researchers)  
P1 range: $3,800–$8,000

## In-scope hosts

| Host | Protection | Notes |
|------|------------|-------|
| www.vinted.com | Cloudflare | Main marketplace |
| www.vintedgo.com / sandbox.vintedgo.com | Cloudflare | B2B platform |
| badger.it.vinted.com | Apache (no CF) | Custom Yopass fork for internal secret sharing |
| ems.it.vinted.com | Apache (no CF) | FortiClient EMS (endpoint security management) |
| aim-marketplace.vinted.com | GCP, no CF | Internal marketplace API (all endpoints require Vinted JWT) |
| qnrs.vintedgo.com | - | Requires auth (redirects to /signin) |

## Research status

- badger.it.vinted.com: JS analyzed, CORS wildcard + PREFETCH_SECRET finding (CORS-001)
- ems.it.vinted.com: JS analyzed (4.2MB), product identified as FortiClient EMS 7.4.x (INFODIS-001)
- aim-marketplace.vinted.com: all /api/v1/ and /api/v2/ endpoints require JWT (401)
- www.vinted.com: blocked by Cloudflare without real browser session

## Accounts needed

- cici@bugcrowdninja.com + cici+1@bugcrowdninja.com on vinted.com and vintedgo.com
- These are blocked by Cloudflare without browser-based registration
