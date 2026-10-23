---
name: bb-proof-reporter
description: "Turn findings into reproducible and actionable bug bounty reports with impact, prerequisites, evidence, root cause and remediation."
---

# Bug Bounty Proof & Reporting

A confirmed finding needs reachable entry point, violated security invariant, minimal request sequence, exact altered variable, observed side effect and realistic impact. Scanner alerts or code-only suspicions are hypotheses.

## Triage
Trim speculative steps; keep prerequisites; use owned fixture identifiers and redact tokens, cookies, customer records, payments and PII. Distinguish business-intended behavior from broken server enforcement. Specify actor role, tenant, session, object status, idempotency key and async settlement conditions. Verify response versus actual persisted state.

## Report structure
- **Title:** vulnerability and affected operation.
- **Summary:** failed control and attacker capability, two sentences.
- **Prerequisites:** test actors/resources, no credentials.
- **Steps:** minimal reproducible sequence; sanitized HTTP examples or source line references.
- **Expected vs actual:** objective policy and demonstrated side effect.
- **Impact:** realistic ability to view/change objects, money or entitlements; do not invent maximum loss.
- **Root cause:** exact middleware, policy, parser or transaction boundary.
- **Remediation:** server-side invariant and regression test.
- **Evidence status:** Confirmed / Likely / Unverified / Disproved with reason.

Produce triage-ready prose. Avoid severity inflation and invented test history. Place sanitized report in target/reports/ and link the precise test case and run.
