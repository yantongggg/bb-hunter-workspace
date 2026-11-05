# Codex implementation report

Candidate implementation commit: `a7e19ec41c0b7ca9945627beecd4b2758e31f78a`.

## Implemented

- Candidate/fixture/evidence freezing with SHA-256 and hidden-ground-truth path rejection.
- Separate DeepSeek and Claude provider adapters and receipt contracts.
- Stale-review invalidation when the candidate commit or manifest changes.
- Claude risk-based test selection followed by a host-controlled isolated-clone retest.
- Raw test logs, invocation metadata, model IDs, tokens, latency and cost fields.
- Deterministic disagreement and acceptance gates; no merge or deployment action.
- Canonical Validation Center in `bbctl status`.
- Deadline-aware Software Testing Competition Mode with all six core artifact categories.

## Actual tests

The remote-main baseline and candidate were each tested in a disposable clone
using Python 3.11. Main passed 188 tests with 6 skipped. The candidate passed
205 tests with 6 skipped. Raw logs and their hashes are recorded in
`test-results.json`.

## Independent-provider status

- DeepSeek real API: BLOCKED before inference because the macOS login Keychain
  was unavailable to the execution session.
- Claude real CLI: BLOCKED because version, auth-status and harmless prompt
  checks each exceeded a 30-second bound.

No DeepSeek evaluation receipt or Claude review receipt exists. Transport-level
tests with deterministic fake responses validate integration behavior only.

## Readiness

NO-GO. Regression gates pass, but both independent reviewers and the required
unfamiliar-application competition evidence remain unavailable.

