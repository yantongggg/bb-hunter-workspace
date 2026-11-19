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
    commands.log            Sanitized live command capture; ignored by Git
    private/flag.txt        Verified/candidate flag; private and ignored by Git
  writeup.md                Reasoning, final approach and reproduction
~~~

Use the `$ctf-solver` skill in Codex. Keep each attempt reproducible and do not overwrite previous run folders.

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

## Live competition behavior

During a live competition, use `$ctf-solver` in Flag-First mode. The agent, not `tools/ctf_lane.py`, automatically saves the current solver or exploit, a sanitized command log and any candidate flag without asking the user to maintain notes. This is an agent workflow rule, not a claim that the lane adapter implements persistence. Capture must not delay execution. DeepSeek, Research Partners, benchmarks and writeup work stay off the live solve path.

After the event, complete `README.md`, dependencies, the timestamped summary and `writeup.md`; the writeup is required for the reusable challenge record. Keep each attempt reproducible and do not overwrite previous run folders.

## Cleanup

Keep private live state only while the event or an expected resume needs it. After the flag is delivered, the event ends, or the user stops the attempt, copy only sanitized reusable commands into `summary.md`/`writeup.md`, then delete the private flag, secret-bearing raw output and transient files; delete `commands.log` after its safe commands have been recorded. Keep event inputs and the solver unless the event rules require their removal. If work is intentionally resumable, retain private files locally with restrictive permissions and record cleanup as pending rather than complete.
