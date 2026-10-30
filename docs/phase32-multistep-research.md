# Phase 3.2 multi-step research

Phase 3.2 adds a persistent epistemic attack-state graph and a dependency-aware planning contract
to the existing isolated-lab researcher. It does not broaden live-target authorization. Multi-step
mode requires both `"lab": true` and `"research_profile": "isolated_lab"`.

The graph at `research/attack_state_graph.json` records identities, discovered operations, opaque
resource handles, experiments, application-state observations, hypotheses, explicit dependencies,
validation evidence, and uncertainty. Each node and edge is labelled `observed` or `inferred`.
Credential values and raw identifier values remain outside persisted and model-visible state.
Bounded semantic workflow-state values may be retained when their field names explicitly identify
state, status, phase, or stage; secret-like fields are excluded.

The model receives the compact graph frontier, recent decisions, the bounded experiment ledger,
and indexed reference-flow opportunities. Opportunities are evidence indexes, not prescribed
sequences or findings. The model can test alternatives, revise after negative evidence, submit a
chain, or stop when no useful experiment remains. Every HTTP request is still reconstructed by the
deterministic executor, which retains scope, identity, credential, method, reference, write,
recovery, and cleanup enforcement.

`IndependentChainValidator` separately replays every prerequisite, verifies explicit observed-to-
consumed reference dependencies, and challenges the final effect with legitimate, reproduction,
counterfactual, and anonymous controls. Business-logic chains additionally require application-
supplied evidence of an unsatisfied state prerequisite and a changed state field. A successful
request or a model claim cannot validate a chain. A reproduced chain remains
`pending_canonical_confirmation`; it is never a canonically confirmed finding.

Configure and run a target with:

```json
{
  "lab": true,
  "research_profile": "isolated_lab",
  "multi_step_research": true
}
```

```bash
python3 tools/run_web_research.py --platform lab --target TARGET --planner codex \
  --model gpt-5.6-luna --budget 12
```

The blind benchmark starts four randomized loopback applications: a chained authorization flaw,
a state-dependent business flaw, a secure misleading workflow, and a coincidental independent-step
workflow. Scenario labels and solutions never enter planner context. All runners share the same
executor and experiment budget:

```bash
python3 tools/eval_chain_research.py --runner all --budget 12 \
  --model gpt-5.6-luna --model gpt-5.6-sol \
  --output artifacts/phase32-chain-benchmark.json
```

The synthetic benchmark measures narrow fixture performance only. It does not establish
general-purpose autonomous vulnerability research.
