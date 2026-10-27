---
name: uat-case-result-md
description: >
  Record every UAT or identity-binding test case and its result in a markdown matrix.
  Use when the user says 把全部testcase 和 result记录起来, asks to log all test cases and results,
  or wants a case-by-case UAT matrix instead of a bounty finding report.
user-invocable: true
origin: learn
---

# UAT test-case + result matrix

When the user asks to record all test cases and results, write a markdown matrix. Do not stop at a one-line "no vuln" summary. Do not use `$bb-proof-reporter` for this job.

## Triggers

- 把全部testcase 和 result记录起来

## Steps

1. List every case that was actually run. One row per case. Include case id, actor, object, operation, expected invariant, observed response, persisted state, and result (`pass` / `fail` / `blocked` / `inconclusive`).
2. Put the matrix in `UAT-CASES.md` at the project or target root, or `research/UAT-CASES.md` when that tree exists.
3. Separate tested from guessed. A case with no observed response is `untested`, not `pass`.
4. After the table, add a short totals line: how many ran, how many failed, how many blocked.
5. Redact tokens, cookies, customer records, payments, and PII.
6. Persist by appending. If `UAT-CASES.md` already exists, add the new table below it.
7. Actor identity in the matrix must be the exact mailbox or account id the user gave.
8. Write with `python3 tools/uat_matrix.py --out UAT-CASES.md --json <cases.json>`.
