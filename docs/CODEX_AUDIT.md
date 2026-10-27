# Independent audit instructions (Codex)

Work on a **separate local branch** from `feat/adversarial-research-engine`. Do not push. Do not rewrite historical `runs/`, reports, or target READMEs.

## 1. Reproduce

```bash
git status
git log --oneline -15
python3 -m unittest discover -s tests -v
python3 tools/bbctl.py status
python3 tools/bbctl.py evaluate
python3 tools/bbctl.py knowledge stats
python3 tools/run_cases.py --platform lab --target shop-lab
python3 tools/run_cases.py --platform yeswehack --target superbank
```

## 2. Check preservation

- Existing Grok/Codex tools still work: `libbb.py`, `run_cases.py`, `ab_compare.py`, `race_run.py`, `ingest_surface.py`.
- Klaviyo, Bitso, Onchain, LaunchDarkly README text and run folders are unchanged in substance.
- Skills that already existed are still present.
- No credentials in git.

## 3. Check the new engine

- Confirmation requires `tools/bbintel/core.py` `CONFIRMATION_REQUIREMENTS`. Try to confirm a status-only hypothesis; it must fail.
- `bbctl reason --task chaining` must not mention Codex/Grok product settings.
- Retrieved knowledge has `treat_as_ground_truth: false` unless lab-validated.
- Scope files must not invent hosts. Login-walled fetches stay `login_required`.
- Chain statuses are only `hypothetical`, `partially_validated`, `reproduced`.
- Lab HTTP is limited to 127.0.0.1/localhost. Live programs still require HTTPS.

## 4. Gaps to look for

- Hypothesis expansion quality on a non-lab target (Klaviyo/LaunchDarkly).
- Whether `research/` and README can drift.
- Whether `run_cases` scope checks are too strict or too weak.
- Missing advanced techniques that are still unverified (desync, cache, WebSocket).
- Benchmark recall vs real bounty performance (they are not the same).

## 5. Report

Write: files reviewed, tests run, defects found, residual risks, and whether you agree the confirmation gate is actually enforced in code.
