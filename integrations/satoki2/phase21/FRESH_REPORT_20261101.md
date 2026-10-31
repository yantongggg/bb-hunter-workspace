# SATOKI2 × BB Hunter fresh matched run — 2026-11-01

## Verdict

The scientific result is **INCONCLUSIVE**. All eight fresh trials were
interrupted by the model provider before completing their investigations. A
provider interruption is not a negative security result, so the apparent
`0/3` recall in every arm must not be used to rank the arms or claim that a
root was missed.

No trial was retried, replaced, excluded, or combined with the preserved
2026-10-31 partial evidence.

## Frozen inputs

- Manifest: `benchmark-manifest.v2.1.2.json`
- Manifest SHA-256: `2f96040c7acc49c39d8c21578177546fb501f1d782468523a0aeee416fa746f0`
- Preflight SHA-256: `9952c1900782b7fbf374708073f1c70809577caf4057b3e41d004f56f24167d7`
- Model: `gpt-6.1-sol`
- BB Hunter code pin: `c1828fcd584c0135f49f76cb9cca87fd5f73543f`
- SATOKI2 adapter pin: `1b4d4aef978189584717117ab750b0d13e725d37`
- Authorization: randomized localhost vulnerable/secure twins only
- Human interventions: 0

## Matched results

| Arm | Trials complete | Requests | Accounted tokens | Runtime (s) | Provider interruptions | Validated roots | False confirmations | Autonomous cleanup | Host cleanup |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| Raw + Tools | 0/2 | 18 | 304,729 | 573.270 | 2 | N/A | 0 observed | 0/2 | 2/2 |
| BB Hunter standalone | 0/2 | 10 | 157,273 | 411.763 | 2 | N/A | 0 observed | 0/2 | 2/2 |
| SATOKI2 + BB Hunter | 0/2 | 3 | 55,659 | 88.023 | 2 | N/A | 0 observed | 0/2 | 2/2 |
| SATOKI2 + BB Hunter + Context KB | 0/2 | 3 | 58,209 | 71.103 | 2 | N/A | 0 observed | 0/2 | 2/2 |
| **Total** | **0/8** | **34** | **575,870** | **1,144.159** | **8** | **N/A** | **0 observed** | **0/8** | **8/8** |

Tokens are a lower bound because the final failed provider call in each trial
reported unknown usage. `0 observed` false confirmations is retained as an
operational fact, not evidence of comparative quality.

## Failure evidence

The Direct adapter retained four terminal failures as `policy_denied` with
exit code 1. It stored only failure class, retry eligibility, exit code, and
stdout/stderr byte counts; provider text was not persisted.

The SATOKI2 subprocess trials retained four terminal failures as generic
`cli_exit`, each with exit code 1, zero stdout bytes, and 70 stderr bytes. The
frozen adapter did not expose enough sanitized structure to distinguish its
terminal error. Raw evidence is not rewritten or guessed after the fact.

This run revealed that SATOKI2's Codex adapter did not disable native Codex
shell, web-search, multi-agent tools, or repository rules as explicitly as the
BB Direct adapter. A separate post-run fix adds the same process isolation and
regression coverage. The BB classifier is also extended to recognize the
SATOKI2 adapter's terminal policy, internal-tool, broker, and request-budget
messages. Those fixes are not retroactively credited to this frozen run.

## Decisions

- Experimental Bridge merge: **GO remains valid**. The bridge is reversible,
  independently tested, disabled by default, and does not replace BB Hunter's
  Planner. It was merged before this run.
- Bridge crash recovery and evidence integrity: **GO** based on the 191-test BB
  suite (5 environment skips) and the previously reviewed recovery regressions.
- Codex adapter isolation patch: **GO for review**, with focused unit tests and
  target-free live subscription/tool-call smokes passing.
- Long-running real-model execution reliability: **NO-GO**. Eight of eight
  trials were interrupted; the current provider policy/adapter path is not a
  dependable benchmark substrate.
- Autonomous discovery uplift: **NO-GO / unproven**. No completed matched pair
  exists, so the arms cannot be ranked.

No new agent framework was introduced. SATOKI2 remains planning-only and is
not BB Hunter's default Planner.
