# Research Partners operational intake — 2026-11-06

Base: PR #13 head `44b5799` (`feature/research-partners-production-integration`).
This branch is stacked on that PR. It merges nothing, changes no schedule, publishes nothing to
the exchange branch, and contacts no live target.

## 1. Architecture as it already exists (reused, not rebuilt)

```
xixi ──git-publish(role xixi)──▶ exchange: collaboration/inbox/candidates/RC.vN
reviewer ──git-review(role reviewer, hash-bound)──▶ exchange: collaboration/reviews/
BB Hunter git-sync ──▶ local collaboration/ (approved + exact hash + full provenance only)
Exchange.poll at checkpoints (session start, phase, research_start, each planner phase)
  ──▶ Partnership.context ──▶ planner prompt "research_partnership" (untrusted context)
model decision: USE / SKIP / DEFER per RC ──▶ committed only after the core decision completes
  (transition_batch + decision receipt) ──▶ finish(): honest closure, run snapshot, FB/RQ
FB/RQ/EVIDENCE ──git-publish(role bb-hunter)──▶ exchange outbox ──▶ xixi git-outbox / git-ack
reviewed RC sources ──curate_candidate──▶ KB layer-1 "unverified" sources + knowledge-links only
```

Every existing gate stays authoritative: scope, actor separation, request transport, the
cleanup journal, independent validation, and canonical Finding confirmation. An RC can
never change any of them.

## 2. Audit: works vs missing

| Capability | Status | Evidence |
|---|---|---|
| Strict immutable RC/FB/RQ/REVIEW/ACK/EVIDENCE schemas | works | 32 pre-existing focused tests pass |
| Hash-bound independent review; self-review rejected | works | `test_author_cannot_self_review…`; sync `self_review` |
| Git sync of approved, provenance-complete RCs only | works | real read-only sync below |
| Planner context, latest approved version only | works | real read-only context below |
| Optional RC context never blocks research | **was broken → fixed** | Phase 4 arm C was interrupted with `ValueError: Unknown, repeated or unreceived candidate decision` |
| DEFER recorded as a distinct model action | **was missing → fixed** | DEFER was invisible in state and closed with the same reason as "never decided" |
| CI path policy matches transport attribution rule | **was missing → fixed** | the transport refused non-xixi authors under the xixi role; `exchange_policy` did not |
| Path for non-xixi (e.g. Claude) RC authors | **missing, intentionally not added** | the xixi role is the only inbox writer; adding a role is a permission change that needs review |
| Authenticated author/reviewer identity | missing (pre-existing) | identities are self-declared strings and commit emails |
| Server-enforced branch rules | missing (pre-existing) | Rulesets/branch protection API returned HTTP 403 on the current plan |

### Smallest fixes in this branch

1. `Partnership.prepare_optional` (+22 lines). An invalid USE/SKIP/DEFER batch is dropped
   whole: no partial adoption. The drop is recorded in the run snapshot as
   `partnership_rejected_decisions`, and the core decision continues under every existing
   gate. Core-field errors still propagate unchanged. `web_research` calls it instead of
   `prepare_decision` (one line changed).
2. Each partnership event persists its model `action`. When a model DEFER is closed at run
   end, the closure reason says so explicitly. `Exchange.adoption_summary` and the CLI
   `research_partners.py adoption` give a read-only view.
3. `exchange_policy`: a candidate's `author` must equal the publishing role (2 lines).

## 3. Provenance and immutable-schema validation

Real exchange, read-only `git-sync` into a disposable root, run 2026-11-06:

- exchange commit `40cc123461f09272303a918680cc4a1d1cbf9c83`
- accepted `RC-XIXI-20261105-IDENTITY-STATE-01` v1 (`c853402dc16b…`) and v2 (`f8ac01490b7e…`); rejected none
- both hashes equal the published REVIEW hashes; linked FB/RQ/EVIDENCE provenance imported
- Planner was offered only v2, the latest approved version
- no `RC-CLAUDE-*` record exists anywhere on the exchange branch
- no GitHub write occurred

Staged drafts: both validate against `RC.schema.json`, pass `reject_sensitive_content`, and
contain no emails or bearer material. Each review packet states the exact canonical
SHA-256 of its draft (enforced by a test).

## 4. Two review-ready candidates (not approved)

All files are under `collaboration/staging/claude/`. Author: `claude-staging`. **Not xixi.**
Nothing polls this path.

