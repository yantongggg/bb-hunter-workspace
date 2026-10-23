---
name: ctf-solver
description: "Solve Capture The Flag challenges from provided files or event endpoints, verify flags, and save rerunnable scripts, results, and writeups."
---

# CTF Solver

Use for CTF tasks in web, pwn, reverse engineering, cryptography, forensics and misc.

## Workflow

1. Read the challenge statement, artifacts, expected flag format, event URL and local tools. Determine the challenge category and identify what is observed versus inferred.
2. Inspect relevant files and metadata. For binaries, begin with architecture, mitigations, strings and disassembly; for web, identify routes, states and supplied source; for crypto, identify construction and assumptions; for forensics, preserve original evidence.
3. Form a small number of ranked hypotheses and test them. Write a minimal solver or exploit script, execute it against the supplied CTF fixture, inspect output, and iterate.
4. Never declare a flag solved until the exact candidate is actually recovered and validated against the challenge output or platform where available. Clearly mark partial, blocked and unverified attempts.
5. Create ctf/<event>/<challenge>/ with README.md, a solver (solve.py, exploit.py or equivalent), requirements and run instructions, runs/<timestamp>/summary.md, and writeup.md. Keep original supplied files separate from generated data. Include deterministic inputs, versions and rerun commands.
6. For authorized event hosts, use the challenge's intended endpoint and record scope. Avoid unrelated hosts or participant accounts. Local labs and offline reversing can run without network.

## Output

Challenge category, tested reasoning, command to reproduce, recovered flag (only when verified), solver files, dependencies, and concise writeup. Preserve failed hypotheses as notes when they meaningfully help future attempts.

Do not add genuine API credentials, session cookies, private user data or unrelated machine secrets to the repository. CTF flags from an ongoing private competition should be kept local until disclosure is permitted.

## Integrations

The ScopeWeaver tool is separate: use $scopeweaver-operator for autonomous lab-task state and findings, not as a substitute for a verified CTF solver. See integrations/scopeweaver/README.md.
