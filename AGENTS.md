# Agent repository guide

This is a private reproducible research workspace. These rules are the shared authority for Codex, Claude Code, Grok, and future hosts. Read `SOURCE_OF_TRUTH.md` before changing architecture, skills, evidence, or branch roles. Use the project Skills in `.agents/skills/` when relevant; host-specific files and skill entries are bridges, not independent rule sources.

- Save each program at `platforms/<platform>/<target>/` and keep independent run history.
- Do not commit credentials, tokens, cookies, customer/banking data, raw captures or private evidence.
- Every case records actor, invariant, prerequisites, baseline, one modification and expected outcome.
- Store sanitized results and replay command in timestamped runs; preserve previous runs.
- Distinguish untested, hypothesis, confirmed, disproved and inconclusive.
- Prefer small controlled experiments and fixtures; never infer security issues merely from an HTTP status.
- Do not mix employer/internal materials with personal bug bounty work.
- Hunting method: `docs/HUNTING_PLAYBOOK.md`. Coordinator skill: `$bb-hunter`. Engine: `docs/RESEARCH_ENGINE.md` and `python3 tools/bbctl.py`.
- Every hypothesized finding goes through `$false-positive-validator` and the evidence gate (`bbctl finding confirm`) before `$bb-proof-reporter`.
- Allocate reasoning depth with `python3 tools/bbctl.py reason --task <task>`. Do not hardcode vendor-specific reasoning settings.

Specialist skills: `$api-surface-mapper`, `$js-recon`, `$api-authz-hunter`, `$api-auth-session`, `$api-input-contract`, `$business-logic-hunter`, `$race-state-hunter`, `$graphql-api-hunter`, `$ssrf-callback-hunter`, `$adversarial-reasoner`, `$knowledge-curator`, `$source-assisted-hunter`.

- CTF cases live under `ctf/<event>/<challenge>/`, with reproducible solvers and timestamped runs. Use `$ctf-solver`.
- ScopeWeaver is a separate, pinned upstream checkout; project-local integration documentation is under `integrations/scopeweaver/`. Do not assume the backend or MCP adapter is running. Use `$scopeweaver-operator` only when that service is up.
- Official program policy is the authority. Record it with `bbctl scope` before expanding tests. Local scope files must reflect that policy, not replace it.
- Planner or orchestration code may rank and replan experiments, but it must not bypass scope enforcement, identity separation, the shared HTTP transport, cleanup obligations, evidence integrity, or independent confirmation. See `docs/SATOKI2_INTEGRATION_BOUNDARY.md`.
- Run the full test/evaluation suite only in a disposable clone outside the active worktree set until tracked-state mutation is fixed. A linked Git worktree is not sufficient: current tests can resolve and mutate the canonical checkout. A green test result does not authorize committing generated fixture state.
- Dashboard reporting: results the Research Command Center reads (CTF lane `result.json`, grader receipts, regression reports) follow `docs/DASHBOARD_REPORTING.md`: a real date on every result, failed runs kept, unknown stays unknown, no secrets, no uplift written into result files.
