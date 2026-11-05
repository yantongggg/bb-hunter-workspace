# MTC 2026 validation records

This directory stores sanitized, commit-bound validation records. It must not
contain credentials, cookies, private traffic, customer data, hidden benchmark
ground truth or fabricated reviewer output.

Expected generated layout:

```text
manifest.json
retest-catalog.json
codex/
  implementation-report.md
  test-results.json
  competition-results.json
  known-limitations.md
deepseek/
  availability.json
  evaluation.json              # only after a real successful API call
  raw-response.json            # sanitized model API response
claude/
  availability.json
  code-review.json             # only after a real successful CLI call
  retest-results.json          # host-captured execution, not model prose
  raw-response.json
  logs/
final/
  resolutions.json
  acceptance.json
  acceptance-report.md
```

Missing reviewers remain PENDING. A real failed availability probe may write a
BLOCKED `availability.json`, but must not write an evaluation receipt.

