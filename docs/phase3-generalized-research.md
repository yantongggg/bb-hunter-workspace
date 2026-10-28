# Phase 3 generalized research safety contract

The generalized researcher treats the model as an untrusted planner. The model receives opaque
resource handles and a sanitized Surface Catalog; it never receives actor credentials or an HTTP,
shell, web-search, MCP, plugin, or multi-agent execution capability. Every selected HTTP operation
is rebuilt and authorized by the deterministic executor.

## Independent access intent

Authorization candidates remain inconclusive unless the target configuration contains independent
policy evidence for the exact discovered route. The classification is intentionally omitted from
the model prompt so benchmark policy labels cannot reveal a vulnerability location.

```json
{
  "access_intents": [
    {
      "path_template": "/api/resources/{resourceId}",
      "intent": "owner_only",
      "source": "reviewed product authorization policy",
      "evidence_kind": "operator_policy"
    }
  ]
}
```

`intent` is one of `owner_only`, `authenticated_shared`, or `public`; omitted, conflicting, and
unclassified routes are `unknown`. Supported independent evidence kinds are `operator_policy`,
`openapi_security`, and `fixture_oracle`. Fixture-oracle evidence is suitable only for local
evaluation. It is withheld from model context.

An independently reproduced candidate is `pending_canonical_confirmation`, not a finding. Only the
repository's persisted hypothesis, linked evidence, `gate_confirmation`, and `confirm_finding`
workflow can create a confirmed finding.

## State-changing workflows and recovery

`allow_self_owned_writes` permits only bounded workflow creation and same-actor mutations. An
observed reference must be associated with the acting identity; path mutation targets cannot also
be associated with another configured identity. Cleanup authorization is bound to the actual path
or identifier target and requires high-confidence same-actor creation provenance.

Every state-changing request is atomically journaled before network execution in
`research/workflow_journal.json` with mode `0600`. A response is checkpointed separately. A process
restart never blindly replays a prepared or otherwise unresolved request. In-process planner
failure triggers deterministic best-effort same-actor compensation. Ambiguous or failed recovery
remains visible as an outstanding obligation requiring operator review.

Cleanup acceptance and cleanup completion are separate states. A successful or `202 Accepted`
response stays `pending_verification` until an exact authenticated resource read returns a terminal
absence (`404` or `410`).

## Benchmark interpretation

Generalized benchmark output distinguishes model-selected, deterministic, and scripted experiments;
independently validated candidates; canonically confirmed root causes; inconclusive candidates; and
invalid runs. False-positive counts are `null` when no reliable fixture oracle exists. Reports carry
the command, timestamp, commit and tree SHA, dirty-worktree flag, Python/Codex/model versions,
reasoning efforts, fixture hashes, token accounting, HTTP counts, runtime, and cleanup obligations.
