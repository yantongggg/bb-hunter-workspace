# MTC 2026 capability audit

Audit date: 2026-11-06. Candidate base: `origin/main` at `37bf955`.

Status meanings: VERIFIED requires an actual execution artifact; PARTIAL means a
bounded path works but the full capability is not demonstrated; UNSUPPORTED means
no implementation was found; BLOCKED means an attempted execution could not
proceed; UNKNOWN means evidence was insufficient.

| Capability | Status | Evidence | Gap | Priority |
| --- | --- | --- | --- | --- |
| Existing regression baseline | VERIFIED | Disposable remote clone, Python 3.11: 188 tests passed, 6 skipped, 32 seconds | Must rerun on frozen candidate | P0 |
| File-derived research dashboard | VERIFIED | `tools/bbintel/dashboard.py` and `bbctl status` read target state from disk | No candidate/reviewer/retest readiness view before this branch | P0 |
| DeepSeek finding review | PARTIAL | Existing committed implementation on `feature/creative-evidence-routing`; Command Center has a receipt reader | Not on main; current real ping is BLOCKED by locked Keychain | P0 |
| Claude independent review | BLOCKED | Claude CLI is installed; `--version`, `auth status`, and a harmless prompt each timed out at 30 seconds | No usable provider invocation or receipt | P0 |
| Immutable multi-model candidate | UNSUPPORTED | No validation manifest or candidate-bound receipt contract on main | Needed before any independent evaluation | P0 |
| Reviewer-independent retest proof | UNSUPPORTED | No isolated clone runner or raw-log binding on main | Model prose could not prove test execution | P0 |
| Testing Competition Mode | UNSUPPORTED | Main has BB/CTF flows but no QA competition artifact lifecycle | Six core scoring categories and deadline control missing | P0 |
| General Web/API research loop | PARTIAL | Existing unit/integration suite and local shop fixtures pass | Generalisation is not proven by architecture or unit tests | P0 |
| crAPI compatibility | BLOCKED | External frozen artifact `external-labs/crapi-pr2-validation-artifacts/compatibility-run.json` records zero experiments | Assumes top-level `data[]` objects containing `id` and `owner_id` | P0 |
| Two-identity A/B validation | PARTIAL | Existing case runner, `ab_compare.py`, verified-execution tests | Needs an unfamiliar application run with owned identities | P1 |
| Flexible response/resource modelling | PARTIAL | Current generalized research code supports multiple observed shapes | crAPI evidence contradicts broad compatibility | P0 |
| Browser-driven discovery | UNKNOWN | Surface ingestion and workflow discovery exist | No verified end-to-end browser exploration result on an unfamiliar application | P1 |
| Evidence mutation detection | VERIFIED | Existing integrity and verified-execution regression tests | Must also bind reviewer receipts and candidate manifest | P0 |
| Non-functional testing | UNSUPPORTED | Existing runner records duration and bounded bytes only | Accessibility, usability, compatibility and responsive testing are absent | P1 |
| Resource accounting | PARTIAL | Several execution paths record latency/tokens | No unified reviewer failure/cost dashboard before this branch | P1 |

## Root cause of the recorded crAPI failure

The compatibility run did not fail because a hypothesis was disproved. It never
reached an experiment. Both deterministic and Codex paths received two HTTP
observations but found zero owned resources because the bootstrap logic expected
top-level `data[]` items with `id` and `owner_id`. The Codex path recorded zero
model invocations and ended `blocked`. Therefore this artifact proves a response-
shape/bootstrap incompatibility only; it does not measure autonomous finding
quality.

## Dashboard audit

There are two distinct dashboards:

1. Canonical `tools/bbintel/dashboard.py`, exposed by `bbctl status`, derives
   metrics from repository files.
2. `/Users/claw/bb/bb-research-command-center` is a separate presentation repo.
   Its local dirty changes already read DeepSeek receipts and hash-linked Codex
   dispositions, but it is not the research source of truth.

This branch extends the canonical file-derived dashboard with a Validation
Center. It deliberately does not modify the separate dirty presentation repo.

## Minimum implementation selected

- Candidate/fixture/evidence SHA-256 manifest with hidden-ground-truth rejection.
- Separate DeepSeek and Claude receipts plus provider availability records.
- Claude-selected, host-executed retests in a disposable candidate clone.
- Deterministic NO-GO acceptance gates and stale-receipt invalidation.
- Canonical Validation Center projection in `bbctl status`.
- Isolated Software Testing Competition Mode for planning, design, execution,
  defects, non-functional observations, summary and deadline behavior.

This does not claim general autonomous black-box readiness. crAPI, OrangeHRM,
an unfamiliar cross-application fixture and a full 180-minute simulation still
require successful bounded runs before GO.

