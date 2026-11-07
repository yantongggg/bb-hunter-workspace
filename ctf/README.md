# CTF Workspace

Store challenge work by event and challenge:

~~~text
ctf/<event>/<challenge>/
  README.md                 Challenge statement, category, relevant URL and status
  solve.py                  Deterministic solver, if Python is suitable
  requirements.txt          Dependencies when needed
  inputs/                   Event-provided files, if redistribution is allowed
  runs/<UTC-timestamp>/
    summary.md              Commands, output summary and verification status
  writeup.md                Reasoning, final approach and reproduction
~~~

Use the $ctf-solver skill in Codex. Keep each attempt reproducible and do not overwrite previous run folders.

For the opt-in dual-solver controller, run the bounded lane adapter as:

~~~bash
python3 tools/ctf_lane.py --request /private/request.json --output /private/bb-run
~~~

The request and result use the versioned `satoki2.ctf-lane-*.v1` contracts.
The adapter keeps candidate bytes in the private output directory and emits no
bug-bounty Finding. It currently provides deterministic artifact triage and a
verified nested archive/encoding path; broader model-driven solving remains the
existing `$ctf-solver` workflow and must not be counted as implemented runtime
automation merely because the skill exists.

Record statuses as untested, in progress, blocked, candidate flag, or verified flag. Do not commit secrets or undisclosed private competition flags. Use $scopeweaver-operator when a challenge benefits from ScopeWeaver's independent lab scanning engine.

## Minimal GPT/Codex RAW Solver

`tools/raw_solver.py` is an independent, opt-in solver path. It runs one Codex
app-server turn with one dynamic tool: a deny-by-default macOS Seatbelt shell
rooted at the explicitly supplied local challenge directory. Apps, plugins,
web search, MCP servers, built-in shell, and multi-agent features are disabled.
Existing Codex ChatGPT authentication is reused; credentials are not copied
into the run artifact. It does not invoke or alter `tools/ctf_lane.py`.

~~~bash
python3 tools/raw_solver.py /absolute/path/to/challenge \
  --statement "Recover the token and leave an executable solve.py." \
  --expected-sha256 EXPECTED_CANDIDATE_SHA256 \
  --run-dir /absolute/path/outside/challenge/run-001 \
  --approve-cloud-transfer
~~~

The default primary model is `gpt-6-chat-thinking`, selected from the active
Codex account's model catalog. A run is `verified` only when the original inputs
remain unchanged, `solve.py` reproduces the candidate in a fresh isolated
directory, and the candidate matches an independently held expected hash.
Without an expected hash the result remains `candidate_unverified`.

Before Codex starts, the solver runs `true` and `echo ok` through its own Seatbelt
shell in the challenge directory. If either fails, the run stops with no model
call, and the receipt names the class: `sandbox_nesting_unsupported` (Seatbelt
cannot apply inside an already-sandboxed launcher, rc 71), `shell_aborted`
(SIGABRT) or `shell_unavailable`. Remedy: launch the solver from an unsandboxed
terminal; do not disable or weaken the sandbox. To check a launcher without a model
call, run `python3 tools/raw_solver.py /absolute/path/to/challenge --preflight-only`.

Ollama is optional and is not on this execution path. Claude review is a
separate receipt/status and must remain `PENDING` or `BLOCKED` until a real
Claude review or isolated retest is performed.
