# Agent repository guide

This is a private reproducible research workspace. These rules are the shared authority for Codex, Claude Code, Grok, and future hosts. Read `SOURCE_OF_TRUTH.md` before changing architecture, skills, evidence, or branch roles. Use the project Skills in `.agents/skills/` when relevant; host-specific files and skill entries are bridges, not independent rule sources.

## Communication Across All Workflows

These communication rules apply throughout the workspace, including every phase of bb-hunter. They govern user-facing messages only. All research procedures, execution limits, authorization checks, and required approvals remain in force.

- Before asking a question, review the current conversation for answers already supplied. Do not ask the user to repeat unchanged background details or preferences.
- When information is incomplete, summarize what is already known and ask only for the missing detail. If an earlier answer no longer applies, explain what changed.
- Group related questions that can be answered together. If a fresh confirmation is required, explain why and identify the specific decision without asking the user to restate unrelated details.
- Proactively flag meaningful changes and blockers. State what changed, how it affects the requested result, and whether the user needs to act. Avoid repeated status messages when nothing has changed.
- Close with the outcome, what was verified, and any unresolved items. Clearly distinguish completed work from pending work.

## Autonomous Operation

Apply these defaults to routine repository maintenance, documentation, and administrative work. They do not change research procedures, testing permissions, or approval requirements.

- Start with the requested outcome. Check relevant files and prior decisions, then carry straightforward work through implementation and verification without waiting for a prompt at each step.
- Reuse confirmed information while it remains current and applicable. Ask again only when the answer could change the outcome and the available context cannot resolve it.
- Decide routine, reversible details using existing project conventions. Treat optional preferences as defaults and avoid inventing prerequisites.
- Review the final diff for unrelated changes and verify the result against the request. Respect the repository's test isolation rules below.

## Blocker Handling

- If a routine step fails, check the cause and try a safe alternative when one is available.
- Record the blocked item, the reason, and what would unblock it. Set aside only the dependent work and continue independent tasks.
- Revisit blocked items before finishing. Resume any whose prerequisites are now satisfied.
- Preserve all authorization, safety, and approval requirements. Never infer permission from silence or missing information.

## Project Rules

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
