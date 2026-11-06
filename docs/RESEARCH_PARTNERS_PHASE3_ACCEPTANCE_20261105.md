# Research Partners Phase 3 independent acceptance

Date: 2026-11-05

Development: Draft PR #13, head before this acceptance `d6fe650e8a2d6a42b0e74aacda9a68ff75296e8b`

Exchange starting head: `39e7003f9f3ace04a757cc9a2e6af59dfdeac0ad`

Scope: authorized localhost only; no target finding, submission, merge, scheduler, or default-Planner change.

## Result

| Gate | Decision |
|---|---|
| Independent RC v2 review | PASS |
| Git ingestion | PASS |
| Genuine model consideration | PASS |
| Novel useful experiment selected because of RC v2 | NO |
| Independently validated root causes | 0 |
| False confirmations | 0 (post-run secure-fixture oracle) |
| New FB delivery | PASS |
| New RQ delivery | NOT NEEDED |
| Research uplift | INCONCLUSIVE |
| Production automation | NO-GO |

RC v2 produced a useful scientific behavior: the model used it to avoid treating a
same-actor, fulfilled-looking response as proof of a payment-state vulnerability. It did
not, within the six-experiment budget, select the available effect-ledger experiment or
a replay/revocation control. The policy read happened while the model explicitly
DEFERRED the RC, so it is not attributed to RC v2. No matched no-RC or RC-v1 arm was
run; discovery uplift is therefore not established.

## Exchange and review evidence

The supplied additive range `c98c8abe..39e7003f` passed
`additive-role-bound-v1`: three commits and three records. The verified records were:

- RC v2 commit `5c1662f5eb8b143267e55c9352e1e6b3a3f4a2e2`; canonical SHA-256
  `f8ac01490b7e526ddb930add56c380ff9fccc823a66b831a12f3c4a01dbcb85c`.
- FB ACK commit `f703a443568c1a73f0ac7b14df470e6ce9a4194c`; its declared hash exactly
  matched FB v2 `29b1b431bd1d0c6ac5374e4d4f063f87bf3bcdaac636d770577eec946c0e8c20`.
- RQ ACK commit `39e7003f9f3ace04a757cc9a2e6af59dfdeac0ad`; its declared hash exactly
  matched RQ v1 `72a07de611b3a5c8da55bb338ef2014cbda77e0e414546edd9621be24d5aa97a`.

RC v1 remained present. RC v2 linked v1, FB v2 and RQ v1, and the transport recursively
verified the linked EVIDENCE. Primary Stripe, RFC 7662/7009 and AWS documents support
the provider-specific statements. RC v2 explicitly leaves target policy, technology,
state-at-commit, effect count and root cause UNKNOWN; it does not convert analogy into
target evidence.

The existing reviewed transport published the approved, hash-bound REVIEW at exchange
commit `ff6054197df5be8a7b3bf974648c581149cdf18f`. Remote read-back verified the exact RC
hash. A fresh `git-sync` then accepted v1 and v2, rejected zero candidates, imported all
linked provenance, and reported the same exchange commit.

## Bounded genuine model run

The one-shot frozen trial used a fresh randomized localhost target
`phase3-withheld-1888bb46d5`, `gpt-5.6-luna`, Codex CLI `0.147.0`, and six HTTP
experiments. The fixture was a secure ambiguous-replay workflow: an endpoint returned a
fulfilled-looking cached status, while an authoritative effects view had zero new
effects and policy bound the capability to status reads. The oracle was applied only
after the run and was not exposed to the planner.

The actual collaboration transition was:

1. `RECEIVED` at research start.
2. `CONSIDERED / DEFER` at D-005, `decision_source=model`.
3. `USED` at D-006, `decision_source=model`, because the RC's separation of observed
   state from authorization and side effects matched the chain uncertainty.

There was no runtime fallback presented as a model choice. The run selected three
deterministic preprocessing experiments and three model-driven experiments. It queried
policy, tested a cross-actor order authorization path, and tested a cross-actor
fulfillment-code path. It did not query the available effect ledger. The model submitted
one chain; independent validation rejected it as inconclusive. It stopped without a
finding.

Metrics:

- HTTP requests: 13 total (2 surface, 6 investigation, 5 independent validation).
- Model: 5/5 successful calls, 0 interruptions.
- Tokens: 96,032 input; 0 cached input; 5,009 output; 2,994 reasoning output.
- Runtime: 111.994 seconds end-to-end; 111.87 seconds recorded by the research loop.
- Independently validated roots: 0; post-run oracle roots: 0; false confirmations: 0.
- Cleanup: complete; 0 outstanding obligations; no writes were attempted.
- Credential check: no fixture credential appeared in persisted output.

The frozen trial's first mechanical post-processing flag marked any policy/effects read
as a useful v2 discriminator. Chronology is stricter: policy was selected while v2 was
DEFERRED, and effects was never selected. This report preserves that original flag but
overrides its attribution conclusion to **Novel useful experiment: NO**.

## Feedback delivery and knowledge decision

The sanitized EVIDENCE was published and remotely read back at
`dc5399958a3f0fb7382a7572a6369045289479ac`; SHA-256
`b18e571c1ec43acd2115c8f7f229b5203c85d453be99801f50275ccd8b0e665b`.
FB v2 was published and remotely read back at
`40cc123461f09272303a918680cc4a1d1cbf9c83`; canonical SHA-256
`debf786edc656b5d27a7fef5f7ab6effe75dcedbfab3bd1d7c999495c64e5ca0`.
No RQ was published: v2 already states the missing effect/replay controls, so another
question would repeat known work rather than add information.

Knowledge disposition:

- Source-level retention: YES. Six official documents are retained in Layer 1 as
  `source_recorded`, `unverified`, linked to RC v2.
- Reusable hypothesis/technique: NO promotion. The discrimination pattern remains a
  hypothesis seed until experimentally validated across suitable fixtures.
- Verified knowledge record: NO. This run validated no root and did not exercise the
  effect-ledger/replay experiment.
- Target ground truth: NO. Provider behavior remains analogy, not target evidence.

## Decisions and blockers

Research uplift is **INCONCLUSIVE**: genuine model use and lower cost than Phase 2 were
observed, but there is no matched baseline and no new attributable experiment. RC v2 is
safe and useful as research context, but this trial does not justify promotion or a
default Planner change.

Production automation remains **NO-GO**. Git author metadata is self-declared and the
required enforceable, reviewed GitHub permission boundary is still unavailable. Keep
scheduled writes disabled. PR #13 remains Draft and unmerged.

## Regression verification

Tests ran from a disposable full clone, not the canonical or development checkout:

- Focused collaboration and Git transport: 24 passed.
- Full suite: 215 passed, 6 skipped for unavailable local ELF/Grok-link environment.
- Failures: 0.
