# Agent repository guide (Grok and Codex)

This is a private reproducible research workspace. Use the project Skills in `.agents/skills/` when relevant. Grok also loads them from `~/.grok/skills` via `tools/skill_discovery.py`, so hunts outside this repo still find `$bb-hunter` and the specialists. The same instructions apply to Grok and Codex.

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
