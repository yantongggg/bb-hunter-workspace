# SATOKI2 research bridge

This directory contains the default-off BB Hunter side of a narrow SATOKI2
planning bridge. It is an interoperability layer, not a source merge and not a
replacement for BB Hunter's Planner.

## Verified baselines

The exact pins are recorded in [BASELINES.json](BASELINES.json):

- BB Hunter main: ee2f7f42c4c336b23dabbf0b45abfb45a0c07079
- SATOKI2 main: 51007eb953cb91ce6ee23c7e44ca75f5d52d94e8
- SATOKI2 planning adapter: 1b4d4aef978189584717117ab750b0d13e725d37
  on feature/bb-hunter-bridge

BB Hunter PRs #7–#10 and SATOKI2 PRs #40–#42 were inspected but are not
dependencies. Development began from the BB Hunter commit above on
feature/satoki2-bb-research-bridge. SATOKI2 was audited from a detached,
read-only checkout.

## Trust boundary

SATOKI2 receives only:

- a compact target and scope reference;
- public actor references and one-way credential-group identifiers;
- the bounded Surface Catalog;
- opaque resource handles and sanitized observation metadata;
- previous dispositions, proof gaps, cleanup status and remaining budgets.

SATOKI2 does not receive BB Hunter credentials, cookies, raw response bodies,
private traffic, direct HTTP tools or a confirmation capability. It may return
one ExperimentProposal or pause/stop. BB Hunter then validates the v1 contract,
scope, actor, endpoint, parameter bindings, request/time/token budget and cleanup
requirements before its existing ExperimentExecutor can send a request.

The BB adapter invokes an argv array without a shell and gives the child a minimal
environment. BB credential variables and values are removed. The adapter
requires the SATOKI2 checkout to be clean at the exact pinned commit, hashes
the planner command inputs, and requires the external process to echo the pin.
This is defense in depth, not an OS
network sandbox; production evaluation must additionally run the planner
process in a reviewed network-isolated container.

The independent comparison validator remains separate. Even a successfully
validated local candidate is returned as pending_canonical_confirmation;
SATOKI2 cannot set BB Hunter's finding status.

## Contracts

- [ExperimentProposal v1](contracts/v1/experiment-proposal.schema.json)
- [ExperimentResult v1](contracts/v1/experiment-result.schema.json)

Proposals retain OBSERVED, DOCUMENTED, INFERRED, ANALOGY or UNKNOWN provenance.
A negative runtime outcome remains separate from tool, infrastructure, timeout,
authorization and invalid-experiment failures.

Experiment IDs are idempotency keys. Repeating the same ID and payload returns
the stored result without a second request. Reusing an ID with different content
pauses the session. State is atomically checkpointed after each experiment.
Opaque resource values, catalog observations and executor replay state are
persisted only in a chmod-0600 private checkpoint beside the public session.
They are restored before a resumed Planner call and are never included in model
context.

Every HTTP attempt is reserved in a chmod-0600 write-ahead journal before the
transport runs. Request budget is consumed at reservation time. A crash after a
state-changing request may leave the outcome ambiguous, but the same request key
is never replayed automatically. The session pauses with its cleanup obligation
and incomplete validation visible. Completed Planner usage is checkpointed
before execution; an interrupted Planner call with unknown final usage also
pauses instead of resetting the token budget.

## Explicit entrypoint

Copy and review [config.example.json](config.example.json), record the target
scope, set enabled to true, and run:

    cd /absolute/path/to/pinned/satoki2/src/artex
    go build -o /reviewed/path/bb-hunter-bridge ./cmd/bb-hunter-bridge

    python3 tools/run_satoki_bridge.py \
      --config /absolute/path/to/reviewed-config.json \
      --satoki-checkout /absolute/path/to/pinned/satoki2 \
      --planner-command-json '["/absolute/path/to/satoki-planner-adapter"]' \
      --enable

Both the configuration flag and --enable are required. Nothing changes the
existing BB Hunter Planner or default CLI behavior.

A paused, pin-matched session can be continued explicitly with --resume.
Ambiguous state-changing requests and unknown Planner usage require manual
reconciliation first and cannot be bypassed with --resume.

State-changing experiments fail closed unless they declare cleanup and the host
application supplies a cleanup handler. The current CLI intentionally supplies
no write cleanup handler, so it is read-only even if a proposal requests a
write.

## What is actually validated

Running python3 -m unittest tests.test_satoki_bridge -v executes a real loopback
HTTP closed loop:

1. collect actor A's resource;
2. collect actor B's analogous resource;
3. propose a cross-identity detail read;
4. execute through BB Hunter's scoped transport;
5. run legitimate baseline, changed actor, reader-owned negative control,
   anonymous control and separate reproduction;
6. write hash-addressed sanitized evidence and stop.

The test uses a deterministic contract driver so it validates BB Hunter's
adapter, executor and evidence boundary. It does not prove that SATOKI2's model
autonomously chose the experiments.

Crash-injection regressions cover reservation-before-send, response-before-WAL,
response-before-session-checkpoint, Graph/executor restoration, cumulative
budgets, cleanup obligations and interrupted independent validation.

The cross-repository smoke also builds SATOKI2's bb-hunter-bridge command and
runs BB Hunter → SATOKI2 executable → SATOKI2 provider → typed response. Its
provider is a local deterministic process, so it proves wire compatibility and
environment isolation, not model quality.

Phase 1 machine-readable engineering evidence is recorded in
[ENGINEERING_RESULTS_20261030.json](ENGINEERING_RESULTS_20261030.json). The
original scientifically missing comparison is recorded explicitly in
[MATCHED_COMPARISON_20261030.md](MATCHED_COMPARISON_20261030.md).
Phase 2 now adds a fresh real-model comparison and recovery evidence in
[phase2/REPORT_20261031.md](phase2/REPORT_20261031.md).
Phase 2.1 independently corrects the historical scorer, audits Context KB,
separates autonomous from host cleanup, and preserves an interrupted new
generalization evaluation in [phase21/REPORT_20261031.md](phase21/REPORT_20261031.md).

## Current decision

- Cross-repository contracts, crash recovery and bounded HTTP loop:
  **Engineering GO for review**.
- Real SATOKI2 model-driven research loop: **previous bounded execution remains
  demonstrated**, but the fresh Phase 2.1 generalization run is **INCONCLUSIVE**
  after provider interruptions.
- Autonomous discovery uplift: **NO-GO / INCONCLUSIVE**. Corrected historical
  scoring validates no roots from the frozen evidence, the historical D arm did
  not receive KB, and the fresh A/B/C/D run did not complete.

SATOKI2's pinned main had no stable planning-only API, so the separate
feature/bb-hunter-bridge branch implements the documented stdio contract without
exposing Worker tools. It intentionally uses one provider call rather than the
full ARTEX Planner, which is coupled to the database, graph and platform tool
runtime. The Phase 2 provider loop and benchmark support engineering and bounded
execution, but they still do not support an autonomous discovery uplift claim.
