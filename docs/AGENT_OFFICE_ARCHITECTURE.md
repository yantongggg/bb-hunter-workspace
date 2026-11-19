# Agent Office tick and delivery gate

`tools/run_agent_office.py` is one resident tick. Launchd can start it every
five minutes; each invocation exits after Scout, Library, Hunter and Reviewer.
The plist is shipped but not installed. The sample mission at
`config/office-mission.json` has no Scout URL list and
`submit_external=false`. Scout discovers public official policy URLs itself. A deployment copies that mission to
`~/.local/share/research-observatory/office-mission.json` before enabling the
job. Neither this PR nor the plist sends live traffic or submits a report.

The dashboard reads only `~/.local/share/research-observatory/office.json`.
Every handoff atomically updates that file with schema
`research-observatory.office.v1` and four desks in this order: `scout`,
`hunter`, `library`, `reviewer`. Each desk has only `id`, `title`, `mood`,
`line`, `at`. Mood is `run`, `found`, `report`, or `sleep`. `found` requires a
package with a passed evidence gate and independent review; a prepared report
package earns `report`. A candidate or HTTP status alone earns neither.

Scout asks Claude Sonnet to read public policy only. An explicit host list
with no ambiguity is recorded through `bbctl scope record`. An ambiguous
policy leaves Hunter asleep. Library asks DeepSeek V4 Pro for at most one
dated, URL-cited source and ingests it into layer 1 as unverified. Hunter asks
Claude Sonnet to choose an existing bounded case, then executes only through
`run_cases.py`, whose request path enforces BB Hunter scope and identity. A
case result is only an observation: an independent evidence process must
assemble a package before Reviewer runs. Reviewer reuses
`bbctl deepseek review-hypothesis`; no image enters DeepSeek. Claude Sonnet
checks a redacted screenshot only when one is attached. A second short
DeepSeek V4 Pro inference rates severity under that program's scale; the gate
still verifies policy exclusions independently. No extra daemon is installed.

The `$bb-proof-reporter` handoff is
`platforms/<platform>/<target>/research/office-package.json`. The runner
reads that file only for the matching active program. The reporter writes
sanitized artifact references and an actual evidence-gate result; it does
not self-approve severity or submission. The Scout handoff includes exact
hosts and exclusions, which the runner records after independently fetching
the official public policy.

`tools/office_gate.py` is a pure function. It names every missing condition:
current exact program policy for asset/path/class/method; replayable PoC,
baseline, negative control, linked effect and a passed evidence gate; redacted screenshot plus Claude
check or a documented nonvisual effect with replayable evidence; distinct
independent review with program-specific P0–P2 severity; resolved cleanup;
not previously submitted; and `submit_external=true` for the exact program.
The gate never sends anything. There is no platform submission client.

The runner fails closed when a model, scope record, package, receipt or CLI is
missing. It does not invent a finding from the executor's exit code. This PR
does not connect a package assembler to the case runner, so a fresh run ends
with Hunter asleep until an evidence package exists. The plist path must be
changed to the actual deployment checkout before installation.
