# Model-driven laboratory research loop

The `--planner codex` investigator now asks the installed, authenticated Codex CLI for one structured experiment at a time. It sends a compact state with declared route templates, observed self-owned collection IDs, recent HTTP summaries, prior experiment keys, and the remaining probe budget. A response contains an action, a hypothesis, a reason, an expected invariant, a negative control, and an experiment intention. After each request, the actual status, response hash, safe scalar fields, and any independent validation result are fed into the next decision. Each decision and observation is saved in `research/model_investigator.json`. The old deterministic investigator state remains in `research/investigator.json`.

The model does not control URLs, hosts, headers, credentials, or raw request bodies. The executor accepts only declared route templates, observed IDs, A/B self-owned identities or anonymous GET controls, declared methods (`GET`, `HEAD`, `POST`), and allowlisted query parameter names. It rejects repeated and malformed intentions. Every HTTP request still passes the central scope check. The CLI runs in a temporary working directory with a read-only sandbox and a structured output schema. Any CLI command, MCP, web, or file tool event invalidates that decision. The CLI response cannot mark a finding confirmed.

Only lab execution is supported. An endpoint must declare `access_intent: owner_only` from the fixture's expected policy before a cross-actor GET with a matching owner field can become a candidate. Unknown or intentionally shared endpoints remain inconclusive. The existing runner then independently executes owner baseline, actor delta, reader-owned negative control, effect, anonymous public control, and a second reproduction run. The evidence gate decides confirmation and revokes it if linked artifacts are altered. `verified_root_causes` in the blind fixture groups opposite actor directions for the same broken route; these are two directional records for one root cause. The grouping is fixture-specific and does not claim general root-cause inference.

## Run on the authenticated Mac

From this branch, with `codex login status` reporting the existing ChatGPT login:

```bash
python3 tools/smoke_planner_schema.py --timeout 60
python3 -m unittest tests.test_model_investigator -v
python3 tools/eval_model_loop_blind.py --mode both --budget 8 > /tmp/bb-model-loop-result.json
```

The smoke command invokes `codex exec --output-schema` through the exact planner path using synthetic resource IDs. The strict schema represents query parameters as an array of required `name`/`value` string pairs; the adapter checks and normalizes them to the executor's parameter map. A schema rejection prints a bounded diagnostic and returns a failing exit status. The benchmark also exits unsuccessfully and marks `summary.benchmark_valid` false when a model call fails; zero candidates from a failed call are not a valid negative result.

The evaluator starts only loopback HTTP services. It gives the planner the route manifest and owned collection responses, never the fixture implementation or the location of its source. The adapter rejects model tool calls; a run with any such call is invalid. Inspect `scenarios[*].actual_experiments`, `model_invocations`, `tokens`, `prompt_bytes`, `hypothesis_revisions`, `successful_model_pivots`, `failed_model_pivots`, `verified_root_causes`, `false_confirmations`, `autonomous_completion`, and `failure`. Preserve the full JSON artifact privately; do not commit raw captures or credentials. A successful pivot requires a real Codex-selected new route after a negative result and an independently confirmed outcome. A script test double is not evidence of model autonomy.

For the previous framework under the same target and eight-probe budget, run:

```bash
python3 tools/eval_model_loop_blind.py --mode legacy --budget 8
```

The `baseline` mode uses a generic deterministic route enumerator with the **same route manifest, executor, identities, and probe budget** as `codex`; it provides a stronger comparison than the previous fixed-detail framework. Validation requests are counted separately as `requests_total_including_validation` because confirmation requires additional controls. The benchmark reports this distinction.

## Current measured limit

The current cloud workspace cannot complete the Codex model request: the strict-schema smoke call timed out after 20 seconds without a model decision. The authenticated Mac mini previously completed one model request with the old ordering-only planner and reported the arbitrary-key parameter schema error on the newer loop. The schema has been corrected, but a real strict-schema model response and an HTTP-feedback-driven second model decision remain pending on the Mac. Therefore model pivot rate, autonomous completion rate, token cost, and runtime overhead for this revision remain unverified. Keep PR #2 Draft until the Mac run proves them.

This slice tests access control on two self-owned identities and collection-listed objects. Query parameters are supported only as declared query keys; request bodies, live bug bounty targets, stateful multi-step chains, and general vulnerability discovery are outside this measured slice.
