# BB Hunter source of truth

Updated: 2026-12-15 (Asia/Kuala_Lumpur)

## Authority map

| Concern | Source of truth | Boundary |
| --- | --- | --- |
| Daily reading practice | [Shared assessment history](knowledge/study/history.jsonl) and [examiner](scripts/cve_study.py) | [Queue](knowledge/study/README.md) and [corrections](knowledge/study/MISTAKES.md) are snapshots. Scores apply only to reading practice. |
| CVE reading notes | [Learning data](knowledge/learning.json) and [reading rules](knowledge/README.md#learning) | [Handbook](knowledge/LEARNING.md) is generated. Learning notes never change the verification status of a source or case. |
| Public sources and CVE citations | [Layer 1](knowledge/layer1-sources/) and [reviewed references](knowledge/references.json) | [Index](knowledge/INDEX.md) is generated. A citation does not verify a finding. |
| Shared agent rules | `AGENTS.md` | `CLAUDE.md` and host configuration are thin entry points only. |
| Skill logic | `.agents/skills/<name>/SKILL.md` | `.grok/skills` and any global Claude/Codex/Grok installations are bridges only. |
| Research engine | `tools/bbintel/` and `tools/bbctl.py` | Documentation describes behavior; tests and code decide what is implemented. |
| Safety and evidence contracts | `tools/libbb.py`, evidence/confirmation code, and regression tests | Planner output, HTTP status, and report prose cannot override these gates. |
| Target and engagement state | `platforms/<platform>/<target>/` | Keep local reproduction, platform acceptance, and bounty payment as separate statuses. |
| Benchmark claims | Versioned files under `artifacts/` plus the exact commit and command | Run in a disposable clone outside the active worktree set; generated output must not silently rewrite target state. |
| SATOKI2-derived architecture | `docs/SATOKI2_INTEGRATION_BOUNDARY.md` | Import narrow contracts and measured ideas, not SATOKI2 phase directories or unproven uplift claims. |
| Opt-in shared CTF lane | `tools/ctf_lane.py` and `docs/DUAL_CTF_LANE.md` | CTF candidates stay separate from bug-bounty Findings; shared controllers cannot promote their own claims. |

## Branch consolidation checkpoint

- PR #1 added the adversarial research engine and is merged.
- PR #4 consolidated the complete stacked history of PR #2 and PR #3 into `main`; those PRs must not be integrated again.
- PR #5 merged the separately reviewed `research-engagements` history and this rule/source-of-truth layer into `main`. Its claims remain local technical candidates unless a record explicitly identifies independent platform acceptance or payment.

## Maintenance rule

Change information at its owner, then update derived documentation and regenerate bridges. Do not maintain long-form rules, skills, or finding status independently in multiple worktrees.
