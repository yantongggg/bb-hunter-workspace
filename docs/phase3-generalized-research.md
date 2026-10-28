# Phase 3 generalized research safety contract

The generalized researcher treats the model as an untrusted planner. The model receives opaque
resource handles and a sanitized Surface Catalog; it never receives actor credentials or an HTTP,
shell, web-search, MCP, plugin, or multi-agent execution capability. Every selected HTTP operation
is rebuilt and authorized by the deterministic executor.

## Research profiles and access intent

The default `conservative` profile keeps the Phase 3.1 rule: authorization candidates remain
inconclusive unless the exact discovered route has independent owner-only policy evidence. The
classification is omitted from the model prompt so benchmark labels cannot reveal a vulnerability
location.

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

An explicitly local target may instead set `"research_profile": "isolated_lab"`. This profile
allows read-only experiments and independent controls when access intent is unknown. It does not
convert association into ownership or unknown intent into policy fact. A validation records the
intent as `unknown`, the actor-scoped workflow evidence supporting the hypothesis, all control
outcomes, and the continuing canonical-confirmation requirement. The profile is rejected for
non-lab targets. Executor scope, target, credential, method, resource-reference, evidence, write,
and cleanup controls are unchanged.

`intent` is one of `owner_only`, `authenticated_shared`, or `public`; omitted, conflicting, and
unclassified routes are `unknown`. Supported independent evidence kinds are `operator_policy`,
`openapi_security`, and `fixture_oracle`. Fixture-oracle evidence is suitable only for local
evaluation. It is withheld from model context.

An independently reproduced candidate is `pending_canonical_confirmation`, not a finding. Only the
repository's persisted hypothesis, linked evidence, `gate_confirmation`, and `confirm_finding`
workflow can create a confirmed finding.

## Discovery-to-confirmation pipeline

The runtime keeps discovery, relationship inference, hypotheses, experiments, observations,
candidate submission, independent validation, and canonical confirmation as separate stages.
`research_leads` are generated only when a bound actor-associated handle reappears under the other
authorized identity and that identity has a legitimate analogous resource for controls. They are
candidate handoff opportunities, not findings. In the isolated-lab profile a stop is deferred while
such a lead is unreviewed. Once an endpoint root cause is independently validated, reverse-direction
or alternate-resource repetitions are marked covered and do not repeat validation.

Persisted `pipeline_diagnostics` report stage counts, sanitized candidate rejection reasons,
validation outcomes, and the current bottleneck. Planner context contains a compact eight-decision
window plus the full bounded experiment ledger and lead list, preserving feedback while avoiding
repeated raw state.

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
Run the unknown-intent lab benchmark with:

```bash
python tools/eval_generalized_loop.py --mode codex --model gpt-5.6-luna \
  --budget 8 --research-profile isolated_lab --output artifacts/phase32-luna.json
```
