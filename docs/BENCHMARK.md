# Benchmark

Evaluation uses an intentionally vulnerable local shop API (`platforms/lab/shop-lab`) and withheld negative controls.

```bash
python3 tools/bbctl.py evaluate
python3 -m unittest discover -s tests -v
```

Scores are computed by `tools/bbintel/evaluate.py`. Do not invent numbers.

## What is measured

- Ground-truth class recall of generated hypotheses (BOLA, BFLA, mass assignment, skip-step, client price, coupon race, export overshare, GraphQL node, SSRF webhook).
- Negative-control hypothesis for owner-checked `/api/users/{id}` (should be generated, then disproved).
- Status-only “HTTP 200” rejected by the confirmation gate.
- Complete evidence allowed to confirm.
- Knowledge retrieval does not set `treat_as_ground_truth`.
- Pivot suggestions after a disproved IDOR.
- Chain statuses remain hypothetical until combined reproduction.
- Reasoning effort increases from recon → chaining.
- Direct lab HTTP probes that the fixtures actually behave as labeled.

## What this is not

This is not a claim about live Bugcrowd/HackerOne discovery rate. It is a regression harness for the research engine.
