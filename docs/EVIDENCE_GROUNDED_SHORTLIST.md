# Evidence-grounded hypothesis shortlist (first slice)

This is a read-only **research-queue eligibility gate**, not a finding validator and
not an independent vulnerability discovery benchmark.

## Purpose

The existing `hypotheses expand` generates many generic technique variants.
This first slice selects a bounded, evidence-linked research queue before
expensive model reasoning. Historical CVEs and KB techniques remain *analogies*.
They do not prove a target has the same vulnerability.

## Run

```bash
python3 tools/bbctl.py hypotheses shortlist --platform lab --target shop-lab
python3 tools/bbctl.py hypotheses shortlist --platform lab --target shop-lab --limit 3 --deep-limit 1
python3 -m unittest discover -s tests -p test_applicability_gate.py -v
```

The shortlist command does not write hypotheses, send target requests, invoke
a model, perform research actions, or change finding status. It reads existing
`research/model.json`, `research/hypotheses/H-*.json`, `research/scope.json`,
and technique records. An empty active set means evidence is insufficient,
**not** that the target is secure.

## Eligibility criteria

- A target-specific endpoint and at least one recorded, linked observation;
  discovered but unexecuted paths are not observations.
- A stated security invariant, a falsification method and negative control.
- A matching boundary prerequisite, e.g. two known test identity *references*
  for IDOR-style work and an ID-bearing route for ID swaps.
- No already known contradiction or terminal disposition.
- Read-only discriminating experiments are allowed as research suggestions;
  mutation requires an explicit bounded owned-state setup/cleanup plan.
- Live program records must already contain official-policy-derived scope
  metadata. **This is not a scope authorization result.** The executor's
  independent scope gate remains authoritative for every request.
- A concrete *type* of anticipated security effect, not a bare HTTP status.
  No actual security effect is inferred or confirmed.

The gate caps active candidates at five, deep candidates at two, and suppresses
matching hypothesis fingerprints. Eligible but unselected candidates remain in
the backlog. New evidence can reactivate them. An optional 20% slot reservation
keeps space for evidence-backed hypotheses without KB technique IDs.

## Evidence discipline

Each result contains reasons, target observation references, technique source IDs,
expected invariant, experimental controls, and `finding_confirmed=false`.
A technique's publication, name or prior validation cannot promote current
target assumptions to OBSERVED. The current stage never modifies the original
confirmation gate or its independent semantics.

## Known limitations / next gate

1. Current KB retrieval is still based on lexical overlap, not semantic
   root-cause applicability; this slice screens existing hypotheses rather than
   ingesting external CVE/OSV data.
2. A model's `observed=true` endpoint flag is evidence of *reachability only*.
   It does not prove privacy intent, actual privilege levels or business impact.
3. Some legacy target models populate inferred or default actor roles. This
   slice checks role references, not independently verified identity controls.
4. Source-labeled model observations are not rehashed against raw run artifacts
   here; final independent evidence verification is still required.
5. The generalized autonomous planner does not yet consume this shortlist.
   No reduction in model tokens or autonomous false positives is claimed.
6. An upstream duplicate or program policy eligibility determination still
   requires a separate current authoritative review.

Before making the shortlist a planner gate, run a *fixed* lab experiment with
secure controls and compare shortlist recall/Top-5 precision against the legacy
expander. A zero-active shortlist is an abstention, not a success.

Do not send private PoCs or unpublished vulnerability details to external model
APIs as part of this screening stage.
