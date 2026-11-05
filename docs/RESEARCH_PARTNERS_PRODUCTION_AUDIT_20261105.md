# Research Partners production integration audit — 2026-11-05

## Dependency checkpoint

| Dependency | Exact SHA | Decision |
| --- | --- | --- |
| latest `main` | `37bf955cf717d77f0532bf4804e7eea0dc0e2b68` | integration base |
| PR #7 Hard Applicability Gate | `50db11ddf67295272f5d53bdbda5a6eff006f008` | audited; not imported |
| PR #8 Soft Routing | `7fa0117e05014fdb9cd324b7d0f51e9524e0f3aa` | audited for conflict; remains Draft and not enabled |
| PR #9 Research Partners | `cf407fd446e1c8ccf98305faeed9ecfff2d01e94` | selective extraction only |

PR #9 is based on PR #7, not `main`. The extracted provenance commits are
`a26f5da673f0847bf97eedba37de27137ba5c28a`,
`edc8d0fd7626d34365146fc4cafa3c97a177236f`,
`934bc1123c584d2749c3202483588487ca81c41f`,
`8e1c3b3000e7c876dbd6f73f54309402aa949e8a`, and
`2b8d700e19a1697a371f80cc1bc39c0f5c950d7d`.

Old simulated xixi artifacts and benchmark bundles were not imported. A hidden dynamic
import of PR #7's `applicability.shortlist` was detected and removed. RC remains
creative planner context with USE/SKIP/DEFER disposition; it does not suppress novel
hypotheses.

## Implementation evidence

- Strict RC/FB/RQ plus REVIEW/ACK contracts.
- Immutable ID+version records and hash-bound review/acknowledgment.
- Self-review rejection and recursive FB/RQ evidence verification.
- Git push, fetch, immutable conflict detection, additive-race retry and remote read-back.
- BB Hunter sync imports only approved candidates whose review matches exact content.
- Credential-like content rejection before Git writes.
- Additive commit-range policy restricting xixi, BB Hunter and reviewer paths.
- No target execution or finding-confirmation authority in transport.
- No agent framework or scheduler added.

Focused tests on the development clone: 22 passed. The disposable full suite under
the CI-declared Python 3.11 runtime passed 210 tests with 6 environment skips and no
failures. The preserved first full-suite attempt under the host's Python 3.9 ran 183
tests and failed only because the existing `test_skill_harness` imports the Python
3.11 standard-library module `tomllib`; this is classified as runtime mismatch, not a
security result. The first focused test attempt without the declared `jsonschema`
dependency was likewise preserved as environment setup evidence.

The bounded localhost deterministic loop used 6 requests and no model calls. It
reached 2 fixture-confirmed findings and produced a sanitized FB plus RQ. The FB is
correctly `INCONCLUSIVE` at the partnership layer because that investigator's fixture
confirmation is not the generalized loop's independent validation contract. Real
GitHub delivery and scientific uplift remain separate steps.

GitHub identity and repository privacy were verified before writing. The repository
Rulesets API returned HTTP 403 because rulesets are unavailable for this private
repository on the current plan. Application path policy is therefore not equivalent
to GitHub-enforced least privilege; Production Activation remains NO-GO.

## Current verdicts

| Gate | Verdict | Reason |
| --- | --- | --- |
| Protocol Engineering | provisional GO | focused contract and integrity tests pass |
| Git Transport | pending | real private-GitHub branch round trip not yet executed |
| xixi Autonomous Collaboration | NO-GO | no genuine xixi RC/ACK/follow-up in this run |
| Production Activation | NO-GO | xixi cycle and GitHub permission enforcement incomplete |
| Research Uplift | INCONCLUSIVE | no matched withheld comparison completed |
