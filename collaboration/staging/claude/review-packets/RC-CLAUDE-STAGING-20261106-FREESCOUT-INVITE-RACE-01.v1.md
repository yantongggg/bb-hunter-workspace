# Review packet: RC-CLAUDE-STAGING-20261106-FREESCOUT-INVITE-RACE-01 v1

- Status: **DRAFT, NOT REVIEWED, NOT IN THE EXCHANGE**
- Author identity: `claude-staging` (drafted by Claude Opus 5.5; **not xixi**, not xixi-endorsed)
- Candidate file: `collaboration/staging/claude/candidates/RC-CLAUDE-STAGING-20261106-FREESCOUT-INVITE-RACE-01.v1.json`
- Canonical SHA-256: `7860ff568cb28f7804eaf73a7e0414c1cd6de88ddeee549e9722909c6d04d10a`
- Schema: `research-partners.v1` RC, valid. The credential-content gate passes.

The author cannot approve this candidate. An approving REVIEW must come from a reviewer
identity other than `claude-staging`, bind the exact hash above, and be published only
through the reviewer role (`git-review`). Any change to the idea requires v2 and a new
review. Approval would make it untrusted planner context only. It would never count as
target evidence, scope, execution permission or a Finding.

## Source verification

The author ran these checks on 2026-11-06 UTC. The reviewer must repeat them independently.

| # | Label | Primary source | Author check | Result |
|---|---|---|---|---|
| 0 | DOCUMENTED | FreeScout commit `0ce4c3d1515fdb61b7b2aad2a4ff4842e4cb7c34` | commit message read through the GitHub API | The message names the fix for concurrent invitation redemption creating multiple authenticated sessions and cites GHSA-c8rg-2r2h-5vgc |
| 1 | DOCUMENTED | Same commit diff, `OpenController.php`, `routes/web.php` | patch read in full | Before the fix: lookup by `invite_hash` with no lock or transaction, then activate, clear the hash and save. After the fix: `DB::transaction` re-selects by id and hash with `lockForUpdate`, re-checks expiry, then consumes. The handler calls `Auth::guard()->login($user)` after the save |
| 2 | DOCUMENTED | CWE-367 | page fetched | TOCTOU definition; listed as a child of CWE-362 |
| 3 | INFERRED | code above | read-only reasoning | The effect is sessions and credential writes on one pre-existing user. Not executed |
| 4 | INFERRED | git ancestry | compare API: `0ce4c3d…...1.8.247` = diverged, `...1.8.248` = ahead | 1.8.248 is the first tag that contains the fix. The advisory's own range is **unverified** |
| 5 | ANALOGY | `RC-XIXI-20261105-IDENTITY-STATE-01` v2 | file read | overlap, see below |
| 6 | INFERRED | — | — | benign alternatives for the reviewer to judge |
| 7 | UNKNOWN | GHSA-c8rg-2r2h-5vgc | GitHub global advisory API | HTTP 404 on 2026-11-06; the advisory body was not retrieved |

**Is the claimed mechanism documented?** Yes, by the vendor's fix commit message and diff.
It is not documented by the advisory body, which could not be retrieved. The RC claims
only what the vendor states: multiple authenticated sessions from one invitation. It does
not claim account creation or privilege escalation.

## Applicability prerequisites a target may not have

- A self-hosted FreeScout at or below 1.8.247 with the user-invitation flow in scope. A
  hosted helpdesk or a newer release makes the candidate inapplicable.
- Real request overlap. A single PHP worker, a reverse-proxy queue or any serializing layer
  makes a negative result **NOT_TESTABLE**, not a negative.
- A transactional database engine that honours row locks. The fixed-build control depends
  on it.
- A local mail capture to obtain the invitation link. Third-party mailboxes are never used.
- A public advisory is intelligence, not evidence about any BB Hunter target.

## Overlap with historical Research Partners records

- **RC-XIXI v2**: falsifier 4 and negative control 4 already require counting actual
  effects after a single-use operation and distinguishing a cached response. The overlap
  is **partial**. What this candidate adds is the concurrency harness control, the
  differential between the fixed and unfixed builds, and the atomic-consumption invariant
  for a credential-setup capability.
- **RC-XIXI v1**: no material overlap.
- Reviewer question: does this add decision value beyond v2? If not, REJECT as a duplicate.

## Can the experiment distinguish a real violation from legitimate behaviour?

| Observation | Interpretation |
|---|---|
| Harness control (N invites, N concurrent) fails | NOT_TESTABLE: no overlap was proven |
| 1.8.247: more than one setup commit or session for one invite, with the harness proven; 1.8.248: exactly one | Consistent with the documented race. It is still a localhost observation that needs independent validation |
| 1.8.247: exactly one commit, the others return 404, with the harness proven | Not reproduced under this configuration |
| A sequential second submission also succeeds on 1.8.247 | Different root cause (missing single-use enforcement). Reclassify |
| Extra sessions trace to normal login, not setup submissions | Benign |

The pair of builds is the main discriminator. A result from a single build is weak.

## Proposed authorized local experiments (not executed)

E1 positive single redemption. E2 sequential double redemption. E3 harness control with N
distinct invites. E4 N-way concurrent redemption on one invite, run on both builds.
E5 expired or mismatched `invite_sent_at`. Each runs on an operator-authorized localhost
build from upstream tags, with disposable test identities. Effects are counted, never
retained. The database is dropped afterwards. **No FreeScout instance was built or
contacted in this session.**

## Evidence classification

| Layer | Content |
|---|---|
| Public vulnerability intelligence | claims 0, 1, 4 and 7 (vendor commit, ancestry, unresolved advisory) |
| Reviewed research hypothesis | none until an independent approval exists |
| Actual experiment observation | none |
| Independently confirmed mechanism | none. The vendor statement is not independent confirmation |
| Verified reusable knowledge | none |

## Author's adversarial notes

- Claim 0 depends on the vendor commit citing the advisory ID, not on the advisory text.
- The fixed version comes from git ancestry and could differ from the advisory's patched version.
- `isInviteExpirationValid` decrypts `invite_sent_at` with the stored password hash as the key.
  Once the first redemption changes the password, a sequential second redemption should fail.
  That makes E2 a strong control. Whether the pre-fix path made this check at the same point
  is **unverified**; the reviewer should confirm it.

## Reviewer checklist

- [ ] Recompute the canonical SHA-256 and confirm it equals `7860ff568cb28f7804eaf73a7e0414c1cd6de88ddeee549e9722909c6d04d10a`.
- [ ] Open each DOCUMENTED source and confirm that the wording is supported.
- [ ] Confirm that no INFERRED, ANALOGY or UNKNOWN text is presented as evidence.
- [ ] Decide whether the overlap with RC-XIXI v2 leaves enough independent decision value.
- [ ] Confirm that the controls discriminate and that nothing needs a live target or real credentials.
- [ ] Record APPROVE or REJECT with a reason through `git-review` under the reviewer role only.
