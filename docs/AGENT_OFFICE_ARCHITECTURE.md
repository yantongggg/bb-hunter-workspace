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

During a signed-in browser session, Scout pages through accessible program
listings and saves the complete visible card queue to
`~/.local/share/research-observatory/scout-listings.json` using
`scout_pocket.py ingest-listings`. Cards are a screening queue, never scope.
Scout then reads official briefs. It imports sanitized, timestamped program
records into `~/.local/share/research-observatory/scout-pocket.json` via
`python3 tools/scout_pocket.py ingest --from-file <sanitized-json>`. This file
has mode 0600 and is outside Git. It stores policy URLs, short exact policy
excerpts, scope hosts, exclusions, requirements, bounty and sourced competition
signals. It stores no session data. Entries marked `blocked` preserve a
specific prerequisite or policy issue but never enter the runner's testing
queue. `list` and `next` work without login.
The scheduled CLI cannot see Chrome's authenticated session; only the browser
Scout can make this capture. Without a pocket, Hunter stays asleep. Each tick first records a not-yet-recorded pocket scope and then
uses the ranked pocket. When still signed in, the browser Scout refreshes the
selected brief and visible duplicate information before testing. Without login,
the dated snapshot supports offline selection and only unambiguous permitted
testing; changed or unclear rules stop the test. Hidden submissions remain
unknown, so a duplicate search never proves novelty. Library asks DeepSeek V4 Pro for at most one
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
hosts and exclusions. Public candidates are independently fetched by the runner;
signed-in briefs are read in the browser and imported as sanitized snapshots.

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
