# Research engine

The engine sits **on top of** the existing case runners. It does not replace them.

CLI: `python3 tools/bbctl.py -h`

## Workflow

Program selection → scope resolution → recon → target modeling → hypothesis generation → testing → adversarial validation → impact analysis → reporting → knowledge feedback.

```bash
python3 tools/bbctl.py import-target --platform bugcrowd --target klaviyo-og
python3 tools/bbctl.py session start --platform bugcrowd --target klaviyo-og
python3 tools/bbctl.py model build --platform bugcrowd --target klaviyo-og
python3 tools/bbctl.py hypotheses expand --platform bugcrowd --target klaviyo-og
python3 tools/bbctl.py hypotheses challenge --platform bugcrowd --target klaviyo-og --id H-001
python3 tools/bbctl.py reason --task authorization_analysis --signal multi_tenant
```

`import-target` writes `research/` only. It does not rewrite README, cases, or runs.

## Target model

`platforms/<p>/<t>/research/model.json` holds endpoints, actors, objects, authz matrix, workflows, trust boundaries, data flows, and cross-feature links. Sources: `target.json` actors, `cases/*.json`, optional `surface.json`.

## Hypotheses

Generated from the model plus Layer 3 techniques. Ranked by impact, reachability, testability, evidence support, and novelty. Each record stores assumptions, evidence, expected vs actual, negative controls, confidence, and next direction.

## Confirmation gate

`bbctl finding confirm` requires every item in `CONFIRMATION_REQUIREMENTS` (`tools/bbintel/core.py`). Missing items cap status at `likely` or below.

## Scope

Official program policy is the authority. `bbctl scope fetch` stores a snapshot; login-walled pages are marked `login_required` and must be replaced with `--from-file`. `run_cases.py --execute` warns or refuses when `research/scope.json` exists and the host is denied.

## Reasoning profiles

`bbctl reason --task <name>` returns `low..maximum` plus rationale. Agents apply that depth. Do not encode Codex `reasoning_effort` or other vendor knobs in this repo.

## Lab

`python3 tools/lab_server.py` binds to 127.0.0.1. `target.json` `lab: true` allows `http://127.0.0.1` in runners. Live programs remain HTTPS-only.

Dependency-aware isolated-lab research and its independent chain validator are documented in
[Phase 3.2 multi-step research](phase32-multistep-research.md).
[Phase 3.2.1 generalization and efficiency](phase321-generalization-efficiency.md).

## Research Partners

Reviewed versioned RC is polled at session start and phase checkpoints. The
existing generalized runner supplies candidates to its planner and emits
run-evidence-bound FB/RQ after completion. See [Research Partners](RESEARCH_PARTNERS.md)
for the operator contract, independent Think Wild hypotheses, explicit adoption
reasons, and current NO-GO acceptance limits. No collaboration record can replace
the execution scope checks or canonical finding confirmation.
