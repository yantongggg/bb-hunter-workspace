---
name: bb-proof-reporter
description: "Turn findings into reproducible and actionable bug bounty reports with impact, prerequisites, evidence, root cause and remediation."
---

# Bug Bounty Proof & Reporting

Call `$false-positive-validator` first. A confirmed finding needs a reachable entry, failed invariant, minimal sequence, exact delta, observed side effect and realistic impact.

## Report structure

- **Title:** vulnerability + affected operation.
- **Summary:** failed control and attacker capability, two sentences.
- **Prerequisites:** test actors/resources, no credentials.
- **Steps:** minimal sequence; sanitized HTTP or source references; link `runs/<timestamp>/`.
- **Expected vs actual:** policy and demonstrated side effect.
- **Impact:** realistic ability to view/change objects, money or entitlements on the demonstrated class of account. Do not invent blast radius.
- **Root cause:** middleware, policy, parser or transaction boundary.
- **Remediation:** server-side invariant and regression case.
- **Evidence status:** Confirmed / Likely / Unverified / Disproved.

Redact tokens, cookies, customer records, payments and PII. Use `templates/target/reports/FINDING-TEMPLATE.md`. Write to `platforms/<platform>/<target>/reports/`.
