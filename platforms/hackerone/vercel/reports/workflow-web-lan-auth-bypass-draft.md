# Workflow CLI Local Dashboard Exposed to LAN by Default, Allowing Unauthenticated Run Inspection and Cancellation

**Submission status:** not submitted. Requires researcher approval.

**Asset:** `vercel/workflow` (`workflow` CLI and `@workflow/web`)

**Affected versions tested:** `workflow@5.2.3`, `@workflow/cli@5.0.6`,
`@workflow/web@5.0.6`

**Current release commit:** `d9bcbf62d39a61eac070ca67111b90c425e04d05`

**Affected source:**

- <https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/cli/src/lib/inspect/web.ts#L8-L16>
- <https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/cli/src/lib/inspect/web.ts#L86-L96>
- <https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/web/server.js#L28-L55>
- <https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/web/app/routes/api.rpc.tsx#L36-L68>
- <https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/web/app/routes/api.rpc.tsx#L78-L113>

**Candidate severity:** Medium (network-adjacent, unauthenticated workflow data
read and state mutation while the local UI is running)

**Program class:** Open Source — Tier 1 (Vercel Workflow)

**PoC artifact:** `workflow-web-lan-auth-bypass-poc.zip`

**PoC SHA-256:**
`0712ddf35d47742ab582d4e339bcc76e31f4540d2f3e499f27691367061f7cb3`

## Summary

Running the published CLI's local observability UI advertises a
`http://localhost:<port>` URL, but the server does not pass a hostname to
`srvx`. `srvx` consequently listens on the unspecified address (`[::]` on the
tested host), exposing the UI and its unauthenticated RPC route on every network
interface.

A network peer that can reach the development host can call read methods such
as `fetchRun` and mutation methods such as `cancelRun`, `bulkCancelRuns`,
`recreateRun`, `reenqueueRun`, `wakeUpRun`, and `resumeHook`. The server does not
distinguish a request with no credentials from one carrying an invalid bearer
token.

The claim is deliberately narrower than the documented self-hosting behavior.
The README warns that an intentionally self-hosted dashboard needs an external
authentication layer. The defect here is that the CLI describes and opens a
local `localhost` UI while silently expanding reachability to every interface.

## Security invariant

A development UI represented as a localhost service must bind only to loopback
unless the user explicitly opts into remote exposure. Any remotely reachable
control plane must authenticate read and mutation operations.

## Preconditions

- The victim runs `workflow web`, `workflow inspect --web`, or an equivalent
  local standalone UI path.
- The attacker can reach a network interface on the victim host while the UI
  is running, for example from the same untrusted LAN.
- Host firewall policy does not separately block the selected port.

No victim browser interaction with an attacker site, workflow identifier,
credential, or prior account access is required.

## Isolated reproduction

The attachment creates a temporary local filesystem-backed Workflow world with
a random private workflow canary and a running workflow. It starts the real
published `@workflow/web@5.0.6` server, discovers a non-loopback IPv4 address,
and sends RPC requests to that address. It never contacts Vercel production.

```bash
unzip workflow-web-lan-auth-bypass-poc.zip
cd workflow-web-lan-auth-bypass
npm ci
npm run poc
```

The PoC verifies all of the following:

1. The listener is bound to `::` or `0.0.0.0`, not loopback.
2. An RPC request with neither cookies nor `Authorization` reads the private
   workflow canary over the host's non-loopback address.
3. A request with an intentionally invalid bearer token is still accepted.
4. An unauthenticated network request changes the victim run from `running` to
   `cancelled`.
5. The server, local world, and temporary data directory are cleaned up.

The same state change was also reproduced through the actual published
`workflow@5.2.3` executable. In that run, CLI output simultaneously reported:

```text
@workflow/web server listening on http://[::]:58846/
[Success] Web UI server started on port 58846
[Info] Web UI available at: http://localhost:58846?resource=run
```

An unauthenticated request to the host's LAN address then returned HTTP 200 and
changed the run from `running` to `cancelled`.

## Expected versus actual

- **Expected:** the local UI listens on `127.0.0.1` / `::1`; remote exposure
  requires an explicit host flag and a prominent authentication warning.
- **Actual:** the CLI advertises localhost, while `srvx` binds `[::]`; the RPC
  accepts unauthenticated and invalidly authenticated requests from a
  non-loopback interface.

## Root cause

The CLI constructs and displays a localhost URL, then calls
`@workflow/web/server.startServer(webPort)`. `startServer()` passes only `port`
and handlers to `serve()`. `srvx@0.12.8` documents its unspecified-host default
as all interfaces and warns callers to set `hostname: "localhost"` for services
that should not be network exposed.

The RPC route dispatches directly to privileged server-side handlers without an
authentication, origin, or capability check. This is especially consequential
because the handler table mixes observability reads with state-changing
operations.

## Demonstrated impact

The two-principal local fixture proves both confidentiality and integrity
impact. A peer with no credential and no initial Workflow access recovered the
victim's private workflow name and cancelled a running workflow. The victim's
independent storage read confirmed the state transition.

The PoC does not claim internet-wide reachability, cloud credential theft, or
production Vercel project impact. Those outcomes depend on network topology and
the backend selected by the victim.

## Controls and false-positive review

- Exact latest published versions were installed from npm.
- A fresh random run identifier and private canary were generated each run.
- Requests were sent to a real non-loopback interface, not merely localhost.
- No cookie or authorization header was present in the primary attack request.
- A deliberately invalid bearer token was accepted, confirming that an unseen
  token gate was not responsible for the result.
- State was read independently from the victim's world before and after the
  remote RPC.
- The standalone harness passed three consecutive source runs; the actual
  `workflow@5.2.3` command path independently reproduced the cancellation.
- A fresh extraction of the final ZIP passed the same read, invalid-token, and
  cancellation checks.
- Public issue and advisory searches found the separate self-hosting credential
  concern in issue #594 and the predictable webhook-token advisory, but no
  report for the CLI localhost/all-interface mismatch. Internal duplicates are
  still possible.

## Suggested remediation

Bind the CLI-launched server explicitly to loopback, preferably
`hostname: "127.0.0.1"` with equivalent IPv6 loopback support. If remote access
is desired, require an explicit `--host` opt-in and display the effective bind
address and unauthenticated-access warning.

Defense in depth should also protect mutation RPCs with an unguessable,
process-local capability or authenticated session, reject invalid credentials,
and validate browser origins. Add regression tests that connect through both
loopback and a non-loopback interface and verify the latter is refused by
default.

## Evidence status and limitations

**End-to-end locally verified OSS candidate.** The read and cancellation paths
were reproduced against current published packages with independent storage
confirmation. The principal remaining acceptance risk is whether the program
classifies the documented lack of authentication as covering this surprising
CLI bind behavior. The report explicitly distinguishes the two. No HackerOne
submission has been made.

Evidence transcript: `runs/20261029T073000Z-workflow-web-lan/README.md`.
