# {{TARGET}} · {{PLATFORM}}

**Status:** Not tested  
**Program listing:** Add the exact platform program URL  
**Test identity:** Local aliases only; no credentials in Git

## Attack surface

- Base URL: see target.json
- Actors, roles, and owned fixtures: Pending
- Sensitive objects and workflows: Pending

## Priority hypotheses

| ID | Hypothesis | Baseline | Delta | Status |
|---|---|---|---|---|
| H-001 | Object detail ownership | A-owned | B-owned | Untested |
| H-002 | Sensitive state transition | valid state | out-of-order | Untested |

## Runs

Link timestamped runs/<timestamp>/summary.md here.

## Findings

Store sanitized reports under reports/.

## Next experiments

1. Inventory actors and resource ownership.
2. Establish working baseline.
3. Compare one authorization or business invariant.
