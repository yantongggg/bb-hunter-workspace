---
name: bb-proof-reporter
description: "Turn findings into reproducible and actionable bug bounty report packages with impact, prerequisites, evidence, root cause and remediation. Prepares the package only; never submits."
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

## Package

This skill prepares the report package only. It does not decide to submit and does not submit.

The package must contain:

- **Replayable PoC:** the minimal sequence as sanitized requests or a script that replays it.
- **Baseline:** the unmodified request and its normal response, showing the expected behaviour.
- **Negative control:** a variant that should fail and does, so the delta is not noise.
- **Before-and-after screenshots:** redacted, showing state before and after the issue.
- **Program severity:** the rating under the program's own severity scheme, or `unknown`.

Claude Sonnet checks the screenshots: that they are redacted and that they show the before and after states. DeepSeek V4 Pro cannot read images, so it does not do this check.

## Severity

- P3, P4 and unknown severity stay drafts.
- P0, P1 and P2 are marked ready for the office gate. They still do not submit unless the separate office gate returns allow.
