# Vercel HackerOne research

## Status

- Session: `S-20261029T024604`
- Selected as the first Web/API/network field target on 2026-10-29.
- State: `active-local-oss-audit`; live platform testing remains blocked
- Target traffic sent: none
- Credentials stored: none

Live account creation was attempted once with the confirmed alias on 2026-10-29.
Vercel returned: "The verification phone number has been temporarily blocked.
Please wait 12 hours and try again." No bypass or repeated verification was
attempted. The live-platform path is paused until the cooldown expires.

The active path is explicitly in-scope Tier-1 open source, reproduced locally
only. The audit has covered Nitro, flags, Vercel CLI, and Vercel Labs `skills`.
Nitro baseline:

- release: `v2.13.5` (latest stable on 2026-10-29)
- commit: `fe831f89301b9082603d07dd7b39554d1d597961`
- local checkout: `/Users/claw/bb/vercel-nitro-v2.13.5`
- baseline: build passed; 31 test files passed, 3 skipped; 627 tests passed,
  172 skipped

## Why this target

Vercel provides an unusually clean self-owned test boundary across its dashboard,
REST API, build pipeline, deployments, and edge network. The live program also
explicitly requires two researcher-owned accounts for cross-tenant testing and
permits security scanners up to 5 QPS. This matches the engine's identity,
state-transition, cleanup, and independent-validation controls.

## Live policy snapshot

Captured 2026-10-29. Re-check HackerOne before every active run; this file does
not grant authorization.

Platform scope includes:

- `vercel.com` and `*.vercel.com`;
- Vercel REST API and dashboard;
- `v0.dev` and `v0.app`;
- Vercel Sandbox;
- deployments in researcher-owned projects on `vercel.app`, `*.vercel.app`, and
  `*.vercel.live`.

Important boundary: arbitrary customer deployments on `*.vercel.app` are not
authorized. Only deployments belonging to the researcher's own projects may be
tested.

Rules relevant to this run:

- Register test accounts with the exact HackerOne email alias and keep that
  alias visible on the PoC accounts.
- Interact only with accounts, teams, projects, deployments, and data owned by
  the researcher.
- Cross-tenant tests require two self-owned accounts, attacker and victim.
- Stop after a single minimal confirmation if an unexpected foreign boundary is
  encountered. Never enumerate, retain, or exfiltrate foreign data.
- Stop immediately on personal data or secrets.
- Scanner ceiling is 5 QPS. Initial local ceiling will be 1 QPS with a bounded
  experiment budget.
- No destructive testing, denial of service, persistence, social engineering,
  or public disclosure.
- AI/tool output is only a lead; reports require a manually validated,
  independently reproducible, end-to-end PoC.

Canonical policy: <https://hackerone.com/vercel>

## Preconditions before target traffic

- [x] Exact HackerOne username recorded: `CiciC` (non-secret).
- [x] Exact HackerOne email alias confirmed: `CiciC@wearehackerone.com`
      (non-secret; no derived plus-aliases permitted without separate confirmation).
- [ ] Account A created with that alias.
- [ ] Account B is a second self-owned test identity permitted by the program.
- [ ] Each account has an isolated team, project, and harmless deployment.
- [ ] Per-host rate limiter configured to 1 QPS.
- [ ] Authentication material supplied through local secret storage or an
      already logged-in browser, never Git or chat.

## Initial actor/resource model

Actors:

- A: attacker-role self-owned account and team.
- B: victim-role self-owned account and team.
- A/B API tokens with the least privilege available.

Resources:

- accounts, sessions, teams, memberships, roles, and invitations;
- projects, deployments, deployment aliases, and build artifacts;
- environment variables and secret metadata (use harmless canary values only);
- domains, DNS configuration, certificates, and edge/network routing;
- logs, functions, storage bindings, integrations, webhooks, and async jobs;
- Vercel Sandbox instances, snapshots, egress rules, and credential brokering if
  available to the self-owned fixtures.

## Initial hypotheses

These are untested inferences, not findings.

1. A resource identifier may be authorized against the wrong team when an API
   request contains both a team selector and a project/deployment identifier.
2. A revoked or downgraded team member may retain access through an API token,
   deployment URL, async job, log stream, or cached edge capability.
3. Moving, aliasing, or redeploying a project may leave ownership or secret
   provenance bound to its prior team/state.

Every experiment must use a valid baseline, change one variable, verify the
persisted state, run a negative control, and clean up all created resources.

