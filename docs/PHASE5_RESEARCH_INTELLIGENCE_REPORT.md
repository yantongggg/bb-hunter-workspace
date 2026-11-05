# Phase 5 — Research Intelligence & Live Observatory report

Date: 2026-11-05  
Scope: authorized localhost fixtures and read-only repository metadata only

## Outcome

Analytics identity, metric provenance and localhost observability are engineering GO for
review. Autonomous discovery uplift is NO-GO. The valid matched Phase 5.2 run found no
root and selected no decisive authoritative-state experiment in either arm.

## Analytics integrity

The two v1 collisions were RC/REVIEW records sharing the same source identity. Exported
`record_id` now contains the activity kind while immutable `source.id`, path and SHA-256
remain unchanged. The regenerated export has 133 records and 133 unique record IDs.

The versioned metrics operand contract records value, numerator, denominator, cohort,
period, definition, source record references and an unavailable reason. It retains the
legacy scalars for compatibility and keeps historical RC adoption `3/4` separate from
the frozen Phase 4 adoption `1/2`. The legacy useful-experiment rate is not repeated as a
supported value because its source summary lacks operands.

## Bottleneck diagnosis

The investigation found three independent layers:

1. Surface Catalog accepted only a short route-prefix list including `/v1`–`/v3`.
   Previously unseen `/v8` and `/service` APIs disappeared before planning. Generic
   numeric-version and service/gateway/backend support now has regression coverage.
2. Synthetic benchmark credentials overlapped a target slug. The credential isolation
   gate correctly failed closed. Credentials are now opaque, non-overlapping, and a
   no-model preflight proves they never enter persisted state.
3. In the valid run, Observation Graph did not recognize `parcelKey` or `caseNonce` as
   opaque resource references. Both planners therefore received collections with no
   usable handles and either stopped or guessed invalid literals. `Key`/`Nonce` support
   was added after the frozen run with a secret-negative regression, but was not rerun
   against the same hidden fixtures and is not claimed as benchmark uplift.

These results show the failure was not solely a model-ranking problem. Observability and
resource binding prevented the information-gain frontier from receiving valid choices.

## Preserved benchmark history

- Phase 5.0 SHA-256 `233957d511b7552e73a9ce71089643c2d9681a7d5d9d9b12386ae0a15ea069ac`:
  eight pre-model surface-catalog failures. Engineering NO-GO, not security outcomes.
- Phase 5.1 SHA-256 `267d9706b6086e7748d9628f73b7c3a35f3271ef764382a17f1b74818d5a3774`:
  eight credential-isolation persistence failures. Engineering NO-GO, not model outcomes.
- Phase 5.2 SHA-256 `e7b81df61b734ff2d82e7b444d4b5b989ae8c70991243542ede1d0ad75e19317`:
  valid matched run with fresh seed `27731`, no retries, four fixtures and two route
  structures.

## Valid Phase 5.2 comparison

| Metric | A frozen planner | B evidence-gap planner |
| --- | ---: | ---: |
| Fixtures | 4 | 4 |
| Validated roots / ground-truth roots | 0 / 2 | 0 / 2 |
| Missed roots | 2 | 2 |
| False confirmations | 0 | 0 |
| Decisive experiments | 0 | 0 |
| Invalid experiments | 0 | 0 |
| Requests | 24 | 23 |
| Model calls | 10 | 10 |
| Input tokens | 218,313 | 167,158 |
| Output tokens | 12,133 | 11,096 |
| Runtime | 262.904 s | 233.687 s |
| Provider failures | 0 | 0 |
| Runtime interruptions | 0 | 0 |
| Cleanup complete | yes | yes |

B used fewer tokens and slightly less time, but this is not useful efficiency because it
did not select a decisive experiment or recover a root. Routing and discovery uplift are
both NO-GO under the predeclared criteria.

## Live observatory

The Dashboard obtains fresh exports from a loopback-only service, polls at 60 seconds,
and reports each upstream independently as `LIVE_FRESH`, `STALE`, `DISCONNECTED`, or
`UNKNOWN`. A verified local integration returned:

- BB Hunter: `LIVE_FRESH`, 131 records before Phase 5 summary regeneration;
- Research Partners: `LIVE_FRESH`, 13 records;
- DeepSeek structured coverage: fresh source scan, zero records at this clean head;
- SATOKI2 CTF adapter: `UNKNOWN` because no structured adapter file was configured.

The current regenerated export contains 133 records after adding two source-linked Phase
5 arm aggregates. The endpoint response contained no local root, test credential, raw
flag, exploit body or private evidence. The static production bundle contains no
snapshot. No scheduler, research task, exchange write or production automation was
enabled.

## Decisions

- Analytics record identity: GO for review.
- Metrics provenance contract: GO for review.
- Read-only continuous observatory: GO for localhost/private-service review.
- Surface/resource observability fixes: engineering GO, autonomous effect unproven.
- Hypothesis-routing improvement: NO-GO.
- Autonomous discovery improvement: NO-GO.
- Production automation: NO-GO.

The next independent evaluation must use new workflows and identifier vocabulary after
the resource-binding fix. Reusing these fixture answers would not be acceptable evidence
of generalization.

## Regression validation

- Focused BB Hunter regressions: 13 passed.
- Disposable-clone suite excluding the environment-incompatible skill harness: 150
  passed with no failure marker.
- The full Python 3.9 collection has one pre-existing collection error:
  `test_skill_harness.py` imports Python 3.11's `tomllib`. Repository CI is explicitly
  Python 3.11; this local result is not reported as a green full suite.
- The repository's Python 3.11 disposable-clone workflow subsequently passed the full
  229-test suite with seven environment-dependent skips at run `42004530262`.
- Dashboard: 9 tests passed against the real 133-record export, typecheck passed and the
  production build passed.
- Production bundle privacy scan found no local root, synthetic credential, flag prefix
  or bearer material.
