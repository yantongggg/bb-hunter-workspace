# Workflow Web LAN exposure PoC

This isolated PoC demonstrates that the local observability server used by the
Workflow CLI is presented as a `localhost` UI but `@workflow/web` does not set a
listener hostname. Its `srvx` dependency therefore binds to all interfaces.
The RPC route has no authentication and exposes both read and mutation methods.

The harness uses only a temporary local filesystem-backed Workflow world. It
does not contact Vercel production, use real credentials, or retain test data.

## Run

Requirements: Node.js 22+ and one non-loopback IPv4 interface.

```sh
npm ci
npm run poc
```

Expected evidence:

- the server binds to `::` or `0.0.0.0`, not a loopback address;
- a request sent to the host's non-loopback address without cookies or an
  `Authorization` header reads the private workflow canary;
- a deliberately invalid bearer token is ignored rather than rejected;
- an unauthenticated LAN request changes the victim run from `running` to
  `cancelled`;
- the temporary world is removed during cleanup.

The documented warning for intentionally self-hosting `@workflow/web` is not
the claimed defect. The narrower issue is that the CLI's local UI advertises a
`localhost` URL while the underlying server silently listens on every network
interface, extending the unauthenticated trust boundary to LAN peers.
