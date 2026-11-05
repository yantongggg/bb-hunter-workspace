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

Focused collaboration tests on the development clone: 22 passed. The final disposable
full suite under the CI-declared Python 3.11 runtime passed 211 tests with 6 environment
skips and no failures. Three pre-existing planner tests initially failed on GitHub because
they implicitly depended on the developer host's Codex CLI. Commit
`9aed5e5e4c9eb9b7f92094e74f925bd5c9991b94` made that dependency explicit in the tests
and added a negative check that production construction still fails closed when the CLI
is absent. The preserved first full-suite attempt under the host's Python 3.9 ran 183
tests and failed only because the existing `test_skill_harness` imports the Python
3.11 standard-library module `tomllib`; this is classified as runtime mismatch, not a
security result. The first focused test attempt without the declared `jsonschema`
dependency was likewise preserved as environment setup evidence.

The bounded localhost deterministic loop used 6 requests and no model calls. It reached
2 fixture-confirmed findings. The partnership FB is correctly `INCONCLUSIVE` because
that fixture contract is not the generalized loop's independent validation contract.
No credential marker or raw response body was included in the transported evidence.

## Real private-GitHub exchange evidence

The exchange branch is `research-partnership-exchange`. The first outbound FB/RQ
(`2537a5f1d87ef7cf0cacf39ed3702869fb840877` and
`07839f3567d3ca981074d9b39c0fa4a8c853dd44`) passed sender-side read-back but referenced
a temporary local artifact path. They are preserved as failed delivery evidence and the
consumer rejects them with `evidence_unavailable`; they were not rewritten.

Consumer-verifiable evidence transport was then added on the development branch. Because
the already-created exchange branch lacked that protocol, it received one explicit
pre-acceptance protocol merge,
`7d8abacf0f2c0ff23b86375330de1a1729bdb6c6`. Its append-only policy job failed as
expected because it changed protocol code, demonstrating that the application policy
detected the exception. This was a bootstrap exception, not an accepted research message.

The corrected additive records are:

| Record | Commit | Integrity/result |
| --- | --- | --- |
| `EV-RUN-62559B393C71480F9A5B97A5CE466F52.v1` | `cd26ac462b901a286ea7a06f83cf861b60fe3151` | file SHA-256 `ebe4345cde64297c1d51cd2b5562c1a253df590455850a775cddd1e010c22873`; policy passed |
| FB v2 | `4692d45c4cc7799a616b2b46f151b9342f64c499` | record SHA-256 `73689763ec32adbff277e9d808bb0b0c545ccbcfd11892284dc3fac717a682ab`; `INCONCLUSIVE`; policy passed |
| RQ v2 | `596235813fed25c2a3d2ad9465ce650745170d4a` | record SHA-256 `d821ae8c4d65c5d0f8cd11955581038a9e1e83923921dbf3b58df41f70f212bb`; public research only and execution not authorized; policy passed |

The three successful GitHub Actions runs are `41970490854`, `41970497722`, and
`41970505581`. A read-only xixi-role outbox independently fetched the remote head,
verified FB v2, RQ v2, and the evidence hash, and rejected both v1 records. This proves
BB Hunter outbound delivery and consumer read-back. It does **not** prove bidirectional
autonomous collaboration: no genuine xixi-authored RC or ACK exists yet. No ACK was
fabricated.

GitHub identity and repository privacy were verified before writing. The repository
Rulesets API and branch-protection API returned HTTP 403 because those controls are
unavailable for this private repository on the current plan. Commit author email is
also self-declared metadata, not GitHub authentication. Application path policy is
therefore not equivalent to server-enforced least privilege; Production Activation
remains NO-GO.

## Current verdicts

| Gate | Verdict | Reason |
| --- | --- | --- |
| Protocol Engineering | GO | focused tests and a clean disposable 211-test regression pass |
| Git Transport | PARTIAL GO | BB Hunter outbound delivery, remote read-back, immutable correction and consumer verification pass; genuine xixi-to-BB-Hunter return is pending |
| xixi Autonomous Collaboration | WAITING / NO-GO | no genuine xixi RC/ACK/follow-up in this run; simulation is not accepted |
| Production Activation | NO-GO | xixi cycle and GitHub permission enforcement incomplete |
| Research Uplift | INCONCLUSIVE | no real reviewed xixi RC exists, so a matched withheld comparison would be invalid |
