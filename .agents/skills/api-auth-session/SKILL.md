---
name: api-auth-session
description: "Investigate JWT, OAuth/OIDC, PKCE, MFA, device binding, refresh tokens, revocation, recovery and authentication gateway inconsistencies."
---

# API Authentication & Session Hunter

Draw issuer / client / session / account-link diagram. Authentication bugs are only findings when they yield a session or identity the caller should not have.

## JWT

Signature required, `alg` not `none`/confused, `iss`/`aud` bound, `exp` enforced, `sub` bound to the account actually authorized. A decoded claim is not a vulnerability.

## OAuth / OIDC

Exact `redirect_uri` match, `state` and PKCE bound to the browser that started the flow, `response_type` not switchable to `token` unless implicit is intended, authorization code one-time, `redirect_uri` re-sent at token exchange. Account linking must not attach B’s IdP identity onto A’s session without proof.

Non-happy paths (Frans Rosén “dirty dancing” class): break `state`, switch `response_type`, use a slightly wrong redirect, then look for code/token reflection on error pages, third-party scripts, Referer, and `postMessage`. Prove leak on a self-owned client.

## Lifecycle

Refresh rotation and reuse detection, logout/revocation, password reset invalidates sessions, MFA step-up on sensitive ops, recovery codes, device binding, gateway identity headers (`X-User-Id`, `X-Forwarded-User`) ignored unless signed.

## Differential states

Unauthenticated; low-privilege; expired; revoked; wrong audience/scope; other owned account. Hold other factors constant.

## Result

Which binding failed, demonstrated session/identity effect, impact, fix. No raw tokens in git.
