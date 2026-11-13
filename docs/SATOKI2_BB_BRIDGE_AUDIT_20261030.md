# SATOKI2 × BB Hunter bridge audit

Date: 2026-10-30
Decision: **Cross-repository Engineering GO for review / autonomous uplift NO-GO**

## Repository and branch isolation

| Repository | Verified base | Use |
| --- | --- | --- |
| yantongggg/bb-hunter-workspace | ee2f7f42c4c336b23dabbf0b45abfb45a0c07079 | New branch feature/satoki2-bb-research-bridge |
| saladbkp/satoki2 | 51007eb953cb91ce6ee23c7e44ca75f5d52d94e8 | Detached read-only audit checkout |

SATOKI2 changes are isolated on feature/bb-hunter-bridge, now at
483c71fa73c7e67072dc89711efd529e927c43cc. They are not merged into SATOKI2
main and share no source history with BB Hunter.

The canonical BB Hunter checkout contained unrelated uncommitted edits. It was
not modified. No Draft PR branch was merged, cherry-picked or used as a base.

## Reused interfaces

- SurfaceCatalog remains the endpoint/method/slot allowlist.
- AuthContextStore retains credentials and exposes only actor references.
- ExperimentExecutor reconstructs and authorizes requests.
- ObservationGraph exposes opaque handles rather than values.
- IndependentComparisonValidator runs controls and reproduction.
- BB Hunter scope and canonical confirmation gates remain authoritative.

## Incompatible assumptions

SATOKI2's current Planner expects an ARTEX exploration store, database-backed
goals/intents, provider, task filesystem and broad Planner tool assembly. BB
Hunter treats any model as an untrusted proposer and reconstructs every request.
Directly importing the Planner would either duplicate state ownership or expose
execution capabilities outside BB Hunter.

The bridge therefore uses a planning-only stdio boundary. It accepts one strict
proposal at a time and returns one sanitized result. No SATOKI2 source is copied.

## Recovery and persistence

The session checkpoints:

- exact repository pins;
- proposal digests and idempotent results;
- request and token counts;
- sanitized observations and proof gaps;
- cleanup obligations;
- no-progress state and stop reason.

The public session is paired with a chmod-0600 private Graph/executor checkpoint
and request write-ahead journal. Every request consumes budget and records its
intent before transport. State-changing entries are never automatically replayed
after a crash; ambiguous responses remain cleanup/reconciliation obligations.
Provider or process failures pause with a recoverable classification. Invalid
contracts, scope mismatches, unknown endpoints and missing cleanup handlers fail
closed. Raw response bodies and credential material are not checkpointed.

## Validation performed

The bridge-specific tests execute a local vulnerable fixture through the real
BB Hunter transport and independent comparison validator. The matched candidate
uses nine HTTP requests: two discovery requests, one selected experiment and six
independent control/reproduction requests. It remains pending canonical
confirmation.

This is engineering evidence only. The planner in that test is deterministic
and the fixture is visible in the repository.

A separate cross-repository smoke built the SATOKI2 adapter and exercised BB
Hunter → SATOKI2 executable → SATOKI2 provider abstraction → typed response.
The provider was a deterministic local process. It verified commit echo, token
usage handoff and credential-environment isolation, but made no real model call.

## Frozen benchmark status

At the time of this Phase 1 audit, the required A/B/C/D autonomous benchmark was
not run. A manifest was recorded at
[benchmark-manifest.v1.json](../integrations/satoki2/benchmark-manifest.v1.json),
but it is deliberately marked blocked_not_frozen: no fresh withheld twin set or
matched real-provider run exists. There are no
matched discovery, novelty, cost or latency results to report.

Do not replace this missing evidence with the deterministic bridge test, earlier
BB Hunter fixtures, SATOKI2 CTF results or PR #8/#9 benchmark artifacts.

Phase 2 subsequently ran a fresh real-model loopback comparison without
overwriting this historical status. See the
[Phase 2 report](../integrations/satoki2/phase2/REPORT_20261031.md).
