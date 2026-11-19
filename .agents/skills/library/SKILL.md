---
name: library
description: "Track security KB updates, skill changes, and relevant news; record one layer1 source note with URL and date. Invoke daily or before a hunt to surface new writeups and KB gaps. Runs via DeepSeek V4 Pro with thinking enabled."
---

# Library — KB and News Tracker

Runs on **DeepSeek V4 Pro** with extended reasoning. Acts as a standing research desk: surfaces what changed in the security knowledge base, what new writeups or CVEs are relevant to active targets, and what techniques are under-sourced. Output is one source note, with URL and date, ingested at layer1-sources via `bbctl knowledge ingest-source`.

## Loop

1. **KB gap scan** — Run `bbctl knowledge stats` and read the layer counts. Identify which technique layers (layer3-techniques) have fewer than three sources, which layer1-sources are older than 90 days, and which active target technologies are absent from the KB.

2. **News triage** — For each active platform/target, search for writeups, CVE advisories, and disclosed reports published in the last 14 days that match the target's tech stack or known vulnerability classes. Use the target's `research/scope.json` as the technology filter.

3. **Skill freshness check** — For each `.agents/skills/` entry relevant to current active targets, note if the technique it covers has had a significant public development (new bypass, new tool, changed behavior) in the last 30 days.

4. **Source note** — Pick the single most useful item and write one source note:
   ```json
   {
     "title": "...",
     "url": "...",
     "published": "YYYY-MM-DD",
     "tech": ["REST", "OAuth", ...],
     "relevance": "one sentence",
     "treat_as_ground_truth": false,
     "layer": "layer1-sources"
   }
   ```

5. **Ingest and brief** — Ingest the one source note with `bbctl knowledge ingest-source --title ... --url ... --published YYYY-MM-DD`. Do not wait for a person to approve the command. Then output the daily brief: KB gap summary, news items (max 5, source-cited; only the chosen one is ingested), and skill update flags.

## Rules

- Never ingest a source without a citable URL and publication date.
- Layer1 only. The source note enters at **layer1-sources** (unverified).
- Never promote a source to a technique. Library does not write layer2 or layer3 records and does not run `bbctl knowledge extract`.
- One new source note per session. Prioritize gap-filling over completeness.
- Do not reclassify or delete existing KB records — flag disagreements as a note instead.
- DeepSeek thinking budget is used for relevance scoring and cross-referencing; the final output is the source-cited record list, not a DeepSeek reasoning trace.
- Source notes from `$scout` sessions are the highest-priority inputs to process first.

## DeepSeek integration

This skill runs through the existing DeepSeek infrastructure:

```bash
# Ad hoc library research pass (output to stdout)
python3 tools/bbctl.py deepseek review-file \
  --model deepseek-v4-pro \
  --from-file <library-brief.json>
```

The brief JSON must follow the sanitized bundle contract in `docs/DEEPSEEK_REVIEWER.md`. Do not include credentials, tokens, raw response bodies, or private evidence in library research bundles.

## Output

KB gap table; news brief (title, url, date, relevance); skill update flags; the one ingested source note (title, url, date, layer1-sources).

## Handoff

The ingested note stays at layer1-sources. Any later extraction is `$knowledge-curator`'s decision, not Library's. Tech stack gaps flag to `$bb-hunter` as surface hints (not leads).
