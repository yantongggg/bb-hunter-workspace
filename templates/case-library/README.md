# Test case library

These are **test designs**, not confirmed vulnerabilities. Copy into a target `cases/` folder, replace `REPLACE_*` endpoints, set local environment variables, dry-run first.

- AUTH: missing/invalid authentication, OAuth redirect
- AUTHZ: ownership, verbs, query/body ID, nested parent, export/list
- INPUT: privileged field mass assignment, array wrap
- BL: prices, skipped steps, stale quotes, refunds, rewards
- RACE: replay and idempotency (`race_run.py` for concurrency)
- GRAPHQL: `node(id)` and nested resolver authz
- SSRF: webhook/callback URL

Assertion PASS/FAIL does not prove a vulnerability. Compare persisted state on self-owned fixtures. Run `$false-positive-validator` before reporting.
