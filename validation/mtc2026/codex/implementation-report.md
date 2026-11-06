# Codex implementation report

Candidate implementation commit: `e2e2f910c95d29cab4a5f76aa97e518374578a02`.

## Implemented

- Candidate/fixture/evidence freezing with SHA-256 and hidden-ground-truth path rejection.
- Separate DeepSeek and Claude provider adapters and receipt contracts.
- Stale-review invalidation when the candidate commit or manifest changes.
- Claude risk-based test selection followed by a host-controlled isolated-clone retest.
- Raw test logs, invocation metadata, model IDs, tokens, latency and cost fields.
- Deterministic disagreement and acceptance gates; no merge or deployment action.
- Canonical Validation Center in `bbctl status`.
- Deadline-aware Software Testing Competition Mode with all six core artifact categories.
- Minified JavaScript service-prefix and route-constant resolution, validated on
  the saved public crAPI bundle that originally produced zero endpoints.

## Actual tests

The remote-main baseline and candidate were each tested in a disposable clone
using Python 3.11. Main passed 188 tests with 6 skipped. The current candidate
passed 230 tests with 6 skipped. Raw logs and their hashes are recorded in
`test-results.json`.

The corrected mapper extracted 41 service-prefixed route hypotheses from the
same public bundle where the prior implementation extracted zero. These remain
hypotheses until observed on an authorised host.

## Independent-provider status

- DeepSeek real API: BLOCKED before inference because the macOS login Keychain
  was unavailable to the execution session.
- Claude real CLI: BLOCKED because version, auth-status and harmless prompt
  checks each exceeded a 30-second bound.

No DeepSeek evaluation receipt or Claude review receipt exists. Transport-level
tests with deterministic fake responses validate integration behavior only.

## Rehearsal-driven follow-up

The literal 180-minute Mattermost rehearsal exposed a false-positive correction
that required manual structured-record editing, a missing run-close command,
ambiguous resource zeros and an omitted INCONCLUSIVE summary count. Candidate
`0741b9282cc7916757749af2612c6049e757c224` converts those observations into
primary-evidence review, audited reclassification, hash-bound finalization,
external-root CLI support and explicit outcome/resource states.

The candidate passed 23 focused tests and 222 full-suite tests with 6 skips in a
disposable clone. See `rehearsal-improvements-test-results.json`. This is builder
evidence only and does not change the independent-provider status above.

## Planning-integrity follow-up

The browser-driven Nextcloud drill exposed a process failure: execution started
without a contemporaneously frozen plan. Candidate
`d524b7f670ede07ebfaf0e58c2663c7780dad4e6` requires complete planning and design
before the first execution, freezes canonical hashes before the execution event,
rejects plan/design replacement, and revalidates the hashes on later executions
and finalization. Status and rendered reports expose a pending, frozen or
tampered baseline.

The planning-integrity candidate passed 36 focused tests and 227 full-suite tests with 6 skips in a
disposable Python 3.11 clone. Raw output and hashes are recorded in
`planning-freeze-test-results.json`. This remains builder evidence; it neither
substitutes for independent review nor changes reviewer availability.

## Clean-run completion follow-up

The fresh TodoMVC planning-first rehearsal recorded plan and design before any
browser execution, then automatically froze both hashes before the first of four
verified tests. It exposed a separate scorecard defect: a run with no failing
case could not reach six-category readiness because the implementation required
a reproduced defect. That behavior encouraged manufactured bug reports and made
a genuinely clean run impossible to finalize.

Candidate `1d8776a0a9bbab21408bc4c30ec59096aa5d7cde` allows a verified run with no
`FAIL` outcome to pass execution/reporting readiness, while retaining
`INCONCLUSIVE` whenever any failed case lacks a reproduced defect. The unchanged
TodoMVC run then reported 6/6 readiness. The candidate passed 38 focused tests
and 229 full-suite tests with 6 skips in a disposable Python 3.11.15 clone.

## Acceptance-report integrity follow-up

The evidence audit found that `acceptance.json` had been regenerated for the
current candidate while the checked-in Markdown report still named an older
candidate, test count and Claude timeout. Candidate
`e2e2f910c95d29cab4a5f76aa97e518374578a02` makes `acceptance()` regenerate both
artifacts from the same Validation Center projection. A new integration test
starts with a deliberately stale report and verifies current commit, digest,
test count and provider reasons replace it. The candidate passed 39 focused
tests and 230 full-suite tests with 6 skips in a disposable clone.

## Readiness

NO-GO for multi-model acceptance. Regression gates, the unfamiliar-application 180-minute rehearsal and a fresh planning-first rehearsal are
available, but both required independent reviewers remain unavailable. The
rehearsal also left Safari and real assistive-technology coverage unresolved.
