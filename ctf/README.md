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

Record statuses as untested, in progress, blocked, candidate flag, or verified flag. Do not commit secrets or undisclosed private competition flags. Use $scopeweaver-operator when a challenge benefits from ScopeWeaver's independent lab scanning engine.
