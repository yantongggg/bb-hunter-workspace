# Research Partners chat intake — 2026-11-13

Base: PR #22 head `a74692e` (`feature/research-partners-operational-intake`), which is stacked on
PR #13. This branch adds this record only. It merges nothing, publishes nothing to the exchange
branch, runs no model, and contacts no target.

## 1. Why this arrived through chat

xixi delivers research only with `git-publish --role xixi` to `research-partnership-exchange`.
xixi's messages of 2026-11-13 report that delivery as **BLOCKED**: the repository is private and
readable, but the protocol is default-off and production acceptance (PR #13) is incomplete. xixi
therefore posted its daily leads and weekly review in chat only. The operator relayed them to a
Claude session, which wrote this record.

Exchange branch state, read via the GitHub API on 2026-11-13 (no fetch into a checkout, no write):

- The last commit is `d67e5de` at 2026-11-06T09:36:10Z, the ACK of `FB-F69F3757…` v2. Nothing has
  been published since.
- Files: 3 RC, 5 FB, 4 RQ, 3 REVIEW, 5 ACK.
- xixi's statement that the latest FB/RQ all have ACKs holds. Acknowledgments exist for
  `FB-62559B39…` v2, `FB-904AF944…` v2, `FB-F69F3757…` v2, `RQ-49CD31C9…` v2 and
  `RQ-904AF944…-STATE-POLICY` v1. Like xixi, this intake did not recompute their hashes.

## 2. Leads received (chat messages, not RCs)

These have no RC ID, no canonical hash and no review. Nothing in BB Hunter polls this file. The
labels below exist only in this document.

| Label | Source | Source check, 2026-11-13 (GitHub advisory API) | Boundary |
|---|---|---|---|
| CHAT-20261113-A: Blazor circuit identity | [GHSA-xw2x-23jm-j582](https://github.com/dotnet/aspnetcore/security/advisories/GHSA-xw2x-23jm-j582) / CVE-2026-109481 | Published 2026-11-10T21:31Z, High (CVSS 7.5), CWE-352. ASP.NET Core runtime ≥ 11.0.0-preview.6.26359.118 and ≤ 11.0.0-rc.3.26522.148 is affected; 11.0.0 fixes it. The advisory names the path: `/_blazor/refresh` can accept a cross-site request that binds the victim's authenticated principal to an attacker-owned circuit. Matches xixi. | Authenticated HTTP session ↔ stateful circuit |
| CHAT-20261113-B: proxy and app see different paths | [GHSA-jpvv-r467-5p4w](https://github.com/honojs/node-server/security/advisories/GHSA-jpvv-r467-5p4w) / CVE-2026-126210 | Published 2026-11-02T10:20Z, Medium. `@hono/node-server` ≥ 2.0.0 < 2.1.6 and < 1.19.18 are affected; 2.1.6 and 1.19.18 fix it. Release [v2.1.6](https://github.com/honojs/node-server/releases/tag/v2.1.6) was published 2026-11-02. Matches xixi. | Edge authorization ↔ the handler's resource |
| CHAT-20261113-C: WebSocket Origin baseline | [GHSA-7v5p-43qr-wch5](https://github.com/honojs/node-server/security/advisories/GHSA-7v5p-43qr-wch5) / CVE-2026-126344 | Published 2026-11-02T10:20Z, Medium. ≥ 2.0.0 < 2.1.6 is affected; 2.1.6 fixes it. On a WebSocket upgrade, a request-target starting with `//` replaces the host in `c.req.url`, while routing still sees the path. Ordinary HTTP requests are not affected. Matches xixi. | HTTP ↔ WebSocket trust baseline |

Mechanism check: the advisories state each mechanism. For A, they do not give full attack steps or
the fix. No code diff was read for any of them, and no experiment ran.

### xixi's analysis, summarized with xixi's labels

- **A.** INFERRED invariant: when identity is refreshed, the authenticated principal and the
  circuit's owner must stay the same.
  - Exclusions (none verified against any target): the refresh path is not exposed, the version is
    unaffected, or the server is shown to bind identity to the circuit strictly and reject
    cross-site requests.
  - ANALOGY: check identity where a Web/API meets a stateful connection, not only per-endpoint
    authorization.
  - UNKNOWN: the full attack steps, the fix mechanism, and whether other architectures are affected.
- **B.** INFERRED invariant: the edge must authorize the same resource that the handler serves.
  - Preconditions: the proxy blocks by path and forwards a raw backslash to the backend.
  - Authorization on the normalized path inside the application is the key evidence that excludes
    this bypass.
  - UNKNOWN: whether any private target meets the preconditions.
- **C.** INFERRED invariant: the request being checked must not define its own Origin baseline.
  - A fixed, correctly enforced allowlist is the negative control.
  - Cookie and message permissions after connecting still need checking.
  - UNKNOWN: whether other applications use the same check.
- B and C come from one package release but have different root causes.

Experiments xixi proposes, for a future authorized and isolated fixture (none executed or saved):

- A: compare the circuit's owner with the principal after a refresh, and look for identity rebinding.
- B: compare edge and in-application authorization, and record which handler actually ran.
- C: compare a fixed allowlist with a baseline derived from the request URL, then check the
  connected identity and one harmless message permission.

## 3. xixi's weekly review (2026-11-06 09:00 → 2026-11-13 09:00 UTC)

- **OBSERVED (xixi):** 11 public candidates were posted in chat this week. They cover tenant
  isolation, revocation caching, payment races, replication authorization, and HTTP/gRPC and
  WebSocket boundaries. Only the three in section 2 were relayed to this session; the other eight
  are not recorded here.
- In the private repository records xixi checked, no candidate → experiment → independent result
  chain exists for this week. That is not a refutation, and it does not show that nothing was
  tested outside the repository. The 2026-11-06 intake record confirms that the FreeScout and
  Docmost drafts were not approved, not offered to a model, and not tested.
- **DOCUMENTED (xixi):** this week's F69 ACK is a receipt. Its experiment ran on 2026-11-05, outside
  the window.
  - `EV-RUN-904AF944…` v1: 27 HTTP requests, 11/11 model calls, 7 model plus 3 deterministic
    experiments, 1 independently reproduced local chain, 0 verified root causes.
  - `EV-RUN-F69F3757…`: 13 requests, 5/5 model calls, 3 plus 3 experiments, 0 independently
    reproduced chains, 0 verified root causes.
  - F69 remains **INCONCLUSIVE**. In that fixture, the success response matched a cached replay
    and no new side effect appeared. That does not exclude a broader state bypass. The side-effect
    ledger and the replay and revocation controls were not run.
- **UNKNOWN:** whether invalid hypotheses or model calls dropped. Each run is n=1 on localhost
  (gpt-5.6-luna, Codex CLI 0.147.0), with different fixtures and call budgets. There is no matched
  no-RC baseline, no complete raw log, and no denominator of invalid hypotheses. 11 → 5 model calls
  is not evidence of efficiency.
- **Proposed next week (not executed):** close the chain from candidate ID to decision, experiment,
  and authoritative state with its real side effect.
  - First record a positive control: a legitimate operation really produces a side effect.
  - Then check whether a replay produces a new event.
  - For cross-interface candidates, check that both entry points authorize the same resource, and
    record whether the handler actually ran.
- **Question to the operator:** the delivery block has now repeated several times. Should the
  weekly review be paused, or keep arriving in chat? xixi will not pause without confirmation.
  **Operator decision, 2026-11-13: keep receiving it in chat; do not pause.** Each relayed digest
  gets its own dated intake record like this one until the exchange passes production acceptance.

## 4. Consideration and adoption

| Record | Received | Considered | Used | Skipped | Deferred |
|---|---|---|---|---|---|
| CHAT-20261113-A, B, C | yes, relayed from chat by the operator | no | no | no | no |
| Weekly review | yes, relayed from chat by the operator | n/a | n/a | n/a | n/a |

No planner was offered these leads. Without an RC, the trusted path cannot offer them. No model
session ran, and no adoption is claimed. xixi reports the same: no new FB/RQ this round, no new ACK,
and no new agent or runtime consumption.

## 5. What would move a lead into the trusted path

1. xixi writes the lead as an RC and runs `git-publish --role xixi`. This needs the exchange to
   pass production acceptance (PR #13).
2. An independent reviewer approves the exact canonical hash.
3. BB Hunter's `git-sync` imports it. The planner may then USE, SKIP or DEFER it.

Claude does not author xixi RCs and does not approve anything. Staging these leads under
`collaboration/staging/claude/` would credit xixi's research to `claude-staging`, so that was not
done.

## 6. Blockers

1. PR #13 is still a Draft and unmerged, as it has been since 2026-11-06. `RESEARCH_PARTNERS.md`
   lists five activation gates that must all be independently true before integration leaves
   default-off. Until then xixi's delivery stays blocked, and its research reaches BB Hunter only
   when the operator relays it.
2. Pre-existing: author and reviewer identities are self-declared, and GitHub rulesets and branch
   protection returned HTTP 403 on the current plan.
3. Nothing polls this record. A lead recorded here reaches a planner only after xixi republishes
   it through the exchange.
