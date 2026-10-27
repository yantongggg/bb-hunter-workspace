# Architecture audit (evidence-backed)

Audit date: 2026-10-27. Inspected the repository, git history, uncommitted Grok/Codex work, unit tests, skills, tools, and live target folders.

## What is implemented and functional

| Component | Evidence |
|---|---|
| Per-platform target layout | `platforms/bugcrowd/{klaviyo-og,bitso-mbb-og,onchain-cc,launchdarkly-mbb-og}`, `yeswehack/superbank` |
| HTTPS case runner | `tools/run_cases.py` + `tests/test_libbb.py` (14 tests passing before this upgrade) |
| Shared HTTP helpers | `tools/libbb.py` — relative paths, no raw bodies, actor tokens from env |
| A/B compare and race | `tools/ab_compare.py`, `tools/race_run.py` (uncommitted Grok/Codex work, now on this branch) |
| JS/HAR/OpenAPI ingest | `tools/ingest_surface.py` + ingest unit tests |
| Case library | `templates/case-library/` (AUTH, AUTHZ, BL, RACE, GRAPHQL, SSRF) |
| Operator skills | `.agents/skills/*` including coordinator, specialists, false-positive validator |
| Hunting method catalog | `docs/HUNTING_PLAYBOOK.md` |
| Real research notes | Klaviyo README with observed statuses, disproved leads, next pivots |
| Target-specific helpers | `tools/klaviyo_owned_*.py` |
| CTF + ScopeWeaver docs | `ctf/`, `integrations/scopeweaver/` (service not assumed running) |

Existing tests after the pre-upgrade snapshot: `python3 -m unittest discover -s tests -v` → 14 OK.

## Documented but not previously implemented as code

- Ranked hypothesis engine (README tables only)
- Adversarial self-review (skill text in `$false-positive-validator`)
- Exploit-chain tracking
- Four-layer knowledge base
- Program policy snapshots with update detection
- Resumable research sessions
- Dashboard metrics
- Research memory/retrieval
- Confirmation gate (agents could mark “confirmed” in prose)
- Lab benchmark

## Broken, incomplete, or disconnected

| Issue | Evidence |
|---|---|
| Hypothesis state lived in Markdown | `platforms/bugcrowd/klaviyo-og/README.md` tables are not queryable |
| `target.json` actors missing on older targets | Klaviyo `target.json` has no `actors` map; newer template does |
| LaunchDarkly target was untracked | Present on disk, not in `origin/main` |
| Superbank is a template | `platforms/yeswehack/superbank` — no real runs |
| Scope is a URL plus notes | No `scope.json`, no host check before execute |
| No dashboard | Status had to be inferred by reading READMEs |
| Confirmation was social | Nothing stopped an agent from calling HTTP 200 a finding except skill text |
| Grok/Codex upgrades were uncommitted on `main` | `git status` showed modified skills/tools plus untracked libbb/tests/playbook |

## Capability matrix (before → after this branch)

| Capability | Before | After |
|---|---|---|
| Case replay | Yes | Preserved |
| Target model | README prose | `research/model.json` + `bbctl model build` |
| Hypothesis expansion | Manual table | Engine + KB techniques |
| Self-review | Skill checklist | `bbctl hypotheses challenge` + review JSON |
| Confirmation | Prose | Evidence gate; model plausibility cannot confirm |
| Chains | Skill mention | `hypothetical \| partially_validated \| reproduced` |
| Knowledge | Playbook + skills | Four layers + retrieval flags |
| Scope / RoE | Notes in README | `scope.json`, fetch/record/check |
| Sessions | Resume by reading README | `bbctl session start\|resume\|advance` |
| Dashboard | None | `bbctl status` from files |
| Reasoning effort | Unspecified / vendor-specific risk | `bbctl reason --task` profiles |
| Lab evaluation | None | `shop-lab` + `bbctl evaluate` |
| Advanced HTTP desync/cache | Playbook mention | Unverified techniques in KB, not fake skills |

## Preserve / improve / replace

- **Preserve:** all runners, Klaviyo/Bitso/Onchain/LaunchDarkly data, case library, existing skills, CTF/ScopeWeaver integration, Grok/Codex uncommitted upgrades.
- **Improve:** coordinator skill, false-positive validator, target template, `run_cases` platform list, lab-aware base URL check.
- **Add:** `tools/bbintel/`, `tools/bbctl.py`, knowledge tree, adversarial/knowledge/source skills.
- **Do not replace:** `libbb.py` HTTP core, historical `runs/`, reports, or README narratives.

## Highest-impact gaps this upgrade addresses

1. Hypotheses and confirmation were not machine-enforced.
2. Knowledge retrieval did not exist; historical notes could be mistaken for truth.
3. No resumable session or real dashboard.
4. No reproducible evaluation harness.
5. Reasoning depth was unspecified and could have been hardcoded per vendor.
