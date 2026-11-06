# Research Partners production exchange

Status: **default-off; production acceptance is not yet complete**.

Research Partners is a Git-backed message protocol between xixi and BB Hunter. It
does not grant target execution, scope mutation, finding confirmation, or knowledge
promotion authority. Its operating rule is: **Think Wild. Explore Smart. Prove Strict.**

## Canonical exchange

The only active candidate inbox is:

- `collaboration/inbox/candidates/` — immutable RC versions from xixi.
- `collaboration/outbox/feedback/` — immutable, evidence-bound FB from BB Hunter.
- `collaboration/outbox/requests/` — immutable, public-research-only RQ from BB Hunter.
- `collaboration/reviews/` — independently authored, candidate-hash-bound reviews.
- `collaboration/acknowledgments/xixi/` — immutable consumption receipts for FB/RQ.
- `collaboration/evidence/` — sanitized localhost evidence summaries used by FB hashes.
- `collaboration/schemas/` — versioned RC, FB, RQ, REVIEW and ACK contracts.

`knowledge/candidates/` is legacy and read-only. It is never polled. The exchange
branch is `research-partnership-exchange`; it is a message branch, not a development
branch and never a finding-confirmation branch.

## Staged drafts from non-xixi authors

`collaboration/staging/<author>/` holds schema-compatible draft RCs and review packets
written by someone other than xixi (for example `claude-staging`). Nothing polls,
syncs or curates this path. A draft enters the trusted path only when xixi authors or
adopts it, or a reviewed new role publishes it, and an independent reviewer approves the
exact hash. The author never approves their own draft.

## Authority

xixi may publish RC, read FB/RQ, and acknowledge output after genuine consumption.
It cannot write reviews, outbox records, target state, findings, scope, credentials,
or `main`. BB Hunter may ingest reviewed RC and publish locally verified FB/RQ. The
independent reviewer may write only hash-bound REVIEW records and cannot review a
candidate with the same author identity.

These restrictions are enforced by schemas, the transport API, immutable paths,
read-back hashes, and `tools/validate_exchange_range.py`. The commit author role is
still self-declared metadata, not authentication. Broader GitHub credentials can
bypass application labels. Production therefore also requires GitHub rulesets or a
separately reviewed delivery identity that prevents bypass; do not describe the
application role as GitHub-enforced authorization.

## Record semantics

Every claim is `DOCUMENTED`, `OBSERVED`, `INFERRED`, `ANALOGY`, or `UNKNOWN` and has
provenance. A source link does not make a claim true. Missing evidence leaves an open
research gap. Publishing an RC never approves it. Approval binds the exact canonical
JSON SHA-256; a changed idea requires a new version and a new review.

RC is planner context, never target evidence. The planner may USE, SKIP, or DEFER it
with a reason and may create unrelated novel hypotheses. There is no Hard
Applicability Gate dependency. The existing scope, credential isolation, request
transport, cleanup journal, evidence validator and confirmation gate remain in force.

FB publication requires the referenced local run artifact to exist and match its
hash. RQ provenance recursively resolves to FB and rejects missing artifacts, changed
hashes and cycles. Neither record can confirm a finding. Acknowledgment means the
consumer explicitly called the ACK operation; a push alone is not consumption.

## Operator commands

Install the isolated dependency first:

```bash
python3 -m pip install -r requirements-collaboration.txt
```

Local protocol operations:

```bash
python3 tools/research_partners.py validate /path/to/RC.json
python3 tools/research_partners.py put /path/to/RC.json
python3 tools/research_partners.py review --id RC-ID --version 1 --approve \
  --reviewer independent-reviewer --reason "Sources and boundaries checked"
python3 tools/research_partners.py poll --platform lab --target example-lab
```

Explicit Git operations (all default to the dedicated exchange branch):

```bash
# xixi publishes an immutable candidate and verifies the remote bytes.
python3 tools/research_partners.py git-publish --role xixi /path/to/RC.json

# Independent reviewer publishes a hash-bound decision.
python3 tools/research_partners.py git-review --id RC-ID --version 1 --approve \
  --reviewer independent-reviewer --reason "Sources and authority checked"

# BB Hunter imports only reviewed, hash-matching candidates.
python3 tools/research_partners.py git-sync

# BB Hunter publishes FB/RQ only after local provenance verification.
python3 tools/research_partners.py git-publish-evidence /path/to/sanitized-EVIDENCE.json
python3 tools/research_partners.py git-publish --role bb-hunter \
  --evidence-root /absolute/bb-data-root /path/to/FB-or-RQ.json

# xixi reads output, then explicitly acknowledges genuine consumption.
python3 tools/research_partners.py git-outbox
python3 tools/research_partners.py git-ack --id FB-ID --version 1
```

The transport uses the existing Git credential helper, never accepts token arguments,
never force-pushes, retries additive races by fetch/rebase, and verifies records by
reading them back from the remote branch. Failures are classified; a local file write
or local commit is not reported as GitHub delivery.

## Activation gates

Keep integration opt-in until all are independently true:

1. Protocol engineering tests pass.
2. Real GitHub push/fetch/read-back passes on the exchange branch.
3. xixi itself consumes FB/RQ, publishes ACK, and writes a linked RC version.
4. GitHub permission/ruleset enforcement is reviewed.
5. A matched withheld evaluation demonstrates research benefit separately from
   transport correctness.
