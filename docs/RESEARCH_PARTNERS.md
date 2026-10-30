# Research Partners exchange

This change is stacked on PR #7 (Applicability Gate). It does not merge that PR.
RC, FB and RQ are research messages, not findings, execution permission, or a new
knowledge base. Operational acceptance remains **NO-GO** until a real model-backed
bidirectional run and a fair held-out comparison pass. See the acceptance report.

## Ownership and transport

`collaboration/inbox/candidates/` is the sole candidate entry. `knowledge/candidates`
is never consumed. `migrate-legacy` makes a hash-verified archive under
`collaboration/legacy/`, leaves originals intact, and records a manifest. An operator
must convert archived material to schema-valid RC and review it. Current main has
no legacy files and the remote has no visible `knowledge-candidates` branch.

Schemas live in `collaboration/schemas/`. Install `requirements-collaboration.txt`.
Every key conclusion belongs in `claims`, with one of DOCUMENTED, OBSERVED,
INFERRED, ANALOGY, UNKNOWN and specific evidence references. UNKNOWN must identify
what remains unknown; an evidence link is provenance, not proof of that claim.
Source publication dates may explicitly be `unknown`, never invented. Optional
`claim_keys` maps `affected_versions`, `root_cause`, and `architecture_relevance`
to zero-based indices in `claims`; indices are bounds-checked. For the genuine
xixi v2 response the semantic map is affected_versions=[0], root_cause=[2],
architecture_relevance=[5]. Older records remain valid without this map; their
full claims are retained, never silently dropped. Historical v1 had a creation
time predating parent supply; it is preserved as development provenance, not
claimed as an exact delivery timestamp. xixi v2 supplies its genuine timestamp.

Records are immutable by ID+version. Changed content requires a new version and a
new review. Review receipts bind a SHA256 of canonical JSON to a reviewer and
reason. Publishing RC never approves it. Review receipts are trusted operator
state: protect their Git changes with ordinary code review. This is not a
cryptographic reviewer-identity service. Imported prose is untrusted data and
cannot grant tools, change goals, or authorize execution.

The primary exchange is file/Git based. No remote agent process, daemon, webhook,
or new scheduler has been installed. Consumers fetch the configured exchange
branch, read outbox records, preserve ID+version, and acknowledge only after their
own durable handling. File locks serialize writers within one checkout; Git merge
conflicts across checkouts require review. They must not be silently overwritten.

## Operator commands

```sh
python3 tools/research_partners.py validate /tmp/rc.json
python3 tools/research_partners.py put /tmp/rc.json
python3 tools/research_partners.py review --id RC-EXAMPLE --version 1 --approve --reviewer operator --reason 'Sources and boundaries reviewed'
python3 tools/research_partners.py curate --id RC-EXAMPLE --version 1
python3 tools/research_partners.py poll --platform lab --target example-lab
python3 tools/research_partners.py outbox --consumer xixi
python3 tools/research_partners.py ack --consumer xixi --id FB-EXAMPLE --version 1
python3 tools/research_partners.py follow-up /tmp/xixi-followup.json
```

A follow-up is another RC or RC version that links an existing FB/RQ via `links`.
It remains unreviewed. For archived local evaluation bundles, pass `--root
artifacts/research-partners/comparison/xixi-vulnerable` before the subcommand.
The original artifact must remain present and match the FB hash. A missing or
changed artifact blocks feedback verification and acknowledgment, including
RQ-to-FB chains and RQ-only follow-ups. Links are recursively resolved with cycle rejection. RQ is constrained
to public research; no consumer command executes scans, PoCs or finding changes.

## Actual research integration

`session.start_session` and `session.advance` poll at start and phase checkpoints.
`web_research.run_web_research` also polls at start and before each planner decision.
Already processed versions are not replayed on the same target; a new version
requires review and becomes independently eligible. Only the latest approved
version is offered; all old events remain audited.

The existing Planner receives reviewed RC text plus the PR #7 shortlist when a
persisted target model exists. That shortlist uses existing target observations,
never RC claims as observations. Without a model, applicability is unknown; the
existing catalog-bound executor and independent validator still enforce their
own checks. A USE decision means the agent used an idea in reasoning, not that a
request succeeded. SKIP and DEFER require reasons; multiple references can be used
for recombination. Think Wild has no external-source requirement.

A complete collaboration batch is validated before any transition. Only a
completed core decision matching action and hypothesis may commit adoption. Its
receipt is persisted before the single atomic state update, preventing orphan
USED records. Invalid actions and mixed-validity batches cannot partially adopt.

Events are RECEIVED, CONSIDERED, USED or SKIPPED. A completed decision is actor `agent`, with `decision_source` distinguishing
model, deterministic and scripted protocols; the receipt preserves the source. End-of-run disposition without a planner response is actor
`runtime` and explicitly does not prove model consideration. Pure unit tests use
fixture decisions; their success must not be described as autonomous adoption.

End-of-run FB preserves a sanitized immutable research snapshot and hash,
run-scoped hypothesis/decision IDs (`RUN-...:D-...`), offered RC IDs+versions,
requests, CLI/model invocation attempts, tokens when observed, elapsed time and
failure reasons. These are run hypotheses, not fabricated canonical H records.
The existing validator's `independently_validated` flag yields VALIDATED, with
canonical finding confirmation still required. Ambiguous or missing controls stay
INCONCLUSIVE; explicit negative/duplicate verdicts remain separate. Missing usage
on a failed model invocation is null, not zero tokens. A crash before research
setup/target validation produces no fabricated FB; the caller receives the error.

Unresolved results produce an RQ categorized by research gap. Planner questions
are also emitted as RQ. Feedback-linked follow-up RC supplies the next question
and enters the same reviewed inbox. The `curate` command records sources in the
existing Layer 1 through `knowledge.save_source` and links their IDs; it does not
create a parallel technique store, promote knowledge, or overwrite reviewed
Layer 2–4 records. Knowledge Curator's validation and promotion pipeline still applies.

## Isolation and evaluation limits

Run the full legacy suite only in an independent disposable clone, never a linked
worktree. The focused new tests use temporary roots. The evaluation utility reuses
the existing local fixture, transport and independent validator, binds 127.0.0.1,
and saves sanitized artifacts only. Its deterministic smoke is operational
regression evidence, never evidence of xixi benefit.

The comparison utility currently provides a raw-context ablation, current-context
arm and xixi-context arm. This is not yet an accepted Raw Agent benchmark. The
fixture implementation and opaque resource IDs are now frozen across arms.
The evaluation harness admits at most the same HTTP requests and model calls,
and imposes a research wall deadline. It refuses model inference if the adapter
cannot enforce the remaining total-token budget. The existing Codex CLI adapter
has no such enforceable total-token contract, so bounded comparisons stop before
inference; post-hoc token counting would not satisfy this requirement. Top-5 is precision among
at most five submitted candidates, with a denominator recorded; no submissions
is null. A model adapter supporting strict token admission and an independently defined
Raw baseline remain acceptance blockers, even after model access is restored.
