# Workflow Web LAN exposure evidence

- Date: 2026-10-29
- Target: `vercel/workflow`, current published packages
- Traffic: localhost and researcher-owned host interfaces only
- Real credentials: none
- Vercel production traffic: none

## Principals and invariant

- Victim owns a temporary local Workflow world and starts the normal CLI web UI.
- Attacker has no Workflow credential and reaches only a non-loopback address on
  the same test host.
- Invariant: a UI advertised as localhost must not grant network peers read or
  mutation authority.

## Versions

- `workflow@5.2.3`
- `@workflow/cli@5.0.6`
- `@workflow/web@5.0.6`
- `@workflow/world@5.0.5`
- `@workflow/world-local@5.1.2`
- release commit `d9bcbf62d39a61eac070ca67111b90c425e04d05`

## Independent observations

1. Direct current-package harness, three consecutive runs:
   - listener address: `[::]`;
   - LAN RPC without cookie or Authorization: HTTP 200;
   - random private workflow canary recovered: true;
   - invalid bearer token rejected: false;
   - unauthenticated `cancelRun` succeeded: true;
   - independent victim state: `running` -> `cancelled`.
2. Actual `workflow@5.2.3` executable:
   - server log: `listening on http://[::]:58846/`;
   - CLI user-facing log: `http://localhost:58846?resource=run`;
   - unauthenticated cancellation through `192.168.100.72`: HTTP 200;
   - independent victim state after request: `cancelled`.
3. Final standalone ZIP:
   - SHA-256:
     `0712ddf35d47742ab582d4e339bcc76e31f4540d2f3e499f27691367061f7cb3`;
   - fresh extraction and `npm ci && npm run poc`: passed.

Each harness run generated a fresh run identifier and canary. The processes and
temporary data were closed and removed after the checks.

## False-positive boundary

The upstream README expressly warns that intentionally self-hosted deployments
have no authentication. That disclosed behavior is not the candidate. The
candidate is the local CLI path's localhost representation combined with an
implicit all-interface bind. The remaining policy risk is that maintainers may
consider the self-hosting warning broad enough to cover the CLI behavior.

## Verdict

Manual validator: **likely / submission-reviewable**. Confidentiality and
integrity impact are independently reproduced. No submission was made.
