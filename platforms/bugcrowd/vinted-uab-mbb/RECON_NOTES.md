# Vinted UAB — Recon Notes

Updated: 2026-11-20

## CT-log discovered subdomains (*.it.vinted.com)

From `crt.sh/?q=%.it.vinted.com`:

| Host | Status | Notes |
|------|--------|-------|
| badger.it.vinted.com | IN SCOPE | Custom Yopass fork — analyzed |
| ems.it.vinted.com | IN SCOPE | FortiClient EMS — analyzed |
| 1pass-scim.it.vinted.com | SCOPE UNKNOWN | 1Password SCIM bridge. /ServiceProviderConfig returns unauthenticated SCIM config. OAuth bearer token required for all other ops. Behind Cloudflare. **Do not test until scope verified in Bugcrowd UI.** |
| fintools.it.vinted.com | SCOPE UNKNOWN | Timeout — not publicly reachable |
| hackathon.it.vinted.com | SCOPE UNKNOWN | Cloudflare + Lovable `not_published` — no content |
| oktapreview.it.vinted.com | SCOPE UNKNOWN | Timeout — not publicly reachable |
| schedule.it.vinted.com | SCOPE UNKNOWN | Timeout — not publicly reachable |

## 1pass-scim.it.vinted.com details

- Product: 1Password SCIM bridge (OAuth Bearer Token, SCIM 2.0 RFC 7644)
- Unauthenticated endpoint: `GET /ServiceProviderConfig` → valid SCIM config JSON
- Supports: filter (maxResults 50000), patch, OAuth bearer token auth
- API root redirects to `/app/` (web UI)
- **If in scope + bearer token obtained**: could list/create/delete 1Password users (critical identity risk)
- Bear token would need to come from: config file exposure, SSRF to internal metadata, or other auth bypass

## EMS version determination

The JS bundle template `Version 7.4.0 Build X` likely reflects the actual build.
To confirm exact version, check via:
- Authenticated API: `GET /api/v1/admin/license` (requires login)
- Fortinet's FortiGate update checking if EMS is registered

## CORS-001 Yopass confirmation needed

To fully confirm CORS-001:
1. Create a test secret at badger.it.vinted.com (requires GPG/openpgp)
2. Record the UUID
3. Fetch the UUID from a different origin
4. Verify the secret is consumed (second fetch returns 404)

Requires: `gpg` or `python3 -c "import pgpy"` (neither available on this machine)
Alternative: Use Chrome browser extension to run cross-origin fetch test
