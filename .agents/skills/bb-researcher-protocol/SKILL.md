---
name: bb-researcher-protocol
description: Review existing BB Hunter case evidence, apply the repository's evidence and recordkeeping rules, and document remediation verification.
---

# Researcher Protocol

## Case record

- Keep each program under `platforms/<platform>/<target>/`. Review its existing case and run history before adding a record. Keep CTF case records under `ctf/<event>/<challenge>/` and keep employer materials separate from personal research.
- Record the actor, invariant, prerequisites, baseline, one modification, and expected outcome. For reviewed results, include the observed outcome, affected principal or resource, fixture ownership, and any persisted effect supported by the evidence.
- Save a timestamped run with evidence references, sanitized results, and the replay command for the authorized fixture check if one was used. Record a missing command or missing evidence as a gap. Keep earlier runs intact.
- Exclude credentials, tokens, cookies, customer or banking data, raw captures, and private evidence from versioned records.

## Evidence maturity and status

- Use the repository status vocabulary `untested`, `hypothesis`, `confirmed`, `disproved`, and `inconclusive`. Set status according to the evidence for the specific claim.
- A plausible explanation, HTTP status, or scanner alert may support a hypothesis. Review the baseline, alternative explanations, and evidence of the actual effect on the relevant resource or fixture.
- Before recording a finding as `confirmed` or preparing a report, verify that the case has an independent false-positive review on record and that the repository's `bbctl finding confirm` gate passed. The confirmation requirements in `tools/bbintel/core.py` govern promotion.
- Track local technical confirmation, program acceptance, and payment as separate statuses. For remediation, add a new timestamped run and record `still_reproducible`, `fixed`, or `inconclusive`, with supporting evidence.
