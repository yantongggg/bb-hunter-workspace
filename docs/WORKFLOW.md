# Workflow

1. Read `docs/HUNTING_PLAYBOOK.md` and the live program brief.
2. Create a target: `python3 tools/new_target.py --platform hackerone --target example-program`.
3. Fill `target.json` with the permitted HTTPS origin and actor env var **names**. Track actors, objects and hypotheses in README **and** `research/`.
4. Record official scope: `python3 tools/bbctl.py scope record --platform ... --target ... --from-file brief.md --host ...` or `scope fetch` when the program page is public.
5. Ingest local JS/HAR/OpenAPI: `python3 tools/ingest_surface.py files... --out platforms/<p>/<t>/surface.json`.
6. Build the model and hypotheses:

```bash
python3 tools/bbctl.py session start --platform hackerone --target example-program
python3 tools/bbctl.py model build --platform hackerone --target example-program
python3 tools/bbctl.py hypotheses expand --platform hackerone --target example-program
```
7. Copy cases from `templates/case-library/` into `cases/`, replace `REPLACE_*` paths, dry-run:

```bash
python3 tools/run_cases.py --platform hackerone --target example-program
```

8. Only against the configured host, execute. Each run writes a new `runs/YYYYMMDD-HHMMSS-UTC/` folder.

```bash
export BB_TOKEN_A=... BB_TOKEN_B=...
python3 tools/run_cases.py --platform hackerone --target example-program --execute
python3 tools/ab_compare.py --platform hackerone --target example-program --case AUTHZ-002-other-owner.json --execute
python3 tools/race_run.py --platform hackerone --target example-program --case RACE-010-idempotency.json --execute
```

9. Inspect `results.jsonl` / `summary.md`. These are observations. Confirm persisted state before calling anything a finding. Run `$false-positive-validator` and `bbctl evidence gate`.
10. Sanitized reports in `reports/`; cite the run. Replay with `command.sh`. Diff two sequential runs with `tools/compare_runs.py`.
11. Push sanitized changes only with explicit approval. `scripts/save.sh` pushes to origin.

Each platform directory is an organizational label. Scope belongs to the program.

`run_cases.py` is sequential. `race_run.py` is the only bundled concurrency engine (max 12 workers, 20 repeats). No tool stores raw HTTP bodies.
