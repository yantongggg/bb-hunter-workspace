# Layer 4 — operational skills

Skills live in `.agents/skills/`. This folder records the mapping from techniques to skills.

| Technique family | Skill |
|---|---|
| BOLA / BFLA / tenant | `$api-authz-hunter` |
| JWT / OAuth / session | `$api-auth-session` |
| Mass assignment / parser | `$api-input-contract` |
| Money / workflow | `$business-logic-hunter` |
| Race / idempotency | `$race-state-hunter` |
| GraphQL | `$graphql-api-hunter` |
| SSRF / webhooks | `$ssrf-callback-hunter` |
| JS / HAR / OpenAPI | `$js-recon`, `$api-surface-mapper` |
| Source-assisted variants | `$source-assisted-hunter` |
| Hypothesis / chain / gate | `$adversarial-reasoner` |
| KB ingest / retrieve | `$knowledge-curator` |
| False-positive kill | `$false-positive-validator` |
| Report | `$bb-proof-reporter` |
| Coordinate | `$bb-hunter` |
| UAT case matrix | `$uat-case-result-md` |
