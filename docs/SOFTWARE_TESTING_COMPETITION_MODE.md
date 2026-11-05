# Software Testing Competition Mode

Competition Mode is an artifact and time-control layer separate from BB Hunter's
security finding-confirmation pipeline.

```bash
python3 tools/bbctl.py competition init \
  --run MTC-2026-001 \
  --application 'Unknown browser application' \
  --environment 'Chromium, isolated fixture' \
  --duration-minutes 180

python3 tools/bbctl.py competition plan --run MTC-2026-001 --from-file plan.json
python3 tools/bbctl.py competition design --run MTC-2026-001 --from-file design.json
python3 tools/bbctl.py competition execute --run MTC-2026-001 \
  --case TC-001 --status FAIL --actual 'Observed result' \
  --verification VERIFIED --evidence evidence/TC-001.json
python3 tools/bbctl.py competition defect --run MTC-2026-001 --from-file BUG-001.json
python3 tools/bbctl.py competition nonfunctional --run MTC-2026-001 --from-file nfr.json
python3 tools/bbctl.py competition summary --run MTC-2026-001 --from-file summary.json
python3 tools/bbctl.py competition status --run MTC-2026-001
python3 tools/bbctl.py competition render --run MTC-2026-001 --output test-report.md
```

The mode enforces complete test-plan fields, executable test cases, explicit
actual results, evidence for VERIFIED execution, and two reproductions plus
evidence before a defect may be marked REPRODUCED. Unexecuted tests remain
unverified. The final eight normalized minutes freeze new discovery and direct
the operator to validate submissions.

Its scorecard reports readiness of the six core categories. It is not an
official score and does not award points based on artifact existence alone.

