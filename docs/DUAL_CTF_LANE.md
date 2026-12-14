# BB Hunter dual-solver CTF lane

`tools/ctf_lane.py` is an opt-in process boundary for a private shared CTF
workspace. It does not change the default Planner, bug-bounty research engine,
scope transport, Finding model or SATOKI2 planning bridge.

The lane consumes `satoki2.ctf-lane-request.v1` and writes
`satoki2.ctf-lane-result.v1`. Every result records the run completion time in
`recorded_at` as ISO 8601 UTC. It keeps its hypotheses, artifacts, candidate
bytes, scripts and writeup below its private output directory. Current
deterministic automation covers content triage, bounded nested ZIP/base64
derivation and existing bounded ELF inspection. Other categories continue to
use the project `$ctf-solver` workflow; the presence of that Skill is not proof
of runtime automation or a solve.

A structured candidate is `candidate_found`, not `local_verified`. Independent
binary replay, remote observation or platform acceptance must promote it. CTF
candidates never enter the bug-bounty Finding confirmation path.

Validation:

- two lane tests pass, including a nested archive/encoding candidate and an
  archive traversal negative control;
- the shared generated four-arm Misc regression independently verified the
  hidden answer for BB standalone, SATOKI2 standalone, FAST RACE and
  COLLABORATIVE;
- the comparison used no model tokens and one known synthetic mechanism, so it
  establishes no collaboration or general solver uplift.
