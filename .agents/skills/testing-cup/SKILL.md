---
name: testing-cup
description: "Score-First execution for authorized software-testing competitions and Testing Cup/MTC events: run high-value tests, reproduce defects, and prepare the minimum submission-ready evidence before post-event research."
---

# Testing Cup — Score-First

Use when the user says Testing Cup, testing competition, MTC, 测试比赛, 比赛找 bug, or refers to a scored defect-testing event. This is a timed competition lane, not the CTF flag lane and not the long-horizon Bug Bounty research loop.

## During the event

The goal is verified points: execute useful tests, reproduce real defects, and prepare the minimum submission-ready evidence required by the rules. Do not run long-horizon research, KB curation, architecture redesign, benchmarks, DeepSeek review, Research Partners loops, or optional multi-model discussion while the clock is running.

Scope enforcement remains active throughout the event, including target boundaries, allowed tools, credentials, rate limits and submission authorization.

1. Read the event scope, scoring rules, submission fields, deadline, supplied build and allowed tools once. Refuse only out-of-scope actions; do not turn the brief into a research project.
2. Pick the highest-value executable test from observed product risk, recent failures and competition scoring. Keep a short WIP list; execute before expanding it.
3. For each case, capture the expected behavior, exact steps, actual behavior and the smallest supporting artifact. A status code or model opinion alone is not a defect.
4. Reproduce the effect with the cheapest relevant control. Stop when the event's submission bar is met; deeper root-cause research waits until after the event.
5. Produce the competition packet immediately: concise title, environment, steps, expected, actual, impact, evidence reference and result status. Never fabricate screenshots, retests or reviewer approval.
6. Preserve unfinished cases as a short queue when time expires. Submission remains a user-authorized action; do not auto-submit.

Use the repository's Competition Mode commands when they are present, but missing optional reviewer providers must not stop ordinary case execution. Critical evidence-integrity failures still block claiming or submitting a verified defect.

## Competition defect versus Finding

A competition defect is not a bug-bounty Finding. During the event, judge it against the competition's reproduction and submission rules. If the same evidence is later promoted into BB Hunter's bug-bounty lifecycle, it becomes a candidate and must pass `$false-positive-validator` plus `bbctl finding confirm` before it can be called a confirmed Finding or sent through `$bb-proof-reporter`. That later global gate does not retroactively block competition scoring; it blocks upgrading a contest result into a bug-bounty claim without independent evidence.

## Mode boundary

- CTF asks for a flag: use `$ctf-solver` and return the verified flag immediately.
- Testing Cup asks for scored, reproducible test outcomes: use this Score-First lane and create only the minimum competition evidence.
- Bug Bounty targets a real program over a longer horizon: use `$bb-hunter`, preserve strict scope and identity separation, and independently validate before a finding is confirmed or submitted.

## After the event

Only after the timed work is finished, or when the user asks, analyze missed coverage, generalize techniques, curate KB lessons and run broader reviewer or benchmark work.
