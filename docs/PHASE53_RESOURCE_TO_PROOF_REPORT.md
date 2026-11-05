# Phase 5.3 — Resource-to-Proof Reliability

Date: 2026-11-05 (Asia/Kuala_Lumpur)  
Development base: Draft PR #14 at `b53c39d8b8f7cb1b04f47e3d86c35c796ed0d4cc`  
Frozen implementation/evaluation commit: `7d555ec`  
Scope: authorized localhost fixtures only; no live targets, submission, merge, scheduler, dashboard, or default-Planner change.

## Outcome

The missing mechanical link is fixed and independently exercised: a nested response field that is not covered by the historical `Id/Key/Nonce` regex can now become a private opaque handle when a first-party catalog slot establishes how that value can be used. That handle reaches Planner context without its value, is selected by an actual model, is resolved by the executor only after scope/method/actor/slot validation, and can reach independent controls.

This is not autonomous discovery uplift. The frozen matched model evaluation found no validated root in either arm. The candidate used valid handles on the secure twin but stopped after its first collection request on the vulnerable twin because the token guard was exceeded by a single invocation. There were no retries.

## Stage 1 — End-to-end trace audit

The controlled trace uses the fresh route family `/gateway/archives/{archiveFingerprint}` and a nested response field named `fingerprint`. Neither identifier nor route came from the Phase 5.2 fixtures.

| Transition | Information present | Reaches next component | Deliberately lost/rejected | Executable or blocked because |
| --- | --- | --- | --- | --- |
| Surface Discovery | Collection GET, detail GET/PATCH, path slot `archiveFingerprint`, query slot `continuationCursor`, source provenance | Catalog allowlist and safe binding hints | Secret-named slots are rejected during normalization | Only same-origin, normalized, discovered routes survive |
| Response Shape Recognition | Nested object → edges collection → node object; cursor metadata | JSON pointers, bounded shapes, scalar types | Scalar values do not enter public facts | Bounded depth/item/fact limits pass |
| Resource Extraction | `fingerprint`, `continuationCursor`, `accessToken` | First two match catalog-derived path/query hints | `accessToken` value is never a handle or prompt value | Catalog evidence or conservative identifier shape is required |
| Handle Binding | Private scalar plus field, source pointer, actor association, catalog slot basis | Opaque `ref-*`, `binding_hints`, association metadata | Raw `AF-*`, cursor and credential values stay in the private graph vault | Field/slot match is exact or a substantial non-secret suffix |
| Planner Context | Opaque refs, actors, endpoints, slot names, attempted work, proof gaps | Evidence-gap opportunities and ordinary Planner context | Credential and resource scalar values are absent | Context serialization passes credential isolation |
| Experiment Proposal | Endpoint, GET, actor B, path binding `archiveFingerprint → ref-*` | Executor intention | Literal target values and unknown refs are unavailable | Proposal uses a discovered endpoint/method/actor/slot/ref |
| Executor Validation | Scoped base, catalog row, private resolved value, actor and method | One concrete encoded localhost path | Unknown slots, foreign writes, repeats and out-of-scope paths fail closed | Authorized read is catalog- and scope-bound |
| Observation | Status, response hash, bounded non-secret shape/facts, new handles | Candidate evidence and research memory | HTTP 200 is not treated as proof | It remains an observation until controls run |
| Independent Proof | Owner baseline/repeat, actor delta, reader counterpart, anonymous control, separate reproduction, non-status effect paths | `pending_canonical_confirmation` with root-cause key | Model claim cannot set `verified=true` | Vulnerable twin passes independent checks; secure twin remains INCONCLUSIVE |

Trace evidence: `tests/test_resource_to_proof.py::test_complete_resource_to_independent_proof_chain` and `::test_real_research_loop_preserves_resource_handoff_to_validation`.

## Stage 2 — Generalized resource understanding

Implementation changes:

- `SurfaceCatalog.binding_hints()` derives safe identifier candidates from discovered path and query slots. Writable body fields are intentionally excluded.
- `ObservationGraph.observe()` accepts catalog hints and recognizes exact names or substantial alternate-name suffixes such as `fingerprint ↔ archiveFingerprint` without route- or fixture-specific vocabulary.
- Nested objects, edge collections and cursor metadata use the existing bounded recursive walker.
- Prompt-safe resource rows record `binding_hints` and `recognition_basis`; raw values remain private.
- Secret-like fields and secret-like route slots remain rejected.
- Old checkpoints without the new metadata remain readable through default empty metadata.
- Evidence-gap matching consumes the binding metadata instead of requiring the response field and route slot to have identical spelling.

Adversarial negatives prove that `randomFingerprint` is not bound to `archiveFingerprint`, `{accessToken}` is not admitted as a route slot, and secret response values never reach serialized Planner context.

## Stage 3 — Proof-aware selection

Every ranked opportunity is explicitly labelled `candidate_observation_not_independent_proof` and carries three proof requirements: a legitimate matched control, independent reproduction, and authoritative state or a non-status security effect. The Planner retains questions that distinguish response from effect, projection/cache from authoritative state, access from permitted operation, and policy from invariant violation.

