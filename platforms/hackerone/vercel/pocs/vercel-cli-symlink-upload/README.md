# Vercel CLI prebuilt symlink upload — isolated technical PoC

This PoC runs the published `@vercel/client@18.2.3` deployment client against a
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

## Reporting limitation

This artifact proves an out-of-root read and actual upload. It does not by
itself prove that a non-privileged attacker can trigger the victim workflow and
subsequently retrieve the uploaded bytes. That final attacker-impact condition
must be established separately before submission.
