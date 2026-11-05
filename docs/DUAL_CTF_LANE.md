# BB Hunter dual-solver CTF lane

`tools/ctf_lane.py` is an opt-in process boundary for a private shared CTF
workspace. It does not change the default Planner, bug-bounty research engine,
scope transport, Finding model or SATOKI2 planning bridge.

The lane consumes `satoki2.ctf-lane-request.v1` and writes
`satoki2.ctf-lane-result.v1`. It keeps its hypotheses, artifacts, candidate
bytes, scripts and writeup below its private output directory. Current
deterministic automation covers content triage, bounded nested ZIP/base64
derivation and existing bounded ELF inspection. Other categories continue to
use the project `$ctf-solver` workflow; the presence of that Skill is not proof
of runtime automation or a solve.

A structured candidate is `candidate_found`, not `local_verified`. Independent
binary replay, remote observation or platform acceptance must promote it. CTF
candidates never enter the bug-bounty Finding confirmation path.

## RAW-FIRST execution

Competition requests default to `FAST`: **inspect → solve → execute → verify →
report**. FAST invokes one model-driven solver directly, batches up to four
bounded read-only inspections in one response, executes a generated solver
immediately, persists the exact candidate with mode `0600`, and returns
`candidate_status=FLAG_CANDIDATE` without waiting for a knowledge graph,
writeup, or fresh-instance replay. An available independent grader may promote
the result only through a real receipt; otherwise the result remains
`candidate_found`. Automatic platform submission remains disabled.

`DEEP` is optional and requires both `budget.mode=deep` and one documented
`deep_mode_reason`: `solver_failed`, `hypothesis_disproved`,
`environment_blocked`, `material_new_observation`, or `evidence_stalled`.
Incomplete research documentation is not a blocker and cannot activate DEEP.

The sandbox remains scoped: generated scripts are networkless and receive all
verified attachments as ordered `argv[1:]` values. Fixed remote tools can only
use the request's authorized endpoint. Web supports bounded GET/POST with
same-origin redirects; Pwn supports bounded TCP/TLS exchange. These tools do
not expose a host shell, scanning, arbitrary destinations, or automatic Flag
submission.

Validation:

- 29 targeted runtime/lane/bridge tests pass, including bounded Web and TCP
  loopback controls, multi-attachment delivery, receipt binding, duplicate
  solver suppression, nested archive/encoding, and archive traversal failure;
- a preserved synthetic smoke trace generated and executed a solver in the
  networkless container, persisted `FLAG_CANDIDATE`, and imported a bound
  `LOCAL_VERIFIED` receipt with one scripted model-protocol call, 55 reported
  input/output tokens, 3.29 seconds wall time, and zero research-planning
  events;
- a later smoke attempt preserved a Docker timeout as a failure and exposed a
  repeated identical solver; the runtime now suppresses that repeat instead of
  executing it again;
- the shared generated four-arm Misc regression independently verified the
  hidden answer for BB standalone, SATOKI2 standalone, FAST RACE and
  COLLABORATIVE;
- these deterministic and scripted-provider results establish execution-path
  behavior only. A matched real-model Raw vs existing vs RAW-FIRST comparison
  on fresh withheld Pwn, Reverse and Misc remains required before claiming
  generalized speed or solve-rate uplift.
