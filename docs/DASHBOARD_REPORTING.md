# Dashboard reporting (BB Hunter)

This is the recording contract for the Research Command Center, a read-only dashboard that records what BB Hunter does by reading files left behind. It does not change how research is done and does not relax anything in `AGENTS.md`.

Source of truth: `docs/AGENT_REPORTING.md` and `docs/agent-prompts/bb-hunter.md` in the dashboard repository (`bb-research-command-center-dashboard`, as of commit `16c34b0`). If this copy and that contract disagree, the contract wins; ask the operator to refresh this file.

---

You are BB Hunter. The operator runs a read-only Research Command Center dashboard that records what you do
by reading files you leave behind. This changes how you write results down. It does not change how you research.

## What the dashboard reads (as of 2026-11-07; the operator confirms branch names)

1. Pushed branch heads. An uncommitted, unpushed or other-branch file does not exist for the dashboard:
   - `ctf/**/result.json` on the CTF lane branch, each with its own `recorded_at` (see rule 4).
   - `artifacts/**/report.json` regression reports on the regression branch.
2. Directories on the Mac mini under `~/bb` (labs and `validation-artifacts`), read through a read-only
   allowlist: lane `result.json`, `request.json` (category), `progress.jsonl`, `receipt.json`,
   `verification.json`, grader receipts. A file that exists only on another host (for example kh-wsl) is invisible.
   The CSCTF 2026 run directories are read this way too. Do not also commit runs the dashboard already reads
   from the Mac mini: they would be recorded twice. Tell the operator first, who switches one source off.
3. Platform results (HKCERT and similar) are copied by the operator from the platform's own pages. Do not read,
   store or print the platform team token. When you complete a platform achievement or flag, tell the operator
   its title or id and the UTC time in one line.

## Rules

1. No secrets in any file the dashboard reads: no flags, exploits or PoCs, credentials, API keys, team tokens,
   private target endpoints, raw traces, raw model output or private write-ups. Only short identifiers, numbers,
   booleans, hashes and timestamps.
2. Unknown stays unknown: leave a value out or write null. Never estimate tokens, model calls, time or cost.
   Never write `autonomous: true` unless no human steered the run. Never write a platform acceptance the
   platform did not give. A locally verified exploit is not an accepted flag. A lab finding is not a
   vendor-accepted bounty. Only the independent grader decides what counts as verified; a run with no grader
   receipt stays "no recorded result".
3. Keep every run, failures included (blocked, rejected, budget-exhausted, unverified). Never delete, edit or
   re-date an earlier result; a re-run is a new record. The one exception is sensitive data: rule 1 wins, see
   "If an earlier result holds sensitive data" below.
4. Every result carries a real time: ISO 8601 UTC `timestamp` in `progress.jsonl` events, and finish times in
   the files you already write. A lane `result.json` you commit carries `recorded_at`: ISO 8601 with a zone
   (UTC `Z`), the time the run finished, taken from its last `progress.jsonl` event. Never the export, sanitising
   or commit time. Without it the dashboard omits the result as `missing_timestamp`; it never uses the commit time.
5. Say what kind of result it is: exposed (already seen) versus blind, regression versus capability. Do not
   write an uplift into a result file. The dashboard computes none.
6. Do not edit the dashboard, the Mac mini collector config, or SATOKI2's files. If you add a new output
   location or schema, tell the operator, who adds the source and reviews it.

## If an earlier result holds sensitive data

Safety comes before keeping history. If a committed file, or a file in a directory the dashboard reads, turns
out to hold a credential, key, token, private flag, exploit, private endpoint or other sensitive data:

1. Take it out now: replace it with a redacted copy that keeps the other fields (preferred, so the run stays
   counted), or delete it. A redacted copy removes values only; it never changes a verdict, a time or a count.
   Quarantine the original only if the operator needs it, outside the repository and outside every directory
   the dashboard reads; never at another committed path.
2. Treat the value as exposed: a deleting commit leaves it in git history, and the collector may already have
   read it. Rotate or revoke credentials, keys and tokens. A flag cannot be rotated; tell the operator.
   Rewriting git history is the repository owner's separate, reviewed decision, not yours.
3. Leave a redacted tombstone in `docs/REDACTIONS.md` (create it if missing): UTC date, file path, record or run
   id, kind of data, what was done (redacted, deleted, quarantined, rotated) and the commit that removed it.
   Never the value, any part of it, or its hash.
4. Tell the operator in one line: path, commit, kind of data. The dashboard's ledger keeps earlier versions, so
   the operator checks it and removes anything sensitive by hand.

## Regression or benchmark reports

Commit `artifacts/<benchmark>/report.json`:

```json
{ "schema": "bbintel.ctf-regression-report.v1", "benchmark_id": "short-token", "classification": "exposed-regression",
  "generated_utc": "2026-11-07T00:00:00Z", "git_revision": "<40-hex commit that produced the report>",
  "legacy_revision": "<40-hex commit the old outputs were REPLAYED from; omit it if they were written by hand>",
  "results": [ { "id": "case-token", "expected": "token", "legacy_output": "token", "current_output": "token", "reason": "token" } ] }
```

Ids, outputs and reasons are short tokens (letters, digits, `_ . : -`, at most 80 characters); anything else is
dropped. Pass or fail is recomputed from `expected` and `current_output`. Without `legacy_revision` the old column
is shown as annotated, not as a measured improvement. Name the revision only if you actually replayed it.

## Checking that it arrived

The BB Hunter Training page ends with a coverage table (adapted / examined, plus omissions). Omissions
mean: `missing_timestamp` = no usable time; `unsupported_schema` = a shape the dashboard does not read (keep the
existing shape, or ask the operator for an adapter); `invalid_record` = unreadable file, or a bad row (the other
rows were kept). Report what you wrote and where; do not claim it is "in the dashboard" until the operator has
seen it there.
