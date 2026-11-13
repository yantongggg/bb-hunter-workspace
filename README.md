# BB Hunter Workspace

An opt-in independent CTF lane for a dual-solver private workspace is
documented in [`docs/DUAL_CTF_LANE.md`](docs/DUAL_CTF_LANE.md). It does not
change the default research engine or the planning-only SATOKI2 bridge.

BB Hunter is a private, evidence-first workspace for authorised Web and API bug
bounty research. It combines target and scope records, controlled A/B cases,
bounded model planning, deterministic comparators, resumable research state,
independent validation and sanitized reporting.

The project is designed around a simple rule: an HTTP status or model claim is
not a finding. Live-program candidates require scope authorization, linked run
evidence, controls, reproduction and independent semantic review.

## Current state

As of 2026-10-30 the main research engine supports:

- program scope and path authorization enforced again in the shared transport;
- actor-separated bearer or cookie contexts without exposing credentials to
  the model planner;
- surface ingestion from HTML, JavaScript, HAR and OpenAPI;
- deterministic and bounded model-driven experiment selection;
- authorization, business-logic and multi-step workflow research;
- one-delta A/B cases, negative/public controls and independent reproduction;
- a write-ahead workflow journal with conservative same-actor cleanup;
- evidence hashes whose later mutation revokes verification;
- local Web and binary fixtures plus saved, scrubbed benchmark artifacts.

The current benchmark does **not** establish live bounty discovery uplift. On
the recorded Phase 3 fixture, the deterministic comparator found two validated
root causes while the model run found none despite substantially higher token
and runtime cost. See [review findings](docs/REVIEW_AND_OPEN_ISSUES_20261030.md).

## Repository layout

```text
.agents/skills/              coordinator and specialist research skills
knowledge/                   sources, verified cases, techniques and failures
platforms/<platform>/<name>/ target, scope, cases, research and sanitized runs
templates/case-library/      reusable authorization and business-logic cases
tools/bbintel/               research engine, evidence, scope and workflow core
tools/bbctl.py               status, model, hypothesis, session and finding CLI
tools/run_cases.py           dry-run/execute case runner
tools/run_web_research.py    bounded generalized research entry point
artifacts/                   scrubbed benchmark outputs with recorded provenance
tests/                       deterministic safety and regression contracts
docs/                        workflow, architecture, benchmark and audit records
```

## Quick start

Create a target and inspect cases without sending HTTP:

```bash
python3 tools/new_target.py --platform hackerone --target example-bank
python3 tools/run_cases.py --platform hackerone --target example-bank
python3 tools/bbctl.py status
```

Before any live request:

1. record the official program policy in `research/scope.json`;
2. configure only self-owned test identities through environment variables;
3. review every case's baseline, one modification, expected invariant and
   negative control;
4. use `--execute` only for an explicitly authorized HTTPS origin.

Example:

```bash
export BB_TOKEN_A='owned-test-token-a'
export BB_TOKEN_B='owned-test-token-b'
python3 tools/run_cases.py \
  --platform hackerone --target example-bank --execute
```

Secrets, cookies, response bodies, private evidence and customer data must not
be committed, even to this private repository.

## Tests

Run the suite in a disposable clone outside the active worktree set:

```bash
python3 -m unittest discover -s tests -v
git diff --check
```

The current suite passes, but some benchmark tests write research state under
tracked fixture directories and can resolve the canonical checkout even when
invoked from a linked Git worktree. Until test isolation is fixed, do not run
the full suite from this worktree set or from a working copy containing
irreplaceable uncommitted research.

Useful local evaluations:

```bash
python3 tools/bbctl.py evaluate
python3 tools/eval_unseen_integrity.py --generation-only
python3 tools/eval_generalized_loop.py --help
python3 tools/eval_chain_research.py --help
```

Treat generated hypotheses as candidates. Recall without precision is not a
useful bounty outcome.

## Skills

Open the repository in Codex, Claude Code or Grok and start with `$bb-hunter`.
Specialists include API surface, authorization/session, input contracts,
business logic, races, GraphQL, SSRF, source-assisted review, adversarial
reasoning, knowledge curation and false-positive validation.

`$ctf-solver` and the ScopeWeaver integration are separate capabilities.
ScopeWeaver is not running merely because its operator Skill is installed.

## Software testing competition and independent validation

`bbctl competition` provides a deadline-aware artifact workflow for risk-based
test planning, black-box design, execution evidence, reproduced defects,
non-functional observations and a final test summary. It is separate from the
security finding-confirmation gate.

`bbctl validation` freezes a candidate commit, fixture and sanitized evidence,
then tracks independent DeepSeek evaluation, Claude review, isolated Claude-
selected retests, regressions and final readiness. Reviewer recommendations are
advisory and displayed separately from host-verified test outcomes. Missing or
unavailable reviewers block GO; no command merges or deploys the candidate.

See [competition mode](docs/SOFTWARE_TESTING_COMPETITION_MODE.md),
[multi-model validation](docs/MULTI_MODEL_VALIDATION.md), and the
[MTC 2026 capability audit](docs/MTC2026_CAPABILITY_AUDIT.md) and
[Software Testing Competition Mode](docs/SOFTWARE_TESTING_COMPETITION_MODE.md).

## Evidence and reporting boundary

- Lab findings may be machine-confirmed against fixture ground truth.
- Live-program findings remain candidates until independent semantic review.
- A response hash proves artifact consistency, not whether a resource was
  intended to be public or whether a program accepts the impact.
- Vendor acceptance or bounty payment must be recorded separately from local
  reproduction status.

Read [AGENTS.md](AGENTS.md), [workflow](docs/WORKFLOW.md),
[evidence integrity](docs/evidence-integrity.md), and
[research engine](docs/RESEARCH_ENGINE.md) before active testing. Repository
authority and host boundaries are recorded in [SOURCE_OF_TRUTH.md](SOURCE_OF_TRUTH.md).
The deliberately narrow SATOKI2 interoperability contract is documented in
[SATOKI2 integration boundary](docs/SATOKI2_INTEGRATION_BOUNDARY.md). The
default-off implementation and its current validation limits are documented in
[the SATOKI2 bridge integration guide](integrations/satoki2/README.md).

## Development priorities

1. Make all tests and evaluations hermetic and non-mutating by default.
2. Improve top-k precision and validated findings per request/hour rather than
   generating more hypotheses.
3. Add CI, automated secret scanning and a repository-wide licence.
4. Separate large benchmark artifacts from the core review diff and define a
   retention policy.
5. Reconcile the independent `research-engagements` branch through its own
   evidence and privacy review; it was not implicitly merged here.
