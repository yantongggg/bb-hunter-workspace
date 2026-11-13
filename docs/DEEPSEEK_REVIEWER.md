# Independent DeepSeek reviewer

DeepSeek is an advisory skeptic beside BB Hunter, not a planner, executor, or
finding validator. Codex remains the primary research planner. The reviewer
challenges technical validity, attacker prerequisites, authorization boundaries,
PoC strength, business impact, false-positive risks, negative controls, and
submission readiness. Its scientific-skeptic contract also requires the strongest
benign explanation, unsupported assumptions, missing evidence, one falsification
experiment, conditions that support or disprove the claim, and possible impact
exaggeration.

The integration uses DeepSeek's HTTPS Chat Completions endpoint directly through
the Python standard library. Professional reviews default to `deepseek-v4-pro`
with thinking enabled and maximum reasoning effort. It does not add an SDK or another agent. DeepSeek
cannot call BB Hunter tools, execute requests, change hypothesis status, or enter
the `bbctl finding confirm` path. Its strongest verdict is
`ready-for-human-review`, and that verdict remains advisory.

## Secure setup on the Mac mini

Store the key in the current macOS user's login Keychain. The final `-w` passed
to `/usr/bin/security` makes Keychain prompt interactively, so the secret is not
placed in shell history, a process argument, an environment variable, or this
repository. If the default Keychain is locked, the command first invokes
`security unlock-keychain` without a password argument; macOS then prompts for
the login Keychain password before prompting for the DeepSeek key.

```bash
python3 tools/bbctl.py deepseek setup-key
```

Do not put `DEEPSEEK_API_KEY` in `.env`, shell profiles, case files, evidence,
or review bundles.

## Safe rollout order

First run the harmless connectivity check. It sends only an instruction to
reply `OK` and reports the model, token usage, latency, and request identifier.

```bash
python3 tools/bbctl.py deepseek ping
python3 tools/bbctl.py deepseek balance
```

Next review the repository's synthetic evidence. The output is a durable receipt
for the real-evidence gate.

```bash
python3 tools/bbctl.py deepseek review-file \
  --model deepseek-v4-pro \
  --from-file tests/fixtures/deepseek_synthetic_evidence.json \
  --output /tmp/bb-deepseek-v4-pro-synthetic-review.json
```

Inspect that record before any real candidate. It contains the response model,
token usage, latency, all eight review dimensions, and a deterministic comparison
with the primary assessment. It never contains the API key.

## Native Mac automation

The recommended one-command bootstrap checks balance, performs a harmless
connectivity probe, runs the `deepseek-v4-pro` synthetic review, and installs
the per-user LaunchAgent only after every gate succeeds:

```bash
python3 tools/bbctl.py deepseek automation bootstrap \
  --model deepseek-v4-pro \
  --interval 300 \
  --approve-external-transfer
```

Installation copies the synthetic receipt into the user's private
`~/Library/Application Support/BB Hunter/deepseek/` directory. No credential is
written to the plist or config; launchd reads the API key from macOS Keychain.

For an already-generated matching-model synthetic receipt, the lower-level
installation command is:

```bash
python3 tools/bbctl.py deepseek automation install \
  --synthetic-receipt /tmp/bb-deepseek-v4-pro-synthetic-review.json \
  --model deepseek-v4-pro \
  --interval 300 \
  --approve-external-transfer
```

Every five minutes the worker checks the account balance, finds canonical
hypotheses in `validated_candidate`, `likely`, or `confirmed` state that also have
structured `OBSERVED` or `DOCUMENTED` evidence, and reviews
only inputs that changed, changed review contract/model, or became more than
seven days old. It retries transient network, rate-limit, and provider failures
with bounded backoff. It does not rerun until it gets a favorable verdict.

When DeepSeek reports insufficient balance, the worker pauses model calls,
records `balance-exhausted`, and sends a native macOS notification once. It
automatically resumes after balance becomes available and sends a recovery
notification. A locked Keychain or persistent provider failure also produces a
bounded health state and notification instead of waiting for terminal input.

```bash
python3 tools/bbctl.py deepseek automation status
```

Command Center synchronization only reads saved receipts and worker health. It
never calls DeepSeek.

## Review or rerun one canonical candidate

This path is intentionally gated. It requires the successful synthetic receipt
and explicit acknowledgement that a small, sanitized candidate bundle will be
sent to DeepSeek's external API.

```bash
python3 tools/bbctl.py deepseek review-hypothesis \
  --platform hackerone \
  --target example-bank \
  --hypothesis H-001 \
  --synthetic-receipt /tmp/bb-deepseek-v4-pro-synthetic-review.json \
  --approve-external-transfer
```

Add `--force` only when a fresh advisory opinion is intentionally required.
Forced reruns are preserved as separate receipts and still cannot confirm a
finding. Normal automation is evidence-hash, model, contract, and age aware.

The command selects only bounded hypothesis fields, evidence-gate booleans,
missing-control names, and sanitized evidence summaries. It rejects secret-like
keys and values before network access. The review is written under the target's
`research/reviews/` directory without overwriting an existing record.

Reviewer requests for stronger proof remain subordinate to BB Hunter's evidence
boundary. Use sanitized request shapes, status codes, response/artifact hashes,
safe field metadata, actor equality groups, and reproduced controls. Never send
credentials, bearer tokens, cookies, passwords, API keys, raw private bodies,
customer data, or unsanitized traffic, even if model-generated prose asks for it.

Review the generated bundle source and local hypothesis text before approving
external transfer. Do not use this command for raw traffic, response bodies,
credentials, customer data, private flags, or unsanitized bounty evidence.

## Controls and interpretation

- A DeepSeek review cannot confirm or demote a finding.
- A DeepSeek review cannot delete a hypothesis or alter independently verified evidence.
- A model disagreement is a reason to inspect evidence, not evidence itself.
- Disagreement is resolved by the proposed falsification experiment and new observations, never model voting.
- `ready-for-human-review` means only that DeepSeek found no blocker in the
  supplied sanitized bundle.
- Canonical confirmation remains owned by BB Hunter's evidence gate and human
  semantic review for live programs.
- The command does not commit, push, submit, or contact a bounty platform.

Focused offline tests:

```bash
python3 -m unittest tests.test_deepseek_reviewer -v
python3 -m unittest tests.test_deepseek_automation -v
```
