# Codex repository guide

This is a private reproducible research workspace. Use the project Skills in .agents/skills/ when relevant (nine bug bounty Skills plus CTF Solver and ScopeWeaver Operator).

- Save each program at platforms/<platform>/<target>/ and keep independent run history.
- Do not commit credentials, tokens, cookies, customer/banking data, raw captures or private evidence.
- Every case records actor, invariant, prerequisites, baseline, one modification and expected outcome.
- Store sanitized results and replay command in timestamped runs; preserve previous runs.
- Distinguish untested, hypothesis, confirmed, disproved and inconclusive.
- Prefer small controlled experiments and fixtures; never infer security issues merely from an HTTP status.
- Do not mix employer/internal materials with personal bug bounty work.

- CTF cases live under ctf/<event>/<challenge>/, with reproducible solvers and timestamped runs.
- ScopeWeaver is a separate, pinned upstream checkout; project-local integration documentation is under integrations/scopeweaver/. Do not assume the backend or MCP adapter is running.
