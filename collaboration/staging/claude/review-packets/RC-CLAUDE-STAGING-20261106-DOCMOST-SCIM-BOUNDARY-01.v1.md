# Review packet: RC-CLAUDE-STAGING-20261106-DOCMOST-SCIM-BOUNDARY-01 v1

- Status: **DRAFT, NOT REVIEWED, NOT IN THE EXCHANGE**
- Author identity: `claude-staging` (drafted by Claude Opus 5.5; **not xixi**, not xixi-endorsed)
- Candidate file: `collaboration/staging/claude/candidates/RC-CLAUDE-STAGING-20261106-DOCMOST-SCIM-BOUNDARY-01.v1.json`
- Canonical SHA-256: `45920afc03b4bb9706ab41429e8939b69d3d3e49b462809e6b12ac957ce79886`
- Schema: `research-partners.v1` RC, valid. The credential-content gate passes.

The author cannot approve this candidate. Approval rules are the same as for every RC:
the reviewer identity must differ from the author, the REVIEW must bind the hash above, it
must go through the `git-review` reviewer role, and any change requires a new version.

## Author's own assessment first

**The advisory mechanism is unverified.** The identifier did not resolve through the GitHub
advisory API, and no public Docmost commit references it. The SCIM server code lives in a
private submodule. The candidate is therefore a well-sourced *boundary hypothesis* about a
feature that exists, not a verified vulnerability mechanism. A reviewer who REJECTs it as
not decision-useful until the advisory is verified would be acting reasonably.

## Source verification

The author ran these checks on 2026-11-06 UTC. The reviewer must repeat them independently.

| # | Label | Primary source | Author check | Result |
|---|---|---|---|---|
| 0 | UNKNOWN | GHSA-xx89-6q8j-fhm9 | GitHub global advisory API; commit search `repo:docmost/docmost GHSA-xx89-6q8j-fhm9` | API 404; zero matching commits |
| 1 | DOCUMENTED | v0.90.0 release, commit `641ce142…` | release notes read | "SCIM Provisioning" via `feat(ee): SCIM (#1347)`, 2026-05-21. v0.96.0 and v0.97.0 mention advisories for earlier fixes without naming one |
| 2 | DOCUMENTED | `20260501T092214-scim.ts`, `scim-token.types.ts` at `0ecb26a7…` | files read | Tokens are workspace-bound and have a creator, an enabled flag and soft deletion. `scim_external_id` is unique per workspace |
| 3 | DOCUMENTED | `.gitmodules` at `0ecb26a7…` | file read; tree entry mode `160000`; `docmost/ee` does not resolve | the server ee code is not public |
| 4 | DOCUMENTED | RFC 7644 §2 | page fetched | the authorization scheme is out of scope; a provider MUST map each client to an access policy and SHOULD consider the subject |
| 5 | DOCUMENTED | OWASP API5:2023 | page fetched | admin functions beside regular paths; complex hierarchies |
| 6 | INFERRED | — | — | the four candidate failure modes (a) to (d). None is established |
| 7 | ANALOGY | `RC-XIXI-20261105-IDENTITY-STATE-01` v1 | file read | overlap, see below |
| 8 | INFERRED | — | — | benign alternatives |
| 9 | UNKNOWN | — | — | route set, token scope, licensing, target relevance |

**Is the claimed mechanism documented?** **No.** The only thing documented is that the
feature exists, together with its token data model.

## Applicability prerequisites a target or lab may not have

- **An enterprise build.** The public repository lacks the server SCIM implementation. A
  community build cannot test this, and a 404 there is NOT_TESTABLE.
- A license that permits a local enterprise deployment and SCIM. This is unknown.
- A documented intended token scope. Without one, every result stays INCONCLUSIVE.
- A version pair that brackets a fix. This cannot be chosen until the advisory is verified.
- Target relevance: no BB Hunter in-scope asset is known to run Docmost.

## Overlap with historical Research Partners records

- **RC-XIXI v1** already requires that "equivalent interfaces do not weaken" policy and
  that revocation has its specified effect. The overlap is **substantial**. What is new:
  the credential-type mapping per RFC 7644 §2, the workspace-bound token from the public
  migration, and SCIM-versus-primary deactivation parity.
- **RC-XIXI v2**: no material overlap.

## Can the experiment distinguish a real violation from legitimate behaviour?

Only if the documented policy for token scope is available. With it, the negative controls
(revoked token, other workspace, member session) and the positive controls separate
"accepted by design" from "accepted outside policy". Without it, outcome (a) cannot be told
apart from intended workspace-admin authority. That is why the first falsifier exists.

## Proposed authorized local experiments (not executed)

E1 positive SCIM and primary-API parity in workspace 1. E2 revoked or disabled token.
E3 workspace-1 token against workspace-2 resources. E4 member session on SCIM and admin
routes. E5 deactivation parity, comparing sessions and membership. All are conditional on a
licensed localhost enterprise build. **Nothing was built or contacted in this session.**

## Evidence classification

| Layer | Content |
|---|---|
| Public vulnerability intelligence | claims 0 and 1 (unresolved advisory, release notes) |
| Reviewed research hypothesis | none until an independent approval exists |
| Actual experiment observation | none |
| Independently confirmed mechanism | none |
| Verified reusable knowledge | none. RFC 7644 and OWASP are general references, not Docmost findings |

## Reviewer checklist

- [ ] Recompute the canonical SHA-256 and confirm it equals `45920afc03b4bb9706ab41429e8939b69d3d3e49b462809e6b12ac957ce79886`.
- [ ] Try to resolve GHSA-xx89-6q8j-fhm9 yourself. If it resolves, compare it with claims 0 and 6 and require v2 if they differ.
- [ ] Confirm that the enterprise-only prerequisite is stated strongly enough to prevent false negatives.
- [ ] Decide whether the overlap with RC-XIXI v1 leaves enough independent decision value.
- [ ] Record APPROVE or REJECT with a reason through `git-review` under the reviewer role only.