## Nitro local audit

Known/duplicate exclusions include the published 2026 proxy-scope traversal and
protocol-relative redirect advisories. They may inform variant tests but cannot
be reported as new findings.

Investigated leads:

1. ~~Route-rule matching and the final route/static handler may canonicalize an
   encoded path differently.~~ **Disproved for dynamic routes:** a local
   node-server fixture with route-scoped authentication middleware tested raw,
   percent-encoded dot/slash, doubled slash, and backslash variants. Every
   unauthenticated variant was either rejected or failed to reach the final
   handler. The target checkout remained clean.
2. ~~The development WebSocket proxy selects configured routes using a raw
   `startsWith(route)` check.~~ **Disproved as a vulnerability:** a local
   positive/negative-control fixture confirmed `/internal/ws-evil` is proxied,
   but the v2.13.5 documentation explicitly defines `devProxy` routes as prefix
   matches and the upstream unit tests intentionally require nested forwarding.
   The current website documents newer exact/`/**` semantics and is not evidence
   that the stable v2 behavior violates its stated contract.
3. ~~Cached responses replay `Set-Cookie`.~~ **Genuine behavior but not a new
   report:** it is already public in `nitrojs/nitro#3468`; the newer cache line
   documents and implements cookie stripping. Treat as duplicate/known.
4. Static files are served before user middleware. This was reproduced, but a
   file deliberately placed in `public/` has no defensible confidentiality
   expectation. No report without a distinct path that exposes non-public data.

The audit also pivoted to the in-scope `vercel/flags` release `flags@4.4.0`
(`0a9cecde4efbe05075b62d1ccad4855b7f743e30`) for JWE purpose separation,
access-proof validation, signed precompute serialization, provider credential
boundaries, and connected-project provenance.

## Flags SDK verified candidate

The latest stable `flags@4.4.0` signs precompute value/index bytes without
binding the signature to the ordered flag keys or option definitions. The same
valid code can therefore be reinterpreted under a different flag group that
uses the application's shared `FLAGS_SECRET`.

An isolated localhost fixture used the published package to create a genuine
code for `public-banner=on`. The public route accepted it normally. Replaying
the identical code into a second route changed that route from its legitimate
`stable-release` baseline to `release-channel=internal-preview` and returned a
private synthetic canary. A different secret and a one-character token change
were both rejected, proving this is cross-context replay rather than signature
forgery. Three consecutive runs and a clean ZIP extraction passed; the same
source remained on upstream main. No matching public issue or PR was found.

This is retained as a conservative **Low–Medium candidate**. Its real-world
impact depends on an application exposing multiple compatible precomputed flag
groups and an alternate variant with meaningful content or workflow impact.
It is not framed as an authentication primitive or account takeover. Draft:
`reports/flags-precompute-context-replay-submission.md`; standalone artifact:
`artifacts/flags-precompute-context-replay-poc.zip` (SHA-256
`300a20f159059d0496a140ed836a6452091eb1cf5cd2756e0a2db2d1f7048d8f`).

Neither lead is a finding without a reachable minimal application, positive and
negative controls, a concrete security invariant, and a check against published
advisories and intended routing semantics.

## Vercel CLI verified candidate

The latest stable Vercel CLI (`vercel@58.4.4`) includes
`@vercel/client@18.2.3`. A local, independently reproduced candidate exists in
the `--prebuilt` bulk-redirect upload path:

- `bulkRedirectsPath` is checked lexically with `path.relative()`;
- `fs.stat()` then follows an in-root directory symlink;
- recursive enumeration walks the symlink target outside the project root;
- `hashes()` reads those outside files as ordinary files and assigns them
  in-root deployment names such as `redirects/canary.txt`.

Evidence:

- exact canary SHA: `62c8f324631a2926ea0be9f04501a4cb28b34eee`;
- affected result: one match at `redirects/canary.txt`, size 27;
- the published package's real `createDeployment()` flow completed against an
  isolated localhost API and uploaded the exact outside canary bytes through
  `/v2/files`;
- normal non-prebuilt scan: zero canary matches and only the symlink text is
  hashed;
- direct `../outside` control: zero canary matches;
- a sibling `.vc-config.json` `filePathMap` path also escaped through an in-root
  parent symlink and uploaded a second exact canary; it is consolidated as the
  same canonicalization root cause, not counted as a second finding;
- the same code remains present on upstream `main` at commit
  `84878e532142f0ac584953695658b324eb9e5b80`;
