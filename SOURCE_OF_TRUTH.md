# BB Hunter source of truth

Updated: 2026-10-30 (Asia/Kuala_Lumpur)

## Authority map

| Concern | Source of truth | Boundary |
| --- | --- | --- |
| Shared agent rules | `AGENTS.md` | `CLAUDE.md` and host configuration are thin entry points only. |
| Skill logic | `.agents/skills/<name>/SKILL.md` | `.grok/skills` and any global Claude/Codex/Grok installations are bridges only. |
| Research engine | `tools/bbintel/` and `tools/bbctl.py` | Documentation describes behavior; tests and code decide what is implemented. |
| Safety and evidence contracts | `tools/libbb.py`, evidence/confirmation code, and regression tests | Planner output, HTTP status, and report prose cannot override these gates. |
| Target and engagement state | `platforms/<platform>/<target>/` | Keep local reproduction, platform acceptance, and bounty payment as separate statuses. |
| Benchmark claims | Versioned files under `artifacts/` plus the exact commit and command | Run in a disposable clone outside the active worktree set; generated output must not silently rewrite target state. |
| SATOKI2-derived architecture | `docs/SATOKI2_INTEGRATION_BOUNDARY.md` | Import narrow contracts and measured ideas, not SATOKI2 phase directories or unproven uplift claims. |

## Branch consolidation checkpoint

- PR #1 added the adversarial research engine and is merged.
- PR #4 consolidated the complete stacked history of PR #2 and PR #3 into `main`; those PRs must not be integrated again.
- PR #5 merged the separately reviewed `research-engagements` history and this rule/source-of-truth layer into `main`. Its claims remain local technical candidates unless a record explicitly identifies independent platform acceptance or payment.

## Maintenance rule

Change information at its owner, then update derived documentation and regenerate bridges. Do not maintain long-form rules, skills, or finding status independently in multiple worktrees.

## Research Partners (Draft integration)

`collaboration/inbox/candidates/` is the sole RC intake; `collaboration/outbox/`
holds FB/RQ. `tools/bbintel/collaboration.py` owns version/review/state contracts;
`tools/bbintel/partnership.py` adapts the existing research loop and KB. These
records carry research, never execution or confirmation authority. Existing
Knowledge Curator owns Layer 1–4 and promotion. See `docs/RESEARCH_PARTNERS.md` and
`docs/XIXI_TASK_MIGRATION.md`. Draft acceptance is NO-GO until documented external
and evaluation blockers are cleared; interfaces do not establish measured uplift.
