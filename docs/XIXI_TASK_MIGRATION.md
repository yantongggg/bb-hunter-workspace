# Existing xixi tasks: exact migration contract

Parent xixi updated and read back both existing tasks at 2026-10-30T10:30:59Z.
The saved tool returns confirmed success with original schedules/timezones and
enabled state preserved; no task was run. Both now forbid the legacy path and
branch writer. Production exchange branch is NOT CONFIGURED: scheduled runs
produce reviewable ChatGPT fallback and report GitHub delivery BLOCKED. This is
a guarded configuration migration, not continuous GitHub integration acceptance.
Do not create a third scheduler. Preserve both task IDs and schedules:
daily around 08:00 Asia/Kuala_Lumpur; weekly Friday 17:00 Asia/Kuala_Lumpur.
The actual saved prompts must be inspected on xixi's side before applying changes.

## Development versus production branch

For this unmerged implementation, use `feature/research-partners-20261030` only for
manual development exchange. Unattended tasks must not write to an unaccepted Draft. The staged guard must
stop the legacy writer immediately and use reviewable chat fallback until an
accepted production exchange branch is explicitly configured. After reviewed integration into main, create or select one
explicit exchange branch containing the accepted code and record that exact name
in both prompts. Suggested name: `research-partnership-exchange` (not created by
this task). Do not retain `knowledge-candidates` as a second writer.

## Daily task replacement text

> If no accepted production exchange branch is configured, do not write to GitHub:
> produce reviewable results in ChatGPT and report delivery BLOCKED. Never write
> knowledge/candidates or knowledge-candidates. Otherwise, work in the private repository yantongggg/bb-hunter-workspace on the explicitly
> configured accepted exchange branch. Read collaboration/schemas/RC.schema.json,
> docs/RESEARCH_PARTNERS.md and existing exchange records first. Read unacknowledged
> FB and RQ from collaboration/outbox/feedback/ and collaboration/outbox/requests/;
> prioritize unresolved prerequisites, contradictory controls and questions from
> those results. Research public sources only. Produce at most five useful RC
> records, each with sources, publication date or explicit unknown, applicability,
> prerequisites, invariant, falsifiers and negative controls. Every key conclusion
> uses DOCUMENTED/OBSERVED/INFERRED/ANALOGY/UNKNOWN with evidence. Preserve ID and
> increment version for updates; do not overwrite old versions. Link originating
> FB/RQ by ID+version in links. Validate and write only to
> collaboration/inbox/candidates/<RC-ID>.v<VERSION>.json. Do not write
> knowledge/candidates. Do not approve your own candidate or edit review receipts.
> Use the existing Knowledge Curator pipeline for any later knowledge promotion.
> Acknowledge handled FB/RQ only after the follow-up is durably saved, using
> consumer xixi. Report saved IDs, versions, source URLs and remaining gaps. No
> actual-target scans, PoCs, finding changes, new credentials or execution authority.
> If the branch/interface or evidence is inaccessible, report BLOCKED without
> substituting content or claiming the agent consumed it.

## Weekly task replacement text

> If no accepted production exchange branch is configured, use reviewable ChatGPT
> fallback and report GitHub delivery BLOCKED; never use the legacy writer. Otherwise,
> work in the same accepted exchange branch of private repository
> yantongggg/bb-hunter-workspace. Read docs/RESEARCH_PARTNERS.md, the three schemas,
> candidate review receipts, per-target collaboration/state, immutable run-backed
> FB and outstanding RQ. Verify feedback evidence links and hashes before using
> results. Summarize RECEIVED/CONSIDERED/USED/SKIPPED separately, including reasons
> and whether disposition came from the agent or runtime. Separate NEGATIVE,
> INCONCLUSIVE, BLOCKED, DUPLICATE and VALIDATED; VALIDATED is not finding
> confirmation or platform acceptance. Analyze missing prerequisites, negative
> controls, recurring failures, resource use and unanswered questions. Propose
> public research priorities and write reviewed-source follow-ups as new RC
> versions to collaboration/inbox/candidates/, linking FB/RQ ID+version. Do not
> mutate old knowledge, promote without the Knowledge Curator pipeline, modify
> Findings, execute real targets or invent measured improvement. Acknowledge
> processed output only after durable follow-up. Report missing evidence and
> integration blockers honestly.

## Operator checklist

1. Inspect the two existing task IDs and current prompts; preserve timezones,
   schedules, delivery settings and unrelated user requirements.
2. Apply/retain the staged guard now: stop legacy writes, keep chat fallback, and
   report delivery BLOCKED. Manual development exchange on the Draft branch stays
   separate from production. Parent xixi has already completed this guarded step.
3. After acceptance, ensure the chosen exchange branch exists and both sides have
   authorized read/write access. Substitute its exact name into both prompts.
4. Replace the old path and branch references using the texts above. Save the
   existing tasks, then read them back to verify persistence.
5. Run one task explicitly only when desired, inspect its RC, review it separately,
   observe an agent run, verify FB/RQ hashes, and confirm xixi acknowledges and
   responds with a linked version. Keep NO-GO if any step is missing.
