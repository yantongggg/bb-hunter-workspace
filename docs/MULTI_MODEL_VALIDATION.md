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
- DeepSeek receives only a sanitized frozen manifest. It cannot execute tests.
- Claude independently reviews and selects tests from a builder-defined bounded
  catalog. Selected commands are executed by a host runner inside a disposable
  clone checked out at the candidate commit. Raw stdout/stderr is hashed and
  retained separately from Claude's prose.
- Claude's clone is checked for modifications before tests begin. The canonical
  candidate is never writable by either reviewer.
- Files named as oracle, ground truth, hidden answer or challenge solution are
  rejected from the solver-facing frozen manifest.
- Disagreements remain unresolved until a hash-linked evidence resolution is
  recorded. Majority voting is prohibited.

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
2. BB Hunter regression evidence passes;
3. competition-mode acceptance evidence passes;
4. DeepSeek and Claude receipts are complete and bound to the candidate;
5. Claude's independently selected retests pass in the isolated clone;
6. both reviewers recommend GO;
7. critical reviewer findings have evidence-linked resolutions; and
8. no reviewer disagreement remains.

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

