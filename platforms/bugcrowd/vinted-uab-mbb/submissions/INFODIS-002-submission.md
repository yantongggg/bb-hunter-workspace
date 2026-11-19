# INFODIS-002 — Bugcrowd Submission Draft

**Program:** Vinted UAB (vinted-uab-mbb)  
**Target:** ems.it.vinted.com  
**Type:** Information Disclosure  
**Severity:** P4 (Low)  
**Status:** CONFIRMED — Ready to submit  
**Prepared:** 2026-11-20

---

## Title

FortiClient EMS admin API (ems.it.vinted.com) exposes 3 unauthenticated endpoints leaking system configuration

---

## Target

**Asset:** ems.it.vinted.com  
**Type:** Web Application / API  
**Program tier:** Secondary

---

## Summary

The FortiClient Endpoint Management Server (EMS) admin panel at `ems.it.vinted.com` is accessible from the public internet without VPN. Three of its REST API endpoints return HTTP 200 responses to unauthenticated GET requests, leaking:

1. `/api/v1/init_consts` — Full internal permission model, system configuration flags, service health status, endpoint state enums, and a last-modified timestamp
2. `/api/v1/system/capabilities/auth` — Confirms RADIUS is the only enabled authentication method (LDAP and SAML are disabled)
3. `/api/v1/settings/login_banner/get` — Returns login banner configuration

Combined, these endpoints reveal the internal architecture of Vinted's endpoint management infrastructure to any unauthenticated observer on the internet.

---

## Steps to Reproduce

**No account or credentials required.**

### Endpoint 1 — Auth capability disclosure

```
GET /api/v1/system/capabilities/auth HTTP/1.1
Host: ems.it.vinted.com
```

**Response (HTTP 200):**
```json
{
  "result": {"retval": 1, "message": null},
  "data": {"ldap": false, "saml": false, "radius": true}
}
```

**curl command:**
```bash
curl -s https://ems.it.vinted.com/api/v1/system/capabilities/auth
```

### Endpoint 2 — System constants and permission model

```
GET /api/v1/init_consts HTTP/1.1
Host: ems.it.vinted.com
```

**Response (HTTP 200)** includes:
- Full internal permission enum (SUPER, MANAGE_INVITATIONS, ENDPOINT_COMMANDS, ASSIGN_POLICIES, MANAGE_USERS, VIEW_ENDPOINTS, etc.)
- System config flags: `HA_ENABLED: false`, `CLOUD: false`, `SITES_ENABLED: false`
- Service health indicators: `DAS: false`, `FCM_NOTIFY: false`, `REDIS_NOTIFICATION: false`
- Last update timestamp: `2026-11-19T13:25:42.900450 UTC`
- Endpoint status code enum (Installed, Managed, Offline, etc.)
- VDOM configuration: `active_vdom: "Default"`

**curl command:**
```bash
curl -s https://ems.it.vinted.com/api/v1/init_consts
```

### Endpoint 3 — Login banner

```
GET /api/v1/settings/login_banner/get HTTP/1.1
Host: ems.it.vinted.com
```

**Response:** HTTP 200

**curl command:**
```bash
curl -s https://ems.it.vinted.com/api/v1/settings/login_banner/get
```

---

## Proof of Concept

Verified on 2026-11-20 via curl and browser fetch() from a third-party origin:

```
$ curl -s https://ems.it.vinted.com/api/v1/system/capabilities/auth
{"result":{"retval":1,"message":null},"data":{"ldap":false,"saml":false,"radius":true}}
```

All three endpoints return HTTP 200 without any `Cookie`, `Authorization`, or session header.

---

## Impact

1. **Authentication mechanism disclosure**: The confirmed `radius: true` response tells an attacker that only RADIUS accounts can authenticate. LDAP and SAML are disabled, so the entire user set is scoped to RADIUS accounts — narrowing any credential attack surface.

2. **System fingerprinting**: The `init_consts` response reveals the internal permission model of the EMS, service health topology (which services are disabled/enabled), and high-availability configuration. This information is typically available only after authentication.

3. **Admin panel publicly accessible**: The EMS login interface at `ems.it.vinted.com` is reachable from the public internet without VPN, exposing a corporate endpoint management system that controls device compliance, certificates, and VPN configuration for Vinted employees.

4. **Chaining risk**: Combined with the fact that this is a FortiClient EMS version 7.4.x (confirmed from JS bundle) and that critical unauthenticated CVEs exist for this product family (CVE-2026-21643: SQLi; CVE-2026-35616: auth bypass), the information disclosed here helps an attacker prepare targeted exploitation.

---

## Suggested Remediation

1. Require authentication before responding to any `/api/v1/` endpoint, including `init_consts`, `system/capabilities/auth`, and `settings/login_banner/get`
2. If public internet access to the EMS login page is required, implement network-level controls (IP allowlist, VPN gateway, or Zero Trust proxy) to restrict access to Vinted's corporate network
3. Review all `/api/v1/` endpoints for authentication bypass patterns

---

## Notes

- **EMS version**: 7.4.x confirmed from JS bundle (exact sub-version unknown without authenticated access to `/api/v1/admin/license`)
- **Product confirmed**: FortiClient Endpoint Management Server by Fortinet
- **Target added "New" to Vinted's program**: Low risk of duplicate

---

*Report prepared 2026-11-20 by researcher using Bugcrowd account cici@bugcrowdninja.com*
