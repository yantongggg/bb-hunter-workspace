# WorldBestTester — Meja Marmar

Historical engagement record for the **Malaysia Testing Cup 2026 — Malaysia Qualifier**, executed on 14 November 2026 against the event-provided Meja Marmar / Dapur test object.

## Status boundary

- Engagement type: authorized software-testing competition, not bug bounty.
- Test Plan: submitted and later saved with the final summary attachment.
- Tester submissions: 19 defect reports.
- Team event list at summary time: 26 defect reports plus one earlier summary entry.
- Adjudication: submitted, but no judge acceptance or final score is recorded here.
- Canonical machine-readable record: `research/engagement.json` and `research/submissions.json`.
- Local evidence owner: `validation-artifacts/wbt-2026-live-20261114/`; raw evidence is deliberately not copied into this repository.

The structured hypotheses remain `likely`, not `confirmed`, because the repository confirmation gate was not used during the browser-led competition and no final WBT adjudication has been imported.

## Outcome

The release assessment was **Not ready for production**. The strongest demonstrated risks were cross-diner tray access, refund over-credit/under-credit, duplicate concurrent balance credit, invalid paid-state cancellation, and a race that made a refunded final ticket actionable again.

## Sanitization

This target stores titles, requirements, expected/actual final states, control summaries, submission metadata and SHA-256 references to local notes. It excludes passwords, cookies, HAR files, raw requests, payment codes, and full screenshots.
