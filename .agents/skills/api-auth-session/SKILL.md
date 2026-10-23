---
name: api-auth-session
description: "Investigate JWT, OAuth/OIDC, PKCE, MFA, device binding, refresh tokens, revocation, recovery and authentication gateway inconsistencies."
---

# API Authentication & Session Hunter

Draw issuer/client/session diagram; distinguish authentication from authorization.

## JWT
Inspect signature verification and allowed algorithms, issuer/audience checks, key selection, expiry/not-before, permission/scope mapping and subject-to-account binding. A decoded JWT claim alone is not a vulnerability.

## OAuth2/OIDC
Review code + PKCE, state/nonce, redirect URI exactness, callback binding, consent/scope, token substitution, account linking and confused-client scenarios.

## Lifecycle
Check refresh token rotation/reuse, revocation, logout, privilege changes, password-reset invalidation, device enrollment/binding, MFA step-up, recovery paths, parallel legacy endpoints and gateway-supplied identity headers.

## Differential states
Unauthenticated; valid low-privilege token; expired/revoked token; wrong audience/scope; not step-up verified; alternate test account/device. Hold other factors constant and use only owned test sessions.

## Result
Report precisely which validation/binding invariant failed, demonstrated consequence, impact and remediation. Do not publish secrets, working credentials, raw tokens, real account or payment data.