| Candidate | SHA-256 | Mechanism verified? | Key applicability limits |
|---|---|---|---|
| `RC-CLAUDE-STAGING-20261106-FREESCOUT-INVITE-RACE-01` v1 | `7860ff568cb28f7804eaf73a7e0414c1cd6de88ddeee549e9722909c6d04d10a` | Yes, by the vendor fix commit `0ce4c3d1` and its diff (unlocked lookup → locked, transactional revalidation). The advisory body was not retrieved | Requires self-hosted ≤1.8.247 with proven request overlap. The effect is extra sessions on one invited user, not new accounts |
| `RC-CLAUDE-STAGING-20261106-DOCMOST-SCIM-BOUNDARY-01` v1 | `45920afc03b4bb9706ab41429e8939b69d3d3e49b462809e6b12ac957ce79886` | **No.** The advisory ID did not resolve, and no public commit references it | SCIM is enterprise-only; the server code is a private submodule; it is untestable on a community build |

Independent-review findings recorded in the packets:

- **Mechanism documented?** FreeScout: yes (vendor). Docmost: no; only the feature and its token model.
- **Conditions the application may lack:** FreeScout needs real concurrency and a row-locking
  database. Docmost needs a licensed enterprise build and a documented token scope.
- **Historical overlap:** FreeScout partially overlaps RC-XIXI v2 (counting single-use
  effects). Docmost substantially overlaps RC-XIXI v1 (cross-interface parity, revocation).
- **Discriminating power:** FreeScout's pre-fix/fixed build pair plus a harness-overlap
  control can separate a race from serialization. Docmost cannot separate "by design" from
  "outside policy" without the vendor's documented token scope.

Claude did not and will not approve either draft.

## 5. Model consideration and adoption

| Record | Received | Considered | Used | Skipped | Deferred | Source |
|---|---|---|---|---|---|---|
| RC-XIXI v1 (historical) | yes | yes | D-004 | — | — | `EV-RUN-904AF944…`, gpt-5.6-luna |
| RC-XIXI v2 (historical) | yes | yes | D-006 | — | D-005 | Phase 3 doc; `EV-RUN-F69F3757…` |
| RC-XIXI v2 (Phase 4 arm C) | yes | yes | — | D-005 | — | interrupted afterwards (now fixed) |
| FreeScout draft | **no** | no | no | no | no | not approved, so never offered |
| Docmost draft | **no** | no | no | no | no | not approved, so never offered |

No new model session was run. A run with an unapproved draft would bypass the trusted
intake path. A run with historical v2 only would add no new evidence about these
candidates. **No model adoption is claimed for the new research.**

Deterministic localhost-loop regression evidence (`tests/test_research_partners_intake.py`):

- no-RC loop: completes; chain independently validated; Planner saw `candidates: []`
- invalid RC batches (unreceived, duplicate, malformed): no interruption; identical scoped
  experiments to the no-RC baseline; RC closed RECEIVED → CONSIDERED → SKIPPED with no USE
- the strict pre-fix behaviour, patched back in, reproduces the Phase 4 `ValueError` interruption
- DEFER → USE is recorded as `model_actions: [DEFER, USE]`; DEFER-only closes SKIPPED with an explicit DEFERRED reason

## 6. Knowledge separation

| Class | Where it lives | New research today |
|---|---|---|
| Public vulnerability intelligence | DOCUMENTED claims with public sources inside an RC; KB layer-1 `unverified` only after approval and curation | in the drafts only |
| Reviewed research hypotheses | approved RC + REVIEW in `collaboration/`; Planner context only | none |
| Actual experiment observations | `platforms/<p>/<t>/research/` state, `partnership_runs`, EVIDENCE bundles | none |
| Independently confirmed mechanisms | `independent_validations` / `independent_chain_validations` (localhost); canonical Finding confirmation is separate | none |
| Verified reusable knowledge | KB layer-2/3, only via the existing curator review | none |

`curate_candidate` refuses an unapproved draft (tested). No public advisory was promoted to
a target finding. Discovery uplift is **not claimed**: no matched baseline exists for the
new candidates, and the Phase 4 matched trial remains NO-GO for uplift.

## 7. Exact remaining production blockers

1. No independent approval exists for either new draft.
2. Docmost: the advisory is unverified and the enterprise SCIM source is private. The
   experiments need a licensed enterprise build.
3. There is no legitimate exchange path for non-xixi authors. xixi must author or adopt the
   research, or a reviewed new role must be added.
4. Author and reviewer identities are self-declared. GitHub Rulesets/branch protection
   returned HTTP 403 on the current plan.
5. PR #13 remains unmerged Draft; this branch is stacked on it.
6. Full bidirectional xixi acceptance is still WAITING (PR #13).
7. No localhost twin fixture exists for a matched trial of the FreeScout candidate, so uplift is unmeasured.
8. `run_web_research(collaboration=True)` is the default once PR #13 lands. Activation must
   stay explicitly gated; this branch does not change the default Planner.
9. A model DEFER is closed as SKIPPED at run end, so it is not re-offered in later runs.
   This semantic choice belongs to the owners; it is unchanged here.
