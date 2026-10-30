# Narrow Strix capability adaptation

BB Hunter independently reimplements three useful research behaviours observed
in Strix at upstream commit
`6b7ae2ebe4d47037a927aade23265ff4e4f27e84` (Apache-2.0). No Strix source code
was copied into this repository.

## Adapted behaviours

1. **Closure coverage** records what was validated, precisely ruled out, left
   as an open proof gap, observed without an issue, or found not applicable.
   Machine observation and researcher claims have separate provenance. A
   resumed run updates a stable surface/risk record rather than inflating
   coverage with duplicate entries.
2. **Source-to-runtime leads** let documented or inferred source surfaces shape
   dynamic experiment order. Static evidence remains `INFERRED`, never finding
   evidence. Runtime reachability and the security effect still require a
   bounded experiment and independent comparison.
3. **Pre-call budget guards** stop paid model inference when no experiment
   budget remains. An already-observed candidate or chain is handed to the
   independent validator before stopping, so efficiency does not discard a
   potentially important result.

## Deliberate BB Hunter differences

- No dynamic agent spawning, general-purpose graph, unrestricted shell, or
  broad network execution was introduced.
- Scope enforcement, private Auth Context, catalog-bound Experiment Intention,
  request budgets, Workflow Ledger, and Cleanup Obligation remain below the
  planner and cannot be bypassed by source hints.
- A `validated_candidate` is not a model-confirmed finding. It requires an
  independently reproduced security effect.
- `ruled_out` requires a credible, logically decisive control bound to the same
  actor, resource, operation, version, permissions, interface, and attacker
  path. REST denial cannot close WebSocket coverage.
- Each endpoint and method has separate Closure Coverage. Missing evidence
  remains an open proof gap, not evidence of safety. Closing references must
  exist in the verified runtime evidence index; provenance labels alone cannot
  complete coverage.

This is implemented as two small domain modules with narrow interfaces:
`source_runtime_leads(...)` produces priority hints, while `CoverageLedger`
owns closure invariants and persistence. Their internals stay local to those
modules; the research loop consumes their public results rather than learning
their validation rules.

## Inspecting coverage

After a research run:

```bash
python3 tools/bbctl.py coverage --platform hackerone --target example-bank
python3 tools/bbctl.py coverage --platform hackerone --target example-bank --gaps
```

The artifact is stored at
`platforms/<platform>/<target>/research/coverage.json` and is safe to resume. It
contains references and provenance, not credentials or raw private traffic.

## Upstream references

- Strix repository and license: <https://github.com/usestrix/strix>
- Source-aware white-box method:
  <https://github.com/usestrix/strix/blob/6b7ae2ebe4d47037a927aade23265ff4e4f27e84/strix/skills/coordination/source_aware_whitebox.md>
- Coverage reporting:
  <https://github.com/usestrix/strix/blob/6b7ae2ebe4d47037a927aade23265ff4e4f27e84/strix/report/coverage.py>
- Counterevidence discipline:
  <https://github.com/usestrix/strix/blob/6b7ae2ebe4d47037a927aade23265ff4e4f27e84/strix/skills/analysis/counterevidence.md>
