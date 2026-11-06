# Merge policy

The goal is to get useful, verified changes into `main` without letting anything bypass
security, evidence or independent verification. The tool is `tools/merge_gate.py`.

## Can GitHub enforce the gates?

**No** (verified 2026-11-06; re-check with `python3 tools/merge_gate.py enforcement`).
The repository is private on a free plan, so the Rulesets and branch-protection APIs
return HTTP 403. `main` is unprotected and repository auto-merge is disabled.

Consequences:

- No unattended or privileged writes to `main`. `merge --unattended` refuses.
- Every merge is a **one-action supervised merge**: the operator runs one command (or tells
  Claude "merge #N" in chat). The command re-checks every gate before writing.
- Upgrading to GitHub Pro (or making the repository public) unblocks LOW-tier automatic
  merges. After that, protect `main` with required check `CI / unit-tests` and required PRs.

## Risk tiers (fail closed)

| Tier | Rule | Merge |
|---|---|---|
| LOW | Every changed path is under `docs/`, `artifacts/`, `benchmarks/`, `tests/` (no test deletion), or `README.md`. Agent-authority docs (playbook, research engine, SATOKI2 boundary, this policy) are excluded | automatic once GitHub can enforce the gates; supervised until then |
| OPERATOR | Anything else, including security controls, authorization, scope, identity, execution and transport, evidence and validation, findings and submissions, the core Planner, the research exchange, CI, and agent rules | explicit operator approval (`--operator-approved`) |

`merge_gate.py check N` names the areas that forced OPERATOR.

## Gates (all required, every tier)

1. The PR is open and not Draft.
2. It targets `main`. Stacked PRs merge bottom-up; retarget the next one after each merge.
3. No merge conflicts.
4. The `CI` workflow passed on the exact head, and no check is failing or still running.
5. Independent verification is bound to the exact head SHA, written as a PR comment line:

   ```
   MERGE-GATE-VERIFICATION sha=<40-hex head> reviewer=<id> author=<id> verdict=GO critical_open=0
   ```

   The reviewer must differ from the author, and from the author agent derived from the
   branch prefix (`codex/`, `claude/`) or an `Author-Agent:` line in the PR body. A later
   NO-GO on the same head wins. No one approves their own fix.

All agents share one GitHub account, so these identities are **self-declared**. That is
another reason merges stay supervised.

Never merge a known failure, an unresolved critical finding, or a self-approved change.

## Merge, verify, roll back

`python3 tools/merge_gate.py merge N [--operator-approved]`:

1. Re-runs every gate. Refuses on any failure.
2. Tags the current `main` as `rollback/pre-pr-N-<UTC>`.
3. Merges with `--match-head-commit`, so only the verified head can land.
4. Clones the new `main` into a disposable directory and runs the full regression suite.
   On failure it prints the supervised revert command and the rollback tag. It never
   force-pushes or reverts on its own.

Run it with Python 3.11 and `jsonschema` installed (the same environment as CI).

## Research sessions

Merging never touches running sessions or existing workspaces, including dirty canonical
checkouts. A new session starts from verified `main` in its own worktree:

```bash
git fetch origin && git worktree add ../bb-session-$(date +%Y%m%d-%H%M) origin/main
```
