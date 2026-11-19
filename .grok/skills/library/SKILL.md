---
name: library
description: "Track security KB updates, skill changes, and relevant news; attach primary sources. Invoke daily or before a hunt to surface new techniques, writeups, and KB gaps. Runs via DeepSeek V4 Pro with thinking enabled."
---

# Library — KB and News Tracker

Runs on **DeepSeek V4 Pro** with extended reasoning. Acts as a standing research desk: surfaces what changed in the security knowledge base, what new writeups or CVEs are relevant to active targets, and what techniques are under-sourced. Output is source-cited records ready to ingest via `bbctl knowledge ingest-source` or promote via `bbctl knowledge extract`.

## Loop

1. **KB gap scan** — Run `bbctl knowledge stats` and read the layer counts. Identify which technique layers (layer3-techniques) have fewer than three sources, which layer1-sources are older than 90 days, and which active target technologies are absent from the KB.

2. **News triage** — For each active platform/target, search for writeups, CVE advisories, and disclosed reports published in the last 14 days that match the target's tech stack or known vulnerability classes. Use the target's `research/scope.json` as the technology filter.

3. **Skill freshness check** — For each `.agents/skills/` entry relevant to current active targets, note if the technique it covers has had a significant public development (new bypass, new tool, changed behavior) in the last 30 days.

4. **Source attachment** — For every new item surfaced, produce a structured ingest record:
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

5. **Output a daily brief** — KB gap summary, news items (max 5, source-cited), skill update flags, and the full `bbctl knowledge ingest-source` commands to record approved items.

## Rules

- Never ingest a source without a citable URL and publication date.
- All items enter at **layer1-sources** (unverified). Promotion to layer2 or layer3 requires experimental validation by `$bb-hunter` or `$knowledge-curator`.
- Maximum five new source records per session. Prioritize gap-filling over completeness.
- Do not reclassify or delete existing KB records — flag disagreements as a note instead.
- DeepSeek thinking budget is used for relevance scoring and cross-referencing; the final output is the source-cited record list, not a DeepSeek reasoning trace.
- Source notes from `$scout` sessions are the highest-priority inputs to process first.

## DeepSeek integration

This skill runs through the existing DeepSeek infrastructure:

```bash
# Ad hoc library research pass (output to stdout for review before ingesting)
python3 tools/bbctl.py deepseek review-file \
  --model deepseek-v4-pro \
  --from-file <library-brief.json>
```

The brief JSON must follow the sanitized bundle contract in `docs/DEEPSEEK_REVIEWER.md`. Do not include credentials, tokens, raw response bodies, or private evidence in library research bundles.

## Output

KB gap table; news brief (title, url, date, relevance); skill update flags; ready-to-paste `bbctl knowledge ingest-source` commands.

## Handoff

Approved source records feed `$knowledge-curator` for extraction and promotion. Tech stack gaps flag to `$bb-hunter` as surface hints (not leads).