- public searches found no issue/report describing this bulk-redirect symlink
  root cause.

This is a technically verified local-file inclusion/upload defect, currently
rated as a **Medium candidate**, not a confirmed bounty outcome. End-to-end
confidentiality impact depends on a realistic attacker-controlled checkout or
artifact being deployed with `--prebuilt` and the attacker obtaining the
uploaded source (for example, a project with public source/logs). No live
deployment was used. Draft report and isolated PoC are retained locally; no
HackerOne submission has been made.

## `skills` CLI verified candidate

Published `skills@1.7.4` and current upstream main
(`92a9a34ac3bf88e695e468b90c7bf32f163d32c8`) preserve credentials embedded in
non-GitHub HTTPS source URLs. A successful local-only install with a fake token
proved two sinks:

- the complete URL is printed by the `Source:` status line;
- the same URL is written verbatim into both `source` and `sourceUrl` in the
  project `skills-lock.json`, which the project documents as shareable project
  state.

GitLab documents credential-bearing HTTPS clone URLs for personal, deploy, and
CI job tokens, so the input form is reachable in ordinary private-repository
workflows. The first isolated reproduction used Git `insteadOf` to redirect the
URL to a researcher-owned local repository. A stronger two-principal smart-HTTP
fixture then proved end-to-end impact: unauthenticated and wrong-token attacker
clones were denied; after the victim ran published `skills@1.7.4`, the attacker
recovered the token only from the exposed project lock, cloned the protected
repository, and read its private canary. No real credential or external GitLab
request was involved. Public duplicate review found the separate issue #523
about automatic GitHub credential retrieval, but no matching lock/log
disclosure report.

This is a distinct credential-handling root cause and is retained as a
**Low–Medium candidate**. The complete chain passed four source runs and one
fresh-ZIP extraction run. Its explicit prerequisite is that a victim uses an
inline credential URL and shares the generated lock or CI output with a
less-privileged principal. Token permissions determine blast radius. Draft:
`reports/skills-credential-url-leak-draft.md`; standalone artifact:
`artifacts/skills-credential-e2e-poc.zip`. No submission has been made.

## Workflow CLI local UI verified candidate

The current published `workflow@5.2.3` package uses `@workflow/cli@5.0.6` and
`@workflow/web@5.0.6`. The CLI constructs and prints a localhost URL for its
local observability UI, but the web server omits a listener hostname. Its
`srvx@0.12.8` dependency therefore binds all interfaces (`[::]` on the test
host). The RPC route has no authentication and exposes both reads and mutations.

An isolated two-principal fixture sent requests through a real non-loopback
interface. With no cookie or Authorization header, the attacker-role client
read a random private workflow canary and changed a victim-owned run from
`running` to `cancelled`; victim storage independently confirmed the state
transition. A deliberately invalid bearer token was also accepted. Three
consecutive direct-package runs passed, and the actual `workflow@5.2.3`
executable independently reproduced the bind mismatch and cancellation.

The upstream README warns that intentionally self-hosted dashboards require an
external authentication layer. The candidate is intentionally narrower: the
CLI presents a localhost development service while silently exposing it to
network peers. It is retained as a **Medium candidate**. Draft:
`reports/workflow-web-lan-auth-bypass-draft.md`; standalone artifact:
`artifacts/workflow-web-lan-auth-bypass-poc.zip` (SHA-256
`0712ddf35d47742ab582d4e339bcc76e31f4540d2f3e499f27691367061f7cb3`).
No submission has been made.

## Latest regression results

- `skills` focused private-repository tests: 4/4 passed.
- `skills` type-check: passed.
- Full `skills` suite: 977/978 passed; the only failure was the distribution
  test's subprocess not finding a bare `pnpm` executable in this environment.
- Equivalent distribution build passed through `corepack pnpm build`, and the
  built CLI help command executed successfully.
- Both audited upstream checkouts were left without source modifications.

The canonical evidence gate was run for both candidates and refused to label
either a confirmed HackerOne finding because the current engine accepts only
its immutable Web/API case format and cannot ingest localhost OSS harness
transcripts. Manual false-positive review now rates the Skills chain `likely`
and submission-reviewable: current policy explicitly lists Skills as Tier 1,
and both the access denial and post-leak private read are demonstrated. Final
acceptance remains uncertain because the inline-credential and shared-lock
preconditions may reduce severity or be treated as user-managed secret
handling. The Vercel CLI candidate remains incomplete on attacker retrieval.
