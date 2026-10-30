# Vercel CLI prebuilt symlink upload — isolated technical PoC

This PoC runs the published `@vercel/client@18.10.1` deployment client against a
localhost mock API. It generates all fixtures at runtime and demonstrates two
paths sharing one canonicalization root cause:

1. `bulkRedirectsPath` follows an in-project directory symlink outside the
   project root.
2. A function `filePathMap` follows an in-project parent symlink outside the
   project root.

For each path, the real `createDeployment()` flow advertises an apparently
in-root file, receives a `missing_files` response, and uploads the exact bytes
of the out-of-root canary through `/v2/files`.

The bulk-redirect case also verifies two negative controls: an ordinary
non-prebuilt scan does not hash the outside bytes, and a direct
`../outside` value does not bypass lexical containment.

## Run

Prerequisites: Node.js 20+ and npm.

```bash
npm ci
npm run poc
```

Success exits zero and prints JSON with all boolean checks set to `true`.
Everything stays on `127.0.0.1`; no Vercel service, account, deployment, or
credential is used.

The Linux-only CI-chain fixture additionally proves the missing impact link
with a fake credential:

```bash
docker run --rm -v "$PWD:/audit" -w /audit \
  -e VERCEL_TOKEN=BB_FAKE_VERCEL_TOKEN_local_canary \
  node:24-bookworm npm run poc:ci-chain
```

It models a lower-trust build artifact containing only a `/proc/self` symlink,
then runs the credential-bearing deploy client. The localhost mock captures the
uploaded environment bytes, reconstructs the function according to the
uploaded `filePathMap`, and invokes that function locally. It logs only boolean
assertions and byte counts, never the captured environment.

## Reporting limitation

The CI-chain artifact proves the technical split build/deploy credential leak,
but this candidate should **not** be submitted. Vercel's public fix PR #17211
explicitly documents that `filePathMap` symlink escape was left unblocked and
links the already-handled HackerOne report 3847792 for the same secret
reintroduction boundary. Treat this as regression evidence with high duplicate
or known-risk probability, not as a new bounty claim.
