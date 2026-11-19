---
name: ctf-solver
description: "Flag-First solver for explicitly identified live CTFs and unambiguous competition challenges (比赛模式, 只给 flag): inspect, exploit, execute, verify, and return the flag before any post-competition research or writeup."
---

# CTF Solver

Use for CTF tasks in web, pwn, reverse engineering, cryptography, forensics and misc. Select this skill when the user explicitly says CTF, flag, competition, 比赛模式, or 只给 flag, or when the supplied task is unambiguously an authorized competition challenge. Ambiguous tasks stay in the bug-bounty path.

## Live competition: Flag-First

During an active event, do not run research, benchmarks, knowledge curation, DeepSeek review, Research Partners, architecture discussion, or writeup work. Think only as far as needed for the next executable move.

Scope enforcement remains active: use only event-provided files, intended challenge endpoints, allowed accounts and permitted tools. Flag-First never authorizes unrelated hosts, credential sharing or bypassing event rules.

1. Read the statement, artifacts, flag format, intended endpoint and available tools. Pick the category without producing a research plan.
2. Inspect the highest-signal inputs, reuse applicable KB patterns, and move directly to a minimal exploit or solver.
3. Execute immediately. On failure, use the concrete output to change one thing and try the next best path; do not pause to build a general theory.
4. Verify an exact candidate against the expected format and challenge output or platform where available. Never invent or infer a flag.
5. Once verified, return the verified flag immediately. If the user asked for only the flag, output only the flag.
6. If blocked, report only the concrete blocker and the next executable action, then continue when the blocker can be removed.

Without asking the user to do bookkeeping, automatically persist the minimum live solve state under `ctf/<event>/<challenge>/`: the current solver or exploit source, a sanitized command log, and a private flag file once a candidate is recovered. This is zero manual bookkeeping for the user and must not delay the next exploit attempt. Keep private flags and secret-bearing raw output untracked with restrictive local permissions; never put credentials or an undisclosed flag in a commit.

The live solve is not blocked on creating README, a polished solver, or a writeup. Automatic state capture exists only to prevent lost work and repeated attempts.

## Cleanup

Cleanup is agent behavior, not a capability claim about the optional lane adapter. Keep private state only while the live event or an expected resume requires it. After delivery, event end, or an explicit stop, move only sanitized reusable commands into the post-event record, then remove the private flag, secret-bearing raw output, transient files and the ignored command log. When a resume is expected, keep them local with restrictive permissions and report cleanup as pending.

## Post-competition

After the flag is delivered and the event is over, or when the user explicitly asks, finish the reusable record: save dependencies, a rerun command and timestamped summary; `writeup.md is required after the event`. Preserve only failures that teach a reusable pattern. Curate KB lessons here, never on the live flag path.

## Output

During competition: the recovered flag once verified, or one concrete blocker while work continues. Post-competition: category, minimal reasoning, rerun command, solver files, dependencies, and concise writeup.

Do not add genuine API credentials, session cookies, private user data or unrelated machine secrets to the repository. CTF flags from an ongoing private competition should be kept local until disclosure is permitted.

## Integrations

The ScopeWeaver tool is separate: use $scopeweaver-operator for autonomous lab-task state and findings, not as a substitute for a verified CTF solver. See integrations/scopeweaver/README.md.
