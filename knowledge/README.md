# Knowledge base · 知识库

[**CVE register**](INDEX.md#cve-register) · [**Other sources**](INDEX.md#other-sources) · [Repository home](../README.md)

Search the [index](INDEX.md) by CVE ID, product or document title. Each CVE
appears once, even when several articles cover it. The ID links to CVE.org.
**Open** links to the source JSON with the article list and Chinese summary.

| Coverage | Meaning | What to read |
|---|---|---|
| Primary | The article discusses this CVE directly. | Read `summary_zh` and `articles` in the record. |
| Background | The article cites a previous event. | Check the original context before associating it with a new announcement. |
| Reference only | A repository document mentions the ID. | The public registry link is provided for reference. There is no standalone source record yet. |

Coverage and verification are independent. New news records start as
`unverified`. A registry link does not establish that a record is published,
that the ID was cited correctly or that a project is affected.

## Where records live

- [`layer1-sources/`](layer1-sources/) owns the public source JSON files.
  Use one `SRC-THN-CVE-YYYY-NNNN.json` per CVE covered by The Hacker News
  (four or more digits after the year). Add articles to the existing record.
  Preserve the original `recorded_utc`, human edits and verification status.
- [`references.json`](references.json) preserves only IDs and their scope from
  a reviewed snapshot of Markdown and JSON at 48 remote branch tips on
  2026-12-15. Four IDs occurred on `main` outside source records and 25 more
  appeared only on other branches. Repeated mentions count once. The snapshot
  excludes the index, the snapshot itself and Layer 1 records. Keep original
  notes, partner conversations and project evidence in their existing locations.
- The six `SRC-RC-*` public documentation records were copied unchanged from
  [the original source directory](https://github.com/yantongggg/bb-hunter-workspace/tree/d247fa959a28c504b3f4624c44027cf1d43517e8/knowledge/layer1-sources).
  Their collaboration references identify provenance in that snapshot.
- [`INDEX.md`](INDEX.md) is generated. When a cited ID gains a source
  record, the same row acquires a link and retains its citation scope.
  Do not create a second CVE folder or edit generated rows by hand.

## Updates

The local Codex schedule runs at **09:00 Asia/Kuala_Lumpur** on the configured
device. It checks [The Hacker News on LinkedIn](https://www.linkedin.com/company/thehackernews/)
and the [publisher's site](https://thehackernews.com/), with at least 72 hours
of overlap. It merges new articles by ID, checks the index, then pushes changed
THN records and the generated index to `main`. It skips empty commits and retries
pending changes after a failed push. Cloning this repository does not install
the schedule.

From the repository root, rebuild and verify with Python 3.11 or newer.

```sh
python3 scripts/build_knowledge_index.py
python3 scripts/build_knowledge_index.py --check
```

The generator reads only local Layer 1 records and the reviewed citation
snapshot. Refresh the snapshot separately after reviewing a new set of branch
tips. Update its date, main commit and branch count together. Normalize IDs
to uppercase, put IDs seen on main in `main`, and place only the remaining IDs
in `other_branches_only`. Commit the refreshed index with its inputs.

## Knowledge layers

| Layer | Path | Meaning |
|---|---|---|
| 1 Sources | `layer1-sources/` | News, public documentation, standards and research sources. |
| 2 Verified | `layer2-verified/` | Check the record status for lab or other validation. |
| 3 Techniques | `layer3-techniques/` | Reusable technical understanding. |
| 4 Skills | `layer4-skills/` plus `.agents/skills/` | Operational procedures that apply a technique. |
| Failed | `failed/` | Invalid assumptions and failed experiments. Kept on purpose. |

Existing KB commands

```bash
python3 tools/bbctl.py knowledge seed
python3 tools/bbctl.py knowledge retrieve --query "BOLA export"
python3 tools/bbctl.py knowledge stats
```

`verification_status` distinguishes `unverified`, `playbook-derived`, `source-extracted`, `lab-validated`, `experimentally-validated`, `failed`, and `superseded`. Retrieval never treats a record as ground truth by default.
