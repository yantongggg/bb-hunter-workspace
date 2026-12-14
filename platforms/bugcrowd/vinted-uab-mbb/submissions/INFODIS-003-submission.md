# INFODIS-003 — Bugcrowd Submission Draft

**Program:** Vinted UAB (vinted-uab-mbb)  
**Target:** 1pass-scim.it.vinted.com  
**Type:** Security Misconfiguration — Third-Party Software Exposure  
**Severity:** P3 (Medium)  
**Status:** CONFIRMED — Ready to submit  
**Prepared:** 2026-11-20

---

## Title

1Password SCIM bridge admin panel (1pass-scim.it.vinted.com) exposed to public internet — employee password manager management accessible without network controls

---

## Target

**Asset:** 1pass-scim.it.vinted.com  
**Type:** Web Application (admin panel)  
**Program tier:** Secondary (`*.it.vinted.com`)

---

## Summary

Vinted's 1Password SCIM bridge admin interface at `1pass-scim.it.vinted.com` is accessible from the public internet without requiring VPN or any network-level controls.

The 1Password SCIM bridge is a critical internal service that manages:
- User provisioning and deprovisioning for Vinted's 1Password Business account
- Group membership management (which employees have access to which shared vaults)
- Automated onboarding/offboarding tied to Vinted's identity provider

The admin web interface at `https://1pass-scim.it.vinted.com/app/login` requires only a Bearer token to gain full control over Vinted's 1Password user and group management.

**Confirmed accessible unauthenticated:**
- Admin login page: `https://1pass-scim.it.vinted.com/app/login` (200 OK)
- SCIM discovery endpoints (`/ServiceProviderConfig`, `/Schemas`, `/ResourceTypes`) — these are unauthenticated by SCIM spec design (RFC 7643), but confirm the service is live and internet-accessible
- `/ping` → "pong" (200 OK)

**Properly authenticated (requires Bearer token):**
- `GET /Users` → 401
- `GET /Groups` → 401
- `GET /health` → 401

---

## Steps to Reproduce

**No account or credentials required.**

```bash
# Confirm admin panel is accessible from public internet
curl -sI https://1pass-scim.it.vinted.com/app/login
# Returns: HTTP 200, Title: "1Password SCIM bridge"

# Confirm SCIM service is live and responding
curl -s https://1pass-scim.it.vinted.com/ServiceProviderConfig
# Returns: {"schemas":["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
#           "authenticationSchemes":[{"type":"oauthbearertoken",...}],...}

# Confirm /Users requires auth (not unauthenticated)
curl -s https://1pass-scim.it.vinted.com/Users
# Returns: HTTP 401, {"detail":"401 (Unauthorized)","schemas":["urn:ietf:params:scim:api:messages:2.0:Error"]}
```

Navigate to `https://1pass-scim.it.vinted.com/app/login` in any browser — the 1Password SCIM bridge admin interface loads immediately from any internet location.

---

## Impact

**Scope of a compromised Bearer token:**

A SCIM bearer token for a 1Password Business account grants the holder full control over:
- **User enumeration**: List all Vinted employees with their names, emails, and group memberships
- **Account deactivation**: Deactivate any employee's 1Password account, removing their access to all shared vaults (passwords, tokens, SSH keys, certificates)
- **Privilege escalation**: Add an attacker-controlled account to 1Password admin or sensitive groups
- **Rogue account creation**: Provision a new 1Password user silently via `POST /Users`

**Token exposure vectors:**

Bearer tokens for SCIM bridges are typically generated once and used in CI/CD pipelines, identity provider automation, or infrastructure-as-code. They can be leaked via: GitHub/GitLab secrets, CI/CD logs, monitoring configuration, Slack/chat tools, or infrastructure repositories.

**Internet-accessible amplifier:**

Without network-level controls (VPN requirement, IP allowlist), an attacker who obtains the token can use it from anywhere — a compromised corporate device is not required. The token's blast radius is global.

---

## Suggested Remediation

1. **Restrict `1pass-scim.it.vinted.com` to Vinted's corporate IP ranges** via Cloudflare Access, an IP allowlist, or a VPN gateway — the same approach recommended for `ems.it.vinted.com`
2. **Rotate the SCIM bearer token** as a precautionary measure if internet exposure was unintentional
3. **Monitor SCIM API usage** (`/health`, `/Users`, `/Groups`) for access from unauthorized IP ranges

---

## Notes

- **Discovery method**: CT log query for `*.it.vinted.com` revealed this host alongside `ems.it.vinted.com` (INFODIS-001)
- **Target tier**: Secondary (`*.it.vinted.com` wildcard)
- **Relationship to INFODIS-001**: Both `ems.it.vinted.com` and `1pass-scim.it.vinted.com` are IT infrastructure admin panels under `*.it.vinted.com` without network-level access controls. They may have been deployed without the same security review as primary targets.

---

*Report prepared 2026-11-20 by researcher using Bugcrowd account cici@bugcrowdninja.com*
