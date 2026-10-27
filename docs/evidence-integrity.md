# Evidence integrity and execution scope

Active runners (`run_cases.py`, `race_run.py`, `ab_compare.py`) and the four Klaviyo helpers call the same program-specific authorization function before sending requests. The shared HTTP transport checks again for every request. Live targets require HTTPS, an in-scope host or URL path, and a recorded official policy source. An absent, local-only, or ambiguous policy blocks execution. Lab targets require a recorded scope and a loopback address.

The confirmation gate reads saved `runs/<run>/results.jsonl` files and matching case files. An evidence record names a role (`baseline`, `delta`, `negative_control`, `reproduction`, or `effect`), run directory, case ID, and step ID. `evidence add` calculates file hashes if omitted. Confirmation rechecks the hashes, a passing response, a one-change baseline/delta, a separate reproduction run, a control, an asserted ownership field, and a field or persisted effect observed by the runner. Text supplied with `finding confirm --demonstrated-impact` cannot satisfy the gate. A finding whose artifacts later change appears as `unverified` when listed.

The runner stores sanitized status, hashes, assertion results, and JSON field metadata. It does not store response bodies or credentials. A machine-confirmed finding still requires a human reviewer to interpret fixture ownership, field sensitivity, and real program impact. A local file hash detects changes after linking but cannot prove that a person did not fabricate the entire local run directory.

Historic research files remain available locally. Program run directories and account-specific fixtures are ignored for future commits. Their earlier Git history remains intact; removing old copies from that history requires separate approval. A clean checkout needs its own authorized scope snapshot and owned fixtures before active testing.

Run `python3 tools/eval_unseen_integrity.py` for the isolated local accounts/users/catalog evaluation. `--generation-only` measures the unchanged candidate generator without HTTP execution.
