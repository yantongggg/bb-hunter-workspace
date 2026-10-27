---
name: adversarial-reasoner
description: "Model a target, expand ranked attack hypotheses, challenge assumptions, pivot from failed tests, and reason about exploit chains. Invoke for hypothesis design, self-review, confirmation gates, or chaining."
---

# Adversarial reasoner

This skill drives the research engine in `tools/bbintel/`. It does not confirm findings. HTTP 200 is a lead.

Allocate reasoning depth with:

```bash
python3 tools/bbctl.py reason --task target_modeling
python3 tools/bbctl.py reason --task chaining --signal money --signal conflicting_observations
```

Profiles are `low | moderate | high | very_high | maximum`. They are vendor-agnostic. Do not hardcode Codex, Grok, or other product reasoning settings.

## Loop

Observe → Model → Hypothesize → Challenge → Test → Evaluate → Pivot.

```bash
python3 tools/bbctl.py model build --platform <p> --target <t>
python3 tools/bbctl.py hypotheses expand --platform <p> --target <t>
python3 tools/bbctl.py hypotheses challenge --platform <p> --target <t> --id H-001
python3 tools/bbctl.py hypotheses observe --platform <p> --target <t> --id H-001 --summary "..." --actual "..."
python3 tools/bbctl.py hypotheses pivot --platform <p> --target <t> --id H-001
python3 tools/bbctl.py chains propose --platform <p> --target <t>
python3 tools/bbctl.py evidence gate --platform <p> --target <t> --hypothesis H-001
```

## Rules

- Generate multiple distinct hypotheses from the target model, not a generic CWE list.
- For each promising hypothesis: list assumptions, contradictory evidence, benign explanations, false-positive conditions, and tests that distinguish vulnerable from expected behavior.
- Revise when observations contradict an assumption.
- Do not repeat an unsuccessful test without changing actor, verb, parser, feature, or fixture.
- Chains are `hypothetical`, `partially_validated`, or `reproduced`. Never report a hypothetical chain as demonstrated impact.
- `bbctl finding confirm` is the only confirmation path. Model plausibility cannot mark `confirmed`.

## Roles (validation and chaining only)

- **Researcher:** expand and investigate.
- **Skeptic:** challenge assumptions and hunt false positives (`$false-positive-validator`).
- **Validator:** independent evidence gate. Cannot finish before the skeptic.

Skip extra roles for routine recon.

## Output

Ranked hypotheses, challenge records, pivot suggestions, chain status, confirmation-gate result, next tests.
