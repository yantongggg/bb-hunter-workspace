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
count in an immutable event and can reconcile a linked execution explicitly.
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
official score and does not award points based on artifact existence alone.
Execution and bug-reporting readiness does not require inventing a defect: a
run with verified executions and no failed case can pass that readiness gate.
If any case is recorded as `FAIL`, however, the gate remains `INCONCLUSIVE`
until at least one evidence-reviewed defect is `REPRODUCED`.
