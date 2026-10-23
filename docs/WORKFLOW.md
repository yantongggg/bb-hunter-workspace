# Workflow

1. Create a target with python3 tools/new_target.py --platform yeswehack --target example-program.
2. Configure target.json with only an allowed HTTPS host. Track the program URL, actors, resources and hypotheses in README.
3. Create cases/*.json using templates. Dry-run without --execute first.
4. Only when set up for the specified test host, run with --execute. Results go to a new runs/YYYYMMDD-HHMMSS-UTC/ folder, never overwriting history.
5. Inspect results.jsonl and summary.md. These are observations, not proof that the tested behavior is vulnerable.
6. Record validated findings with minimal sanitized PoC in reports/; cite run history.
7. Replay with saved command.sh; compare two runs with tools/compare_runs.py.
8. Push sanitized changes with scripts/save.sh 'description'.

Each platform is only an organizational label. Scope belongs to the program; files here do not grant authorization.

The HTTP runner is sequential, not a concurrency engine. It does not save raw HTTP bodies.
