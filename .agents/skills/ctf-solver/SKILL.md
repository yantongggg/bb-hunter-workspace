---
name: ctf-solver
description: "Solve Capture The Flag challenges from provided files or event endpoints, verify flags, and save rerunnable scripts, results, and writeups."
---

# CTF Solver

Use for CTF tasks in web, pwn, reverse engineering, cryptography, forensics and misc.

## Workflow

1. Read the challenge statement, artifacts, expected flag format, event URL and local tools. Determine the challenge category and identify what is observed versus inferred.
2. Sweep the board before deep work. Rank challenges by expected points per minute, confidence, solve count, artifact availability and instance cost. Give each active lane a bounded objective and time budget.
3. Inspect relevant files and metadata. For binaries, begin with architecture, mitigations, strings and disassembly; for web, identify routes, states and supplied source; for crypto, identify construction and assumptions; for forensics, preserve original evidence.
4. Form a small number of ranked hypotheses. For each, state the observation, inference, controlled experiment, positive and negative result, stop condition and independent verifier.
5. Write a minimal solver or exploit script, execute it against the supplied CTF fixture, inspect output, and iterate. Do not repeat malformed or transport-failing probes without new evidence.
6. Track evidence as `unverified`, `candidate_found`, `local_verified`, `platform_accepted` or `disproved`. HTTP 200, a checksum, printable output and flag-shaped text are not acceptance. A platform rejection disproves that exact candidate.
7. Never declare a flag solved until the exact candidate is recovered and accepted by an exact local oracle or the platform. If wrong submissions cost points, submit only a format-bound or server-returned candidate.
8. For stateful protocols, resolve current runtime identifiers, distinguish field presence from default values, wait for command-specific authoritative progression, and do not reuse state across reconnects.
9. Create ctf/<event>/<challenge>/ with README.md, a solver (solve.py, exploit.py or equivalent), requirements and run instructions, runs/<timestamp>/summary.md, and writeup.md. Keep original supplied files separate from generated data. Include deterministic inputs, versions and rerun commands.
10. For authorized event hosts, use the challenge's intended endpoint and record scope. Avoid unrelated hosts or participant accounts. Check before starting an instance, stop owned instances when rotating, and never terminate another lane's instance without coordination. Local labs and offline reversing can run without network.

## Output

Challenge category, tested reasoning, command to reproduce, recovered flag (only when verified), solver files, dependencies, and concise writeup. Preserve failed hypotheses as notes when they meaningfully help future attempts.

For AI-assisted work, record proposed hypotheses, rejected or corrected output, independent controls, and the authoritative receipt. An exposed regression suite prevents known failures; it is not a blind capability benchmark or evidence of uplift without a matched replay.

Do not add genuine API credentials, session cookies, private user data or unrelated machine secrets to the repository. CTF flags from an ongoing private competition should be kept local until disclosure is permitted.

## Integrations

The ScopeWeaver tool is separate: use $scopeweaver-operator for autonomous lab-task state and findings, not as a substitute for a verified CTF solver. See integrations/scopeweaver/README.md.

See `docs/CTF_AI_ASSISTED_METHOD.md` for the detailed evidence, parser-differential, protocol-state, instance-hygiene and responsible-AI checklist learned from live competition work.
