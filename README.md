# BB Hunter Workspace

Private, version-controlled **Codex Bug Bounty Research Workspace**. Organize everything by **platform → target → timestamped run**.

## Directory structure

```text
.agents/skills/                     9 Codex specialist SKILL.md files
platforms/
  bugcrowd/<target>/
  yeswehack/<target>/
  hackerone/<target>/
    target.json                     Base URL, program reference
    README.md                       Surface, hypotheses and progress
    cases/*.json                    Reusable request and assertion definitions
    runs/<timestamp>/
      command.sh                    Rerun the case set
      results.jsonl                 Sanitized status, hashes, verdict
      summary.md                    Human-readable test summary
    reports/                        Sanitized proof and reports
    evidence/                       Redacted notes only
templates/target/                  New-target scaffolding
templates/case-library/            10 API and business-logic cases
tools/new_target.py                Create target folder
tools/run_cases.py                 Dry-run and sequential HTTPS replay
tools/compare_runs.py              Compare historic results
scripts/save.sh                    Commit and push local changes
docs/                              Workflow and case specification
```

## Get started

```bash
git clone https://github.com/yantongggg/bb-hunter-workspace.git
cd bb-hunter-workspace
python3 tools/new_target.py --platform hackerone --target example-bank
python3 tools/run_cases.py --platform hackerone --target example-bank
```

The final command is a **DRY RUN**. It does not send HTTP requests. Before execution set an authorized HTTPS host in target.json, edit the test cases and load local test variables.

```bash
export BB_TEST_TOKEN='local-test-token'
python3 tools/run_cases.py --platform hackerone --target example-bank --execute
```

Every execution writes a new timestamped run with command.sh, results.jsonl and summary.md. Historic runs are preserved.

```bash
python3 tools/compare_runs.py path/to/old/results.jsonl path/to/new/results.jsonl
./scripts/save.sh "test: save authz findings and rerun"
```

## Codex Skills

Open the repository in Codex. The nine project-local Skills live under .agents/skills/. Start with **$bb-hunter** or call **$business-logic-hunter**, **$api-authz-hunter**, **$api-auth-session**, **$api-input-contract**, **$race-state-hunter**, **$graphql-api-hunter**, **$api-surface-mapper** or **$bb-proof-reporter**.

The yeswehack/superbank example has **no real test runs** and all endpoint paths are templates; program scope and permitted test conditions are determined by the program.

Never commit secrets, cookies, access tokens, raw requests/responses, customer or banking data even to a private repository. See [Workflow](docs/WORKFLOW.md) and [Case format](docs/CASE_FORMAT.md).

## CTF solving and ScopeWeaver (ARTEX)

- **$ctf-solver** works through web / pwn / reverse / crypto / forensics CTF challenges, saves runnable solvers under ctf/<event>/<challenge>/, and distinguishes verified flags from hypotheses.
- **$scopeweaver-operator** connects to an independently running ScopeWeaver/ARTEX pentest service through the upstream Codex MCP adapter. It can inspect tasks, coverage and findings; scheduling requires separate opt-in.
- See [ScopeWeaver + Codex setup](integrations/scopeweaver/README.md) for the pinned-source bootstrap, Docker prerequisites, credentials and MCP configuration.
- See [CTF workspace](ctf/README.md) for challenge run layout.

ScopeWeaver is **not** bundled or running just because these repo Skills exist. Keep the autonomous service and its model credentials local and separate from your saved research.
