---
name: bb-hunter
description: Coordinate defensive source review, evidence assessment, and remediation follow-up in the BB Hunter workspace. Use for reviewing supplied artifacts, organizing case records, and checking the evidence behind findings.
---

# BB Hunter — Research Coordinator

Use the repository guidance in `AGENTS.md` and `SOURCE_OF_TRUTH.md`. On a host with a separate project directory, resolve workspace paths against the checkout containing the case.

## Review loop

1. Identify the case, its recorded scope, and the artifacts available for review. Use the official program policy as the scope authority and record it through the repository's `bbctl scope` workflow.
2. Review supplied evidence or source code and record the affected invariant, the observed behavior, and any remediation. For case status, evidence checks, or fix verification, read [Researcher protocol](../bb-researcher-protocol/SKILL.md).
3. Save the result within the case's existing timestamped history. Assign status from recorded evidence and the repository's confirmation gate.

## Output

Summarize scope, evidence reviewed, current status, and unresolved questions or remediation verification. Cite the relevant run and artifact paths.
