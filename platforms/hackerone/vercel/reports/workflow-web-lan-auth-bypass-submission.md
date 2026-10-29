# HackerOne submission fields — Workflow LAN exposure

## Title

Workflow CLI local dashboard binds to all interfaces, allowing unauthenticated LAN inspection and run cancellation

## Description

## Summary

The local observability dashboard launched by the published Workflow CLI is presented to the user as `http://localhost:<port>`, but `@workflow/web` starts `srvx` without specifying a hostname. On the tested stable release, the server therefore binds to the unspecified address (`[::]`) and is reachable through the host's non-loopback network interfaces.

The dashboard RPC route has no authentication and exposes both read and state-changing handlers. A network-adjacent attacker can access the victim process's configured Workflow world. The attached isolated PoC demonstrates an unauthenticated LAN client reading a private workflow canary and changing a victim-owned run from `running` to `cancelled`.

## Steps To Reproduce

Requirements: Node.js 22+ and a machine with a non-loopback IPv4 interface.

1. Download and extract the attached `workflow-web-lan-auth-bypass-poc.zip`:

   ```bash
   unzip workflow-web-lan-auth-bypass-poc.zip
   cd workflow-web-lan-auth-bypass
   ```

2. Install the exact locked dependencies:

   ```bash
   npm ci
   ```

3. Run the PoC:

   ```bash
   npm run poc
   ```

4. Observe that the server reports an all-interface listener such as:

   ```text
   @workflow/web server listening on http://[::]:<port>/
   ```

5. The PoC sends requests through the host's non-loopback IPv4 address, not through `localhost`. It prints JSON confirming:

   ```json
   {
     "victimStatusBefore": "running",
     "unauthenticatedLanReadHttpStatus": 200,
     "unauthenticatedLanReadSucceeded": true,
     "unauthenticatedLanReadRecoveredCanary": true,
     "invalidAuthorizationReadSucceeded": true,
     "unauthenticatedLanCancelHttpStatus": 200,
     "unauthenticatedLanCancelSucceeded": true,
     "victimStatusAfter": "cancelled",
     "victimRunWasCancelled": true
   }
   ```

The victim's local Workflow storage is read independently before and after the network request, confirming the `running` to `cancelled` state transition. The temporary server and data directory are cleaned up automatically.

## Proof of concept

Attachment: `workflow-web-lan-auth-bypass-poc.zip`

SHA-256:

```text
0712ddf35d47742ab582d4e339bcc76e31f4540d2f3e499f27691367061f7cb3
```

The attachment uses only a temporary local filesystem-backed Workflow world, random canary data, and researcher-owned network interfaces. It does not contact Vercel production or contain real credentials.

The result was reproduced in three consecutive source runs, once from a fresh extraction of the final ZIP, and independently through the actual `workflow@5.2.3` executable. During the actual CLI reproduction, the same process printed both:

```text
@workflow/web server listening on http://[::]:58846/
[Info] Web UI available at: http://localhost:58846?resource=run
```

An unauthenticated request to the LAN address then cancelled the running workflow.

## Supporting Material/References

- CLI constructs and displays a localhost URL: https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/cli/src/lib/inspect/web.ts#L8-L16
- CLI invokes `startServer(webPort)`: https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/cli/src/lib/inspect/web.ts#L86-L96
- Web server omits the hostname passed to `serve()`: https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/web/server.js#L28-L55
- Unauthenticated RPC handler table, including `fetchRun` and `cancelRun`: https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/web/app/routes/api.rpc.tsx#L36-L68
- RPC dispatch without an authentication check: https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/web/app/routes/api.rpc.tsx#L78-L113

## Impact

While a developer has the local Workflow dashboard running, an unauthenticated network-adjacent attacker who can reach the development host can use the victim process's Workflow backend authority. The demonstrated attacker read a private workflow identifier/canary and cancelled a running workflow without possessing a cookie, token, or prior Workflow access.

This creates both confidentiality and integrity impact for workflow data and execution. The attacker can first use the exposed read RPC to discover run identifiers and then invoke the exposed cancellation operation. The demonstrated scope is a reachable LAN peer while the dashboard is active; this report does not claim internet-wide reachability, production Vercel compromise, or credential theft.

## Additional information

### Security boundary and documented behavior

The `@workflow/web` README warns that intentionally self-hosted deployments do not include authentication and should be placed behind an external authentication layer. That documented self-hosting behavior is not the issue claimed here.

The narrower issue is the CLI's default local-dashboard behavior: it constructs, opens, and displays a `localhost` URL, but the underlying server silently listens on every interface. A user choosing a local observability UI is therefore not informed that unauthenticated network peers receive the same backend authority.

### Root cause

`@workflow/cli` calls `@workflow/web/server.startServer(webPort)`. `startServer()` passes a port and request handlers to `srvx.serve()` but no hostname. `srvx@0.12.8` consequently binds to all interfaces. The RPC route then dispatches read and mutation methods without authentication or a process-local capability.

### Suggested remediation

- Bind the CLI-launched dashboard explicitly to loopback by default.
- Require an explicit `--host` option before listening on non-loopback interfaces.
- Display the effective bind address and a prominent warning when remote access is enabled.
- Protect mutation RPCs with a process-local unguessable capability or authenticated session.
- Add regression tests proving that the dashboard is reachable through loopback but refused through a non-loopback interface by default.

## Affected URL

https://github.com/vercel/workflow/blob/d9bcbf62d39a61eac070ca67111b90c425e04d05/packages/web/server.js#L28-L55

## Affected Version(s)

workflow@5.2.3; @workflow/cli@5.0.6; @workflow/web@5.0.6
