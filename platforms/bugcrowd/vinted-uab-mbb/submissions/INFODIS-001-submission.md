# INFODIS-001 — Bugcrowd Submission Draft

**Program:** Vinted UAB (vinted-uab-mbb)  
**Target:** ems.it.vinted.com  
**Type:** Security Misconfiguration — Third-Party Software Exposure  
**Severity:** P3 (Medium)  
**Status:** HYPOTHESIS — Requires account confirmation of CVE range  
**Prepared:** 2026-11-20

---

## Title

FortiClient EMS admin panel (ems.it.vinted.com) exposed to public internet — corporate endpoint management with critical CVEs in product family

---

## Target

**Asset:** ems.it.vinted.com  
**Type:** Web Application (admin panel)  
**Program tier:** Secondary

---

## Summary

Vinted's FortiClient Endpoint Management Server (EMS) admin panel at `ems.it.vinted.com` is accessible from the public internet without requiring VPN or any network-level controls. FortiClient EMS is a corporate security tool that manages:

- Device compliance and policy enforcement for all Vinted employees
- Certificate distribution and VPN configuration
- Endpoint security agent (FortiClient) deployment

The panel is accessible at `https://ems.it.vinted.com/` and responds with a login form. The product is FortiClient EMS (confirmed from JS bundle analysis and UI metadata), running on the **7.4.x branch** (version string "Version 7.4.0 Build X" in JS bundle).

Fortinet has published critical CVEs for FortiClientEMS in the 7.4.x branch:
- **CVE-2026-21643** (FG-IR-25-1142, 2026-02-06): Unauthenticated SQL injection in the administrative GUI. Affects FortiClientEMS 7.4.4. CVSS Critical.
- **CVE-2026-35616** (FG-IR-26-099, 2026-04-04): Improper Access Control — unauthenticated API authentication and authorization bypass. Affects FortiClientEMS 7.4.5 and 7.4.6. CVSS Critical.
- **CVE-2023-48788** (FG-IR-24-007): Unauthenticated SQL injection in the DAS component. Affects 7.2.x/7.0.x and possibly 7.4.x.

---

## Steps to Reproduce

**Confirm public exposure:**

```bash
curl -sI https://ems.it.vinted.com/ -H "User-Agent: Mozilla/5.0"
```

Expected: HTTP 200, `Server: Apache`, login form in body

**Confirm product identity:**

Navigate to `https://ems.it.vinted.com/` in a browser. The login page shows "FortiClient Endpoint Management Server" in the page title/UI, and the JavaScript bundle at `/static/dist/main.5ef426dda7bbe08a.js` contains:

- Fortinet documentation URLs (`docs.fortinet.com/product/forticlient-ems`)
- FortiGuard encyclopedia references  
- Version string `Version 7.4.0 Build X`
- Axios base URL `/api/v1/` with CSRF cookie `csrftoken`

**Confirm unauthenticated API access (additional evidence):**

```bash
# Confirm EMS is live and responding
curl -s https://ems.it.vinted.com/api/v1/system/capabilities/auth
# Returns: {"result":{"retval":1,"message":null},"data":{"ldap":false,"saml":false,"radius":true}}

# Confirm system version endpoint exists
curl -s https://ems.it.vinted.com/api/v1/system/version
# Returns 401: {"result":{"retval":-4,"message":"Session has expired or does not exist."}}
```

---

## Impact

**Corporate Endpoint Management Exposure:**

FortiClient EMS manages security for all Vinted employees' devices. A successful compromise would allow:
- Reading and modifying endpoint security policies (device compliance rules, certificate chains)
- Disabling security controls on employee devices
- Extracting employee device information (device names, OS versions, security status)
- Lateral movement into Vinted's internal network via VPN configuration manipulation

**CVE Applicability:**

The running version is confirmed as 7.4.x. If the specific build is 7.4.4, 7.4.5, or 7.4.6, critical unauth vulnerabilities (SQL injection and authentication bypass) allow full system compromise without credentials. Vinted's security team should confirm the exact build number via `GET /api/v1/admin/license` (requires authentication).

**Even without CVE exploitation**, internet exposure of an admin panel for corporate endpoint security is a P3 security misconfiguration. A network-level control (IP allowlist, VPN gateway, Zero Trust proxy) should restrict access to Vinted's corporate network.

---

## Proof of Concept

**1. Browser access to login page:**

Navigate to `https://ems.it.vinted.com/` — login form loads from public internet with no VPN required.

**2. Product identification via API:**

```
$ curl -s https://ems.it.vinted.com/api/v1/system/capabilities/auth
{"result":{"retval":1,"message":null},"data":{"ldap":false,"saml":false,"radius":true}}
```

This confirms the FortiClient EMS API is live and accepting unauthenticated requests at `/api/v1/`.

**3. Version confirmation from JS bundle:**

The file `https://ems.it.vinted.com/static/dist/main.5ef426dda7bbe08a.js` (served 2026-11-20) contains:
- `"Version 7.4.0 Build X"` — version template
- Multiple references to `fortiguard.com`, `docs.fortinet.com`

---

## Suggested Remediation

1. **Immediate**: Restrict access to `ems.it.vinted.com` to Vinted's corporate IP ranges or require VPN authentication before the EMS login page is served
2. **Confirm version**: Check if the running build is in the CVE-affected range (7.4.4–7.4.6). Apply patches if so
3. **Consider**: Whether EMS needs to be internet-accessible at all. If EMS manages VPN configuration, all access could be internal-only

---

## Notes

- This is a separate finding from INFODIS-002 (3 unauthenticated API endpoints). INFODIS-001 covers the admin panel's internet exposure and CVE risk; INFODIS-002 covers specific API endpoints that bypass authentication entirely
- Target added as "New" to Vinted's program — low duplicate risk
- Do NOT attempt to exploit CVEs — this report covers exposure evidence only

---

*Report prepared 2026-11-20 by researcher using Bugcrowd account cici@bugcrowdninja.com*
