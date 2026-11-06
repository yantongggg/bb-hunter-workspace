# Multi-model validation architecture

## Decision

BB Hunter keeps one builder and two independent reviewers:

```text
Codex builder -> clean candidate commit -> frozen manifest
                                      |-> DeepSeek evidence evaluation
                                      |-> Claude code review and test selection
                                                    |-> isolated host retest
                                      -> deterministic acceptance gates
                                      -> Validation Center projection
```

The candidate commit, fixture files and sanitized execution evidence are frozen
by SHA-256 before either reviewer runs. Reviewer receipts bind to both the commit
and a digest of the complete manifest. A replacement manifest therefore
invalidates every receipt from the previous candidate.

## Existing infrastructure reused

- `tools/bbintel/core.py` supplies atomic JSON writes and UTC timestamps.
- `tools/bbintel/dashboard.py` remains the canonical file-derived status view.
- The existing DeepSeek branch's macOS Keychain service/account names and
  standard-library HTTPS pattern are retained; credentials never enter argv or
  validation artifacts.
- The separate BB Research Command Center remains a derived presentation layer.
  This change does not write into its dirty worktree. It can consume the
  Validation Center projection after the canonical record contract is reviewed.

The existing `codex/competition-remediation-20261106` branch is a flag-CTF lane,
not Software Testing Competition Mode, so its runtime is not reused here.

## Trust boundaries

- A reviewer recommendation is advisory and cannot set a verified test outcome.
- DeepSeek receives the frozen candidate's own code diff (from the merge base
  with `main`) plus the sanitized manifest as provenance. Private engagement
  data, the builder's `validation/` records, logs, archives and binaries are
  excluded — not even their paths are sent — and secret-like values are
  redacted. A truncated packet can never yield GO (the recommendation is
  downgraded to INCONCLUSIVE), and an empty one is BLOCKED. It cannot execute
  tests. Exclusion and redaction are pattern-based: keep private material under
  the excluded roots, and note that the packet is built from this checkout
  (`ROOT`), so freeze and review the same repository.
- Claude independently reviews and selects tests from a builder-defined bounded
  catalog. Selected commands are executed by a host runner inside a disposable
  clone checked out at the candidate commit, with a scrubbed environment (no
  provider keys or tokens, throwaway HOME). Raw stdout/stderr is hashed and
  retained separately from Claude's prose. Claude can only select from the
  catalog; it cannot add tests.
- Claude's clone is checked for modifications before and after the retests. A
  retest run that rewrites the candidate tree records the modified paths and is
  INCONCLUSIVE, never PASS. The canonical candidate is never writable by either
  reviewer.
- Remote URLs are recorded without credentials, symlinked artifacts are refused,
  and any secret-like key or value in a reviewer projection is rejected.
- Files named as oracle(s), ground truth(s), hidden answer(s), answer key(s),
  expected answers, answers, solution(s) or challenge solution(s) are rejected
  from the solver-facing frozen manifest.
- A critical reviewer finding is resolved only by a `final/resolutions.json` row
  with `status: PASS`, bound to the current `candidate_commit` and
  `candidate_digest`, whose `evidence` entries (`{path, sha256}`) exist inside
  the repository and match their hashes. Free-text `evidence_refs` no longer
  count. Disagreements remain unresolved; majority voting is prohibited.

## Status model

Every gate uses `PENDING`, `RUNNING`, `PASS`, `FAIL`, `BLOCKED`, or
`INCONCLUSIVE`. Reviewer recommendations use `GO`, `NO-GO`, or `INCONCLUSIVE`.
The Validation Center displays these separately.

`BLOCKED` means the provider or prerequisite could not run. It never creates an
evaluation receipt. `PASS` on a reviewer receipt means the invocation contract
completed, not that the candidate is accepted.

## Final GO

The deterministic acceptance function requires all of the following:

1. frozen-manifest integrity passes;
2. candidate binding passes: HEAD is the frozen candidate, or every commit after
   it changes only `docs/` or `validation/` (otherwise the verdict would describe
   code other than what is merged);
3. BB Hunter regression evidence passes;
4. competition-mode acceptance evidence passes;
5. DeepSeek and Claude receipts are complete and bound to the candidate;
6. Claude's independently selected retests pass in the isolated clone and leave
   it unmodified;
7. both reviewers recommend GO;
8. critical reviewer findings have candidate-bound, hash-verified resolutions; and
9. no reviewer disagreement remains.

A model outage, locked credential, timeout, missing receipt, stale receipt or
failed test therefore produces NO-GO. No merge or deployment action exists in
the validation module.

## Commands

```bash
python3 tools/bbctl.py validation freeze \
  --repo "$PWD" \
  --environment 'isolated macOS/Colima training environment' \
  --fixture-version 'fixture commit or image digest' \
  --fixture path/to/fixture-record.json \
  --evidence path/to/execution-results.json

python3 tools/bbctl.py validation deepseek
python3 tools/bbctl.py validation claude
python3 tools/bbctl.py validation accept
python3 tools/bbctl.py validation status
```

Do not run reviewer commands before the candidate commit and evidence files are
immutable. If a fix changes the commit, freeze a new manifest and rerun every
affected gate.
