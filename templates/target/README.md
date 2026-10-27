# {{TARGET}} · {{PLATFORM}}

**Status:** Not tested
**Program listing:** Add the exact platform program URL
**Scope checked:** YYYY-MM-DD against the signed-in brief
**Test identity:** Local aliases only; no credentials in Git

## Attack surface

- Base URL: see target.json
- In-scope hosts:
- Actors / roles / owned fixtures: A (owner), B (other user or tenant)
- JS/HAR ingest: link `surface.md` when present

## Object inventory

| Object | ID location | Owner | List | Detail | Update | Delete | Export | Async |
|---|---|---|---|---|---|---|---|---|
| | path/query/body | A/B | | | | | | |

## Role × operation

| Operation | Anon | A | B | Low-priv | Admin |
|---|---|---|---|---|---|
| | | | | | |

## Priority hypotheses

| ID | Hypothesis | Baseline | Delta | Impact | Status |
|---|---|---|---|---|---|
| H-001 | Object detail ownership | A-owned | B token + A id | Data of A | Untested |
| H-002 | Privileged verb on same path | GET as B | PATCH/DELETE as B | State change | Untested |
| H-003 | Price/refund/reward invariant | valid quote | client total / replay | Money | Untested |

## Runs

Link timestamped `runs/<timestamp>/summary.md` here.

## Findings

Store sanitized reports under `reports/`.

## Structured research

Machine-readable model, hypotheses, evidence, and sessions live under `research/`. Do not treat README tables as the source of truth once `research/` exists.

```bash
python3 tools/bbctl.py import-target --platform {{PLATFORM}} --target {{TARGET}}
python3 tools/bbctl.py model build --platform {{PLATFORM}} --target {{TARGET}}
python3 tools/bbctl.py hypotheses expand --platform {{PLATFORM}} --target {{TARGET}}
python3 tools/bbctl.py session start --platform {{PLATFORM}} --target {{TARGET}}
```

## Next experiments

1. Inventory actors and resource ownership.
2. Establish working baseline as A, then A/B compare.
3. One authorization or business invariant per run.
