# MTC 2026 rehearsal-driven improvements

Source rehearsal: `MTC-FINAL-001`, a literal 180-minute isolated Mattermost Team
Edition 12.0.1 run completed on 2026-11-06 (Asia/Kuala_Lumpur). The external
training package contains 18 verified executions, three reproduced defects and
one rejected false positive. It is evidence for workflow behavior on that
fixture, not an official score or broad product certification.

## Failures converted into controls

| Rehearsal observation | Implemented control | Verification |
| --- | --- | --- |
| BUG-201 prose contradicted both retained screenshots | Native-resolution primary-evidence review plus audited defect reclassification and optional linked-execution reconciliation | Public-API and CLI integration tests reproduce the reject-and-correct path |
| The run remained `RUNNING` because no close command existed | `competition finalize` verifies the freeze window, six categories, summary, manifest hashes and evidence coverage before appending `RUN_COMPLETED` | Tests reject early close, changed evidence and uncovered evidence references |
| UAT summary omitted the inconclusive count | Explicit pass/fail/blocked/inconclusive/untested totals; `ran` definition is printed | UAT renderer and CLI tests |
| Numeric zeros looked like measured resource consumption | Default measurement status `UNAVAILABLE` and null values | Competition initialization regression test |
| Isolated run commands required Python imports | `--root` on every Competition Mode command | Subprocess test initializes and reads an external run |
| A later browser drill started execution before freezing its written plan | First execution now requires complete plan/design, freezes canonical hashes before the execution event, and blocks replacement or hash drift | Public API tests cover freeze order, replacement rejection, subsequent-execution tampering and finalization tampering |

## Evidence contract

A `REPRODUCED` defect now requires two attempts, evidence references, and an
aligned primary-evidence review. A rejected claim requires contradictory primary
evidence. Review receipts cannot target a missing defect or execution. The final
manifest binds the run ID and uses relative paths, byte sizes and SHA-256 values; traversal, missing
files, duplicate paths, changed content and unlisted local evidence references
block finalization.

## Remaining work before 14 November

- Exercise the new commands in another bounded unfamiliar-application drill.
- Add sanitized execution-receipt generation instead of authoring receipts by hand.
- Add built-in report/reference linting and a documented Python 3.11 guard.
- Complete Safari and real assistive-technology coverage when authorised tooling is available.

Passing repository tests proves these controls, not autonomous black-box finding
quality. New application claims still require independent execution evidence and
false-positive review.
