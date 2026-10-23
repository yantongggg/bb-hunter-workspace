# Test case library

These are **test designs**, not confirmed vulnerabilities and not configured requests. Copy cases into an appropriate target/cases/ folder, replace REPLACE_* endpoints and set local environment variables. Dry-run first.

- AUTH: missing/invalid authentication
- AUTHZ: ownership and function-level authorization
- INPUT: privileged field mass assignment
- BL: prices, state transitions, refunds and rewards
- RACE: replay and idempotency (sequential runner; not concurrent)
- GRAPHQL: per-resolver authorization

Assertion PASS/FAIL does not alone prove a vulnerability. Compare persisted state and use self-owned fixtures.
