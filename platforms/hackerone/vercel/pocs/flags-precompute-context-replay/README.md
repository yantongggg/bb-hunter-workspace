# Flags SDK precompute context-replay PoC

This local-only fixture demonstrates that a valid precomputation code created
for one flag group is accepted and reinterpreted by a different flag group that
uses the same application-wide `FLAGS_SECRET`.

## Run

Requires Node.js 22 or newer.

```bash
npm ci
npm run poc
```

The PoC starts an ephemeral loopback HTTP server with two routes. The public
route supplies a legitimately signed code for `public-banner=on`. The preview
route normally decodes its own code as `release-channel=stable`. Replaying the
public code in the preview route makes the SDK decode the same signed byte as
`release-channel=internal-preview` and returns a private synthetic canary.

Controls prove that a code signed with the wrong secret and a modified code are
both rejected. No external service, Vercel deployment, real credential, or
third-party data is used.
