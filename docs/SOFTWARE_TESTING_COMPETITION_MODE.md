# Software Testing Competition Mode

Competition Mode is an artifact and time-control layer separate from BB Hunter's
security finding-confirmation pipeline.

```bash
python3 tools/bbctl.py competition init \
  --run MTC-2026-001 \
  --application 'Unknown browser application' \
  --environment 'Chromium, isolated fixture' \
  --duration-minutes 180 \
  --root /path/to/isolated/competition-runs

python3 tools/bbctl.py competition plan --run MTC-2026-001 --from-file plan.json
python3 tools/bbctl.py competition design --run MTC-2026-001 --from-file design.json
python3 tools/bbctl.py competition execute --run MTC-2026-001 \
  --case TC-001 --status FAIL --actual 'Observed result' \
  --verification VERIFIED --evidence evidence/TC-001.json
python3 tools/bbctl.py competition defect --run MTC-2026-001 --from-file BUG-001-candidate.json
python3 tools/bbctl.py competition review-evidence --run MTC-2026-001 --from-file BUG-001-review.json
python3 tools/bbctl.py competition reclassify --run MTC-2026-001 --from-file BUG-001-reclassification.json
python3 tools/bbctl.py competition nonfunctional --run MTC-2026-001 --from-file nfr.json
python3 tools/bbctl.py competition summary --run MTC-2026-001 --from-file summary.json
python3 tools/bbctl.py competition status --run MTC-2026-001
python3 tools/bbctl.py competition render --run MTC-2026-001 --output test-report.md
python3 tools/bbctl.py competition finalize --run MTC-2026-001 --manifest manifest.json
```

Pass the same `--root` value to every command when the run is outside the
repository default. This keeps a rehearsal or live competition package isolated
without importing the Python module directly.

The mode enforces complete test-plan fields, executable test cases, explicit
actual results, evidence for VERIFIED execution, and two reproductions plus
evidence before a defect may be marked REPRODUCED. A defect is first recorded as
`CANDIDATE`; primary evidence is then reviewed at native resolution. Only an
`ALIGNED` review permits `REPRODUCED`, while `REJECTED` requires a
`CONTRADICTED` review. Reclassification preserves the old status and reproduction
count in an immutable event and can reconcile a linked execution explicitly. A
`FAIL` execution can only be reconciled away from `FAIL` by rejecting its defect
on contradictory primary evidence; `DUPLICATE` or `CANDIDATE` reclassification
cannot rewrite it. Every reconciliation is shown in the rendered report with its
prior status, reviewer and reason.

A `VERIFIED` execution needs at least one local evidence file (which `finalize`
hashes); a URL alone cannot verify an outcome. Defects name the test cases they
explain in `case_ids`, which must be designed cases.
Unexecuted tests remain unverified. The final eight normalized minutes freeze new
discovery and direct the operator to validate submissions.

The first `execute` requires both a complete plan and executable design. Before
that execution is appended, Competition Mode automatically freezes canonical
SHA-256 hashes of the recorded plan and design and writes a
`PLANNING_BASELINE_FROZEN` event. Plan or design replacement is rejected after
the freeze. Every later execution and `finalize` revalidates both hashes, so a
manual edit to `run.json` cannot silently convert a post-hoc plan into a
contemporaneous one. `competition status` and the rendered report expose the
baseline as `PENDING`, `FROZEN`, or `TAMPERED`.

`finalize` is available only during that freeze window (or after the deadline).
It requires a summary, all six artifact categories, and a JSON manifest whose
`run_id`, file sizes and SHA-256 values revalidate. Every local evidence reference in
executions, defects, non-functional observations and primary-evidence reviews
must be covered by the manifest. A mismatch leaves the run open.

The UAT and competition reports list PASS, FAIL, BLOCKED and INCONCLUSIVE
separately. In UAT output, `ran` is explicitly defined as pass + fail +
inconclusive; blocked and untested are reported independently. Uninstrumented
resource use is `UNAVAILABLE` with null values, never a misleading numeric zero.

Its scorecard reports readiness of the six core categories. It is not an
official score. Plan, analysis/design and implementation readiness only confirm
the artifact was recorded; the other three require evidence:

- **Execution and bug reporting** needs every designed case dispositioned — a
  `VERIFIED` PASS/FAIL, or an explicit `BLOCKED`/`INCONCLUSIVE` outcome — and
  every case whose latest outcome is `FAIL` named in the `case_ids` of a
  `REPRODUCED` defect. An unrelated reproduced defect does not cover a failure.
  At least one case must have a verified PASS or FAIL; a run where every case is
  blocked or inconclusive is not ready. A clean verified run passes without
  inventing a defect.
- **Non-functional testing** needs at least one verified observation with
  evidence; unverified notes leave it `INCONCLUSIVE`.
- **Summary report** is `INCONCLUSIVE` while it recommends `GO` despite open,
  failing, blocked or inconclusive cases or reproduced defects.

`status`, the rendered report and a refused `finalize` list each unmet condition
as a readiness blocker, with case coverage (dispositioned vs designed).
