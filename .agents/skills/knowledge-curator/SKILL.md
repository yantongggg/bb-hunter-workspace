---
name: knowledge-curator
description: "Ingest, classify, retrieve, and promote security knowledge across four layers. Invoke before reuse of historical findings, after a validated experiment, or when adding a research source."
---

# Knowledge curator

Four layers:

1. **Research sources** — papers, academy labs, disclosed reports, standards. Unverified.
2. **Verified cases** — reproduced experiments, including failed hypotheses.
3. **Technique intelligence** — reusable principles extracted from 1 and 2.
4. **Operational skills** — `.agents/skills/` that apply a technique during a hunt.

```bash
python3 tools/bbctl.py knowledge seed
python3 tools/bbctl.py knowledge retrieve --query "graphql node idor" --tech GraphQL
python3 tools/bbctl.py knowledge ingest-source --title "..." --url "https://..."
python3 tools/bbctl.py knowledge fail --id FAIL-001 --title "..." --reason "..."
```

## Rules

- Retrieved historical findings are **not** ground truth. Every hit includes `treat_as_ground_truth: false` unless `verification_status` is `lab-validated` or `experimentally-validated`.
- Pipeline is `source_recorded → classified → extracted → reproduced → validated → reviewed → promoted`. Do not skip.
- Promotion requires experimental validation.
- Preserve failed experiments under `knowledge/failed/`.
- Record source URL, publication date, applicability, and freshness.
- Connect retrieval to the current target model (technology, behavior, object types), not to a generic keyword dump.

## Technique record

A reusable technique must include principles, root cause, preconditions, discovery indicators, technologies, hypothesis guidance, validation strategy, expected behavior, negative controls, false positives, evidence requirements, impact, sources, and verification status.

## Output

Layer, verification status, applicability, and whether the record may seed a hypothesis vs confirm behavior.