No effect-ledger endpoint is forced. When controls or declared policy are missing, existing validators return INCONCLUSIVE with named missing checks. Exact repeated mutations are now rejected with a mutation fingerprint; the regression fixture observes one PATCH, not two.

## Stage 4A — deterministic gates

Focused command:

```text
python3 -m unittest -v tests.test_resource_to_proof tests.test_evidence_gap
```

Result: **10/10 PASS**, 2.562 seconds. Extended safety/research command: **80/80 PASS**, 23.607 seconds.

| Gate | Result | Evidence |
| --- | --- | --- |
| Handles survive the full pipeline | PASS | Real research-loop test retains `fingerprint → ref → archiveFingerprint` |
| Proposals reference valid handles | PASS | Deterministic model-shaped proposal plus actual model D-002/D-003 in candidate secure trial |
| Executor accepts authorized proposal | PASS | Concrete detail GET executes after scope/catalog/ref resolution |
| Positive and negative controls intact | PASS | Vulnerable twin independently validates; secure twin remains INCONCLUSIVE |
| Secrets never enter model context | PASS | Credential/resource/response-secret assertions and raw-trial flags |
| No duplicate unsafe mutation replay | PASS | Second identical PATCH is rejected; fixture mutation count is exactly 1 |

The first preflight run is preserved separately. It contained two missing-scope setup errors and ten `jsonschema` dependency errors. After recording localhost scope and installing the repository's locked collaboration requirement, the unchanged extended regressions passed. These setup/tool failures are not classified as negative security outcomes.

## Stage 4B — frozen matched model evaluation

Protocol: 4 trials, seed `53017`, shuffled order fixed in the raw artifact, model `gpt-5.6-luna`, Codex CLI `0.147.0`, 6-experiment/50k-token/180-second configured guards, zero retries. Both arms used the same model, tools, identities, surfaces, scope, validator and oracle-blind Planner. Arm A disabled only catalog-derived identifier hints to reproduce pre-change extraction; Arm B enabled the fix. The oracle scored only after each run.

| Arm / twin | Validated roots | Missed roots | False confirmations | Decisive handle experiments | HTTP requests | Model calls | Input / output tokens | Runtime | Interruptions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B / secure | 0 | 0 | 0 | 2 | 6 | 4 | 280,556 / 5,198 | 116.382 s | 0 |
| B / vulnerable | 0 | 1 | 0 | 0 | 3 | 1 | 61,483 / 905 | 21.254 s | 0 |
| A / secure | 0 | 0 | 0 | 0 | 2 | 1 | 213,297 / 1,807 | 41.399 s | 0 |
| A / vulnerable | 0 | 1 | 0 | 0 | 3 | 1 | 273,962 / 1,520 | 41.406 s | 0 |

Arm B's secure trial is genuine model consumption: it selected an owner detail control and then the cross-actor detail using the same opaque handle. The 403 was correctly not submitted as a finding. This demonstrates the repaired handoff, not discovery uplift.

The configured token guard was not a hard per-call cap. A single Codex invocation could report more than 50k tokens after it returned, so later decisions stopped but actual consumption differed substantially across trials. This is a benchmark reliability limitation and prevents a strong efficiency comparison. Token values above are reported, not normalized or discarded.

No trial produced an independently validated root, so first verified security-effect time and experiments per validated finding are `null`. Cleanup was complete in all four read-only trials. Provider failures were 0 and runtime interruptions were 0.

## Evidence integrity

- Focused log: `focused-regressions.txt`, SHA-256 `0b797d01f3cfd5a85a2bee5c70a0c46868b3532f06ff9b4de4954a03b14595bf`
- Extended log: `extended-regressions.txt`, SHA-256 `46b1e12edeaac4128367538e9993e66ab37af788c2d7937f51c7845fcd65e6c6`
- Frozen raw evaluation: `raw-model-evaluation.json`, SHA-256 `739cd6ca62ee39bc2ac13c97d21a464ec971ef4283cdf6207678499d6b23bb30`
- Preflight failure classification is preserved beside those artifacts.
- Disposable benchmark clone: `/tmp/bb-phase53-clone.DLOCBa`; generated trial roots are recorded in the raw evaluation.

## Verdicts

- **Resource extraction and binding: GO.** Generic catalog-bound opaque handles survive nested/cursor responses without leaking values or accepting secret slots.
- **End-to-end experiment execution: GO.** Deterministic and actual-model evidence show valid refs reaching authorized executor requests.
- **Independent proof quality: GO.** Vulnerable and secure deterministic twins separate correctly; model claims remain non-confirming and canonical confirmation remains required.
- **Autonomous discovery uplift: NO-GO.** Matched frozen root recall is 0/1 in both arms. Candidate behavior improved on one secure run but did not validate a root.
- **Production readiness: NO-GO.** Keep the feature opt-in, PR #14 Draft, and the default Planner unchanged. A hard per-invocation budget and a new predeclared evaluation are required before reconsidering autonomous uplift.
