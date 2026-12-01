# INFODIS-002 — Bugcrowd Submission Draft

**Program:** Vinted UAB (vinted-uab-mbb)  
**Target:** ems.it.vinted.com  
**Type:** Information Disclosure  
**Severity:** P3 (Medium)  
**Status:** CONFIRMED — Ready to submit  
**Prepared:** 2026-11-20

---

## Title

FortiClient EMS (ems.it.vinted.com): 3 unauthenticated API endpoints expose authentication mechanism and internal permission model of corporate security system

---

## Target

**Asset:** ems.it.vinted.com  
**Type:** Web Application / API  
**Program tier:** Secondary

---

## Summary

Three REST API endpoints on Vinted's FortiClient Endpoint Management Server (EMS) at `ems.it.vinted.com` respond HTTP 200 to unauthenticated GET requests, leaking information that is specifically sensitive because this is a **corporate security management system**:

1. **`GET /api/v1/system/capabilities/auth`** → `{"ldap":false,"saml":false,"radius":true}` — Discloses the exact authentication mechanism. An attacker now knows only RADIUS accounts can authenticate, narrowing any credential-based attack to a specific account type. This is auth mechanism disclosure on a security-critical system.

2. **`GET /api/v1/init_consts`** → Leaks the complete internal permission model (SUPER, MANAGE_INVITATIONS, ENDPOINT_COMMANDS, ASSIGN_POLICIES, etc.), system architecture flags (HA_ENABLED, CLOUD, SITES_ENABLED), service health status (DAS, FCM_NOTIFY, REDIS_NOTIFICATION), last-updated timestamp (`2026-11-19T13:25:42 UTC`), and VDOM configuration. This gives an attacker a full blueprint of the security system's internals before they attempt any login.

3. **`GET /api/v1/settings/login_banner/get`** → Returns login banner configuration (HTTP 200, confirms endpoint exposure pattern).

FortiClient EMS manages device compliance, certificates, VPN configuration, and security agent deployment for all Vinted employees. Configuration data for a security system of this nature — especially auth mechanism disclosure — represents a P3 information security risk, not merely a benign config leak.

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

**Why P3 (not P4):** This is not a generic config page — it is a **corporate security management system**. Auth mechanism disclosure and internal permission model exposure on this type of target carries a materially different risk than the same disclosure on a consumer-facing app.

1. **Authentication mechanism disclosure (auth mechanism exposure):** The `radius: true` response precisely reveals the authentication type. An attacker targeting EMS now knows to focus exclusively on RADIUS accounts and can discard LDAP/SAML attack vectors. This is exactly the information an attacker needs to plan credential-based attacks against a system that controls all Vinted employee endpoints.

2. **Full permission model blueprint:** The `init_consts` response lists every internal permission name (SUPER, MANAGE_INVITATIONS, ENDPOINT_COMMANDS, ASSIGN_POLICIES, etc.) and system flags. Combined with the last-updated timestamp (`2026-11-19T13:25:42 UTC`), an attacker can determine when the system was last reconfigured and reason about its maintenance state.

3. **CVE chaining context:** FortiClient EMS 7.4.x has critical unauthenticated CVEs (CVE-2026-21643: SQLi; CVE-2026-35616: auth bypass). The unauthenticated data from these endpoints directly aids an attacker preparing exploitation: knowing the auth type, permission model, and system architecture before attempting a CVE exploit increases the probability of success.

4. **Scope of compromise:** A successfully compromised EMS would allow reading/modifying security policies for all Vinted employee devices, disabling endpoint security controls, and exfiltrating device inventory. This is high-impact for a corporate security tool.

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
