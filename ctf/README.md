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
bug-bounty Finding. Without `competition_mode` it provides deterministic artifact triage and a
verified nested archive/encoding path. With `"competition_mode": true` it runs the
opt-in model-backed runtime (`tools/bbintel/ctf_runtime.py`): generated solvers
execute only in a networkless, read-only, unprivileged container built from
`tools/runtime/Dockerfile` (never pulled), and any flag is a candidate until
independently verified. Nothing is submitted automatically.

Record statuses as untested, in progress, blocked, candidate flag, or verified flag. Do not commit secrets or undisclosed private competition flags. Use $scopeweaver-operator when a challenge benefits from ScopeWeaver's independent lab scanning engine.
