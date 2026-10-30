# BB Hunter Workspace

Private, version-controlled **bug bounty research workspace**. Organize everything by **platform → target → timestamped run**. Built so an agent and a human can hunt the way paid researchers actually hunt: product first, object/role matrix, one-delta experiments, persisted-state proof.

Method catalog: [docs/HUNTING_PLAYBOOK.md](docs/HUNTING_PLAYBOOK.md).

## Directory structure

```text
.agents/skills/                     Coordinator + specialist SKILL.md files
knowledge/                          Four-layer KB (sources, verified, techniques)
platforms/
  bugcrowd/<target>/
  yeswehack/<target>/
  hackerone/<target>/
  lab/shop-lab/                     Intentionally vulnerable evaluation API
    target.json                     Base URL, actor env names, program URL
    README.md                       Surface, hypotheses and progress
    cases/*.json                    Reusable request and assertion definitions
    runs/<timestamp>/               command.sh, results.jsonl, summary.md
    reports/                        Sanitized proof
    evidence/                       Redacted notes only
    research/                       Model, hypotheses, evidence, sessions, scope
templates/target/                   New-target scaffolding
templates/case-library/             API, authz, logic, race, GraphQL, SSRF cases
tools/libbb.py                      Shared HTTPS helpers (no raw bodies)
tools/bbctl.py                      Research intelligence CLI
tools/bbintel/                      Modeling, hypotheses, KB, sessions, lab
tools/lab_server.py                 Local shop-lab (127.0.0.1 only)
tools/new_target.py                 Create target folder
tools/run_cases.py                  Dry-run and sequential HTTPS replay
tools/ab_compare.py                 Same case as token A vs token B
tools/race_run.py                   Bounded concurrent replay
tools/ingest_surface.py             Local JS / HAR / OpenAPI path extract
tools/compare_runs.py               Compare historic results.jsonl
scripts/save.sh                     Commit and push local changes
docs/                               Playbook, workflow, case spec, engine, audit
```

## Get started

```bash
python3 tools/new_target.py --platform hackerone --target example-bank
python3 tools/run_cases.py --platform hackerone --target example-bank
```

The last command is a **DRY RUN**. It does not send HTTP. Set an authorized HTTPS host in `target.json`, edit cases, load local env vars, then:

```bash
export BB_TOKEN_A='local-test-token-a'
export BB_TOKEN_B='local-test-token-b'
python3 tools/run_cases.py --platform hackerone --target example-bank --execute
python3 tools/ab_compare.py --platform hackerone --target example-bank --case AUTHZ-001-own-profile.json --execute
```

Every execution writes a new timestamped run. Historic runs are preserved.

```bash
python3 tools/compare_runs.py path/to/old/results.jsonl path/to/new/results.jsonl
python3 -m unittest discover -s tests -v
python3 tools/bbctl.py status
python3 tools/bbctl.py evaluate
```

Do not push from this branch without explicit approval. `scripts/save.sh` commits **and** pushes.

## Skills

Open this repository in Codex, Claude Code, or Grok. `python3 tools/skill_discovery.py` links `.agents/skills` into `~/.grok/skills` and `[skills] paths` so Grok loads the hunters from any working directory. Start with **$bb-hunter**. Dispatch **$js-recon**, **$api-surface-mapper**, **$api-authz-hunter**, **$api-auth-session**, **$api-input-contract**, **$business-logic-hunter**, **$race-state-hunter**, **$graphql-api-hunter**, **$ssrf-callback-hunter**, **$adversarial-reasoner**, **$knowledge-curator**, **$source-assisted-hunter**. Validate with **$false-positive-validator** and `bbctl finding confirm`. Write with **$bb-proof-reporter**.

Reasoning depth: `python3 tools/bbctl.py reason --task <task>`. Do not hardcode vendor reasoning knobs.

Engine docs: [Research engine](docs/RESEARCH_ENGINE.md), [Architecture audit](docs/ARCHITECTURE_AUDIT.md), [Benchmark](docs/BENCHMARK.md).
Multi-step isolated-lab research: [Phase 3.2](docs/phase32-multistep-research.md).

The yeswehack/superbank example has **no real test runs** and all endpoint paths are templates.

Never commit secrets, cookies, access tokens, raw requests/responses, customer or banking data even to a private repository. See [Workflow](docs/WORKFLOW.md) and [Case format](docs/CASE_FORMAT.md).

## CTF solving and ScopeWeaver (ARTEX)

- **$ctf-solver** works through web / pwn / reverse / crypto / forensics CTF challenges under `ctf/<event>/<challenge>/`.
- **$scopeweaver-operator** talks to a separately running ScopeWeaver/ARTEX service. See [ScopeWeaver + Codex setup](integrations/scopeweaver/README.md).

ScopeWeaver is **not** running just because these Skills exist.
