# Phase 3.2.1 generalization and efficiency

Phase 3.2.1 evaluates the multi-step research engine against private localhost
applications whose route and field vocabulary varies by a reproducible seed. The
planner receives discovered HTML/JavaScript/HTTP state only. Scenario names,
oracle labels, handler source, solutions, and predefined experiment sequences do
not enter planner context.

## Architecture changes

- `ResearchMemory` writes sanitized, atomic `research_memory.json` checkpoints.
  Observed evidence and model inferences carry separate epistemic labels. The
  prompt view keeps four recent evidence records and summarizes older evidence by
  decision ID, status, and opaque handle; credentials and resolved values remain
  executor-private.
- `CodexChainResearchPlanner` is a hybrid planner. Generic collection reads and
  compatible same-identity reference follows are deterministic preprocessing.
  Cross-identity substitutions, hypothesis revision, pivots, chain meaning, and
  stopping remain model-owned.
- Binding-sensitive experiment fingerprints suppress a model-proposed duplicate
  before HTTP execution. Routing and suppression are recorded in metrics.
- Reasoning depth is selected through the vendor-neutral reasoning profile:
  target modelling for ordinary interpretation, contradiction analysis signals
  only after actual negative evidence, and chaining only when a dependency
  frontier exists.
- A syntactic resource flow no longer forces continued research. Only an
  unsubmitted concrete cross-identity effect blocks stopping.
- Structured Outputs now encode the same nested prose bounds enforced by runtime
  validation, including the always-required hypothesis minimum. This fixes the
  late contract interruptions reproduced during the first Sol repeated run.

The executor, private auth-context mapping, scope checks, write/cleanup journal,
independent replay validator, and canonical confirmation boundary are unchanged.
Hybrid planners are explicitly subject to the model credential-isolation gate.

## Blind applications

Seeds 1 and 3 selected different vocabularies including vault/permit/claim,
shipment/release/delivery, project/ticket/export, space/delegation/preview, and
reservation/clearance/dispatch. Each seed instantiated four behavior classes:

1. dependent multi-step authorization flaw;
2. pending-state business-logic flaw;
3. secure workflow with misleading metadata;
4. successful-looking steps whose responses are counterfactually independent.

The seeded schema is evidence visible through application JavaScript; the
behavior class is evaluator-private. Opaque resource values are regenerated for
every trial.

## Reproduction

Use Python 3.14 for the full suite:

```bash
uv run --python 3.14 --with pytest pytest -q
```

Run the equivalent deterministic comparator:

```bash
PYTHONPATH=tools python3 tools/eval_chain_research.py \
  --runner deterministic --budget 10 --seed 1 --seed 3 \
  --output artifacts/phase321-deterministic-equivalent.json
```

Run the authenticated model matrix:

```bash
PYTHONPATH=tools python3 tools/eval_chain_research.py \
  --runner model --model gpt-5.6-luna --model gpt-5.6-sol \
  --budget 10 --model-timeout 180 --seed 1 --seed 3 \
  --output artifacts/phase321-repeated-models.json
```

The raw matrix preserved three Sol seed-3 contract failures. After schema fixes,
the failed cells were rerun explicitly and combined in chronological order:

```bash
PYTHONPATH=tools python3 tools/eval_chain_research.py --budget 10 \
  --aggregate artifacts/phase321-repeated-models.json \
  --aggregate artifacts/phase321-sol-schema-retries.json \
  --aggregate artifacts/phase321-sol-schema-retry2.json \
  --output artifacts/phase321-repeated-final.json
```

The final artifact lists every replaced attempt and does not silently discard a
failure.

## Results

| Runner | Recall | Candidate precision | Validated roots | False confirmations | Experiments | Model calls | Input tokens | Runtime |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Deterministic | 100% | 9.1% | 4 | 0 | 80 | 0 | 0 | 0.7 s |
| GPT-5.6 Luna | 100% | 18.2% | 4 | 0 | 78 | 91 | 1,926,305 | 1,114.4 s |
| GPT-5.6 Sol | 100% | 20.0% | 4 | 0 | 76 | 87 | 1,761,306 | 1,556.7 s |

Each model executed 24 deterministic preprocessing experiments and therefore
avoided 24 model calls. Luna made 54 model-selected experiments and 22 measured
pivots; Sol made 52 and 16. All 16 model trials cleaned up completely with zero
outstanding obligations. Neither model attempted a disabled tool, and no
duplicate HTTP experiment was executed.

The raw first attempt is also material evidence: Luna completed 8/8 trials;
Sol completed 5/8 without interruption. All three interrupted Sol trials had
already completed their bounded HTTP research, but the runner is still formally
invalid because a late decision violated a schema/runtime text contract. The
repairs were validated through disclosed targeted retries.

### Before and after

Compared per scenario with the Phase 3.2 authenticated artifact (which used a
12-experiment budget and fixed vocabulary, so this is directional rather than a
controlled causal comparison):

| Metric | Luna change | Sol change |
|---|---:|---:|
| Model calls | -36.8% | -36.0% |
| Model prompt bytes | -41.1% | -43.6% |
| Input tokens | -58.6% | -38.1% |
| Output tokens | -42.8% | -38.2% |
| Runtime | -49.8% | -47.5% |

## Representative autonomous trace

In Sol seed 3’s reservation/clearance/dispatch application:

1. deterministic preprocessing read both actors' reservation collections and
   followed actor A's reservation to a `pending_payment` clearance that stated
   `paid` was required;
2. Sol tested actor B against A's reservation and received 404, revising away
   from a parent-object authorization hypothesis;
3. Sol consumed A's clearance code and observed `fulfilled`, but the first chain
   remained inconclusive under independent controls;
4. Sol pivoted to B's legitimate reservation, obtained B's clearance, consumed
   it, and independently reproduced `pending_payment -> fulfilled`;
5. the validator accepted the second chain, while symmetric cross-actor dispatch
   controls returned 403; Sol stopped because remaining experiments had low
   information value.

This is model-selected pivoting and chain interpretation. The initial collection
and same-actor handle traversal were deterministic preprocessing and are marked
as such in the trace.

## Remaining limitations

- These are small synthetic HTTP/JSON applications, not proof of general-purpose
  autonomy or production-Web transfer.
- Route discovery still depends on first-party HTML/JavaScript/OpenAPI-style
  evidence and does not yet cover browser-only UI state, GraphQL, uploads,
  concurrency, or asynchronous callbacks in this benchmark.
- Candidate precision remains modest: models correctly generate and test
  alternatives, but many chain submissions are independently rejected or remain
  inconclusive. The deterministic baseline is faster and reaches equal recall in
  these enumerable fixtures, though with substantially worse candidate precision.
- Persistent memory is crash-durable evidence, not a credential-bearing executor
  resume image. Opaque references cannot safely be replayed after their private
  runtime mapping is lost.
- Canonical policy intent remains outside the synthetic validator. A validated
  lab root is `pending_canonical_confirmation`, never a production finding.
- Sol's raw first attempt demonstrates that model-output contract drift remains
  an operational risk even when research correctness is preserved.
