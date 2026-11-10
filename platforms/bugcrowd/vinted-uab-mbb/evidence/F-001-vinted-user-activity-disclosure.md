# F-001 — Unauthenticated User Activity Timestamp & Presence Disclosure

- **Status:** LEAD (reproduced, awaiting independent confirmation)
- **Category:** Sensitive Data Exposure / Privacy
- **Bugcrowd VRT:** Server Security Misconfiguration > Sensitive Data Exposure > PII Disclosure
- **Target / actor:** `www.vinted.com` (Primary) / unauthenticated researcher
- **Affected route(s):** `GET https://www.vinted.com/api/v2/users/{user_id}`
- **Severity estimate:** P3 ($200–$500) — PII exposure without direct account takeover path
- **Run reference:** N/A — manual verification via browser with anonymous session cookie
- **Confirmed:** 2026-11-11

## Security invariant
The public Vinted user profile UI (`www.vinted.com/member/{username}`) does not display a user's last login timestamp or real-time online/presence status. These fields are private user activity data. An unauthenticated request to the users API endpoint must not return them.

## Prerequisites
1. Any web browser that has visited `www.vinted.com` once (anonymous session cookie auto-issued).
2. Any valid integer user ID (obtainable from public item listing URLs: `www.vinted.com/items/{item_id}` contains the seller's user ID).

## Minimal reproduction
1. Visit `https://www.vinted.com` in a browser (auto-issues anonymous session cookie).
2. Navigate to `https://www.vinted.com/api/v2/users/1`.
3. Observe the JSON response includes sensitive fields not shown in the profile UI.

**Request:**
```
GET /api/v2/users/1 HTTP/2
Host: www.vinted.com
Cookie: _vinted_fr_session=<anonymous session>
```

**Observed response (excerpt):**
```json
{
  "user": {
    "id": 1,
    "login": "ajanauskas",
    "last_loged_on": "today 04:38 AM",
    "last_loged_on_ts": "2026-11-10T04:38:29-07:00",
    "is_online": false,
    "verification": {
      "facebook": {"valid": true, "verified_at": "2017-04-22T05:19:52-06:00"},
      "google": {"valid": true, "verified_at": "2017-05-22T06:41:33-06:00"}
    },
    "is_on_holiday": false,
    "hates_you": false,
    "is_hated": false
  }
}
```

## Expected vs actual
**Expected:** The API should not return `last_loged_on`, `last_loged_on_ts`, or `is_online` for unauthenticated requests. At minimum, authenticated requests from OTHER users should not see these fields.

**Actual:** Any unauthenticated request (requires only the auto-issued anonymous session cookie) returns the target user's precise last login timestamp, online status, social login connection dates, and block relationship status.

## Confirmed impact
- **Activity surveillance**: An unauthenticated attacker can track when any of Vinted's 20M+ users was last active, in near-real-time.
- **Online status tracking**: `is_online` reflects real-time presence, enabling continuous monitoring of user activity without the user's knowledge.
- **Social login correlation**: `verification.facebook.verified_at` and `verification.google.verified_at` expose when social accounts were connected, potentially correlating Vinted accounts with social identities.
- **GDPR implications**: Vinted is an EU-registered company (Vinted UAB, Lithuania). Exposing user presence/activity data without consent may violate GDPR Article 5 (data minimization) and Article 25 (privacy by design).

## Bugcrowd known-issues context
Bugcrowd brief shows **0 unique submissions** in Sensitive Data Exposure for `www.vinted.com`. This finding is not a known duplicate.

## Root cause hypothesis
The `/api/v2/users/{id}` endpoint returns the full internal user object. The fields `last_loged_on`, `last_loged_on_ts`, and `is_online` are likely used by authenticated user sessions (e.g., to show "online now" indicators in their own inbox) but the endpoint lacks a field-level access control check to strip these fields for unauthenticated or cross-user requests.

## Remediation
1. Strip `last_loged_on`, `last_loged_on_ts`, `is_online` from the API response for unauthenticated requests and for requests from users other than the profile owner.
2. Audit all other fields in the user API response (`verification`, `hates_you`, `is_hated`, `is_on_holiday`, `action_restriction`) for similar over-exposure.

## Retest
After fix: `GET /api/v2/users/1` without an authenticated session should not contain `last_loged_on`, `last_loged_on_ts`, or `is_online` in the response body.
