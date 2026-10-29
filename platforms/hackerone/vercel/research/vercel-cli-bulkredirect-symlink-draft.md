# Draft — prebuilt bulk redirects follow directory symlinks outside project root

**Submission status:** not submitted. Requires researcher approval.

**Asset:** Vercel CLI / `@vercel/client`

**Affected stable versions tested:** `vercel@58.4.4`, which contains
`@vercel/client@18.2.3`

**Affected source:**

- <https://github.com/vercel/vercel/blob/84878e532142f0ac584953695658b324eb9e5b80/packages/client/src/utils/index.ts#L393-L435>
- <https://github.com/vercel/vercel/blob/84878e532142f0ac584953695658b324eb9e5b80/packages/client/src/utils/index.ts#L288-L339>

**Candidate severity:** Medium (conditional local file disclosure/upload)

**PoC artifact:** `vercel-cli-symlink-upload-poc.zip`

**PoC SHA-256:**
`55d5227b8ae3858758155df674d97bcee0abc4ea38fe85fc8a1708fb52ee7045`

## Summary

During `vercel deploy --prebuilt`, a `bulkRedirectsPath` directory is validated
with a lexical `path.relative()` check. The code then calls `fs.stat()`, which
follows symlinks, and recursively enumerates the resulting directory. An
in-project symlink can therefore point outside the deployment root and cause
arbitrary readable files in the target directory to be hashed and uploaded
under apparently in-root deployment paths.

Ordinary deployments intentionally preserve symlinks without following them.
The bypass is specific to the special bulk-redirect inclusion path.

## Security impact

An attacker who can supply a malicious checkout/configuration consumed by a CI
or release job that runs `vercel deploy --prebuilt` can cause files outside the
project root to be uploaded to Vercel. If deployment source is public (or the
attacker otherwise has legitimate read access to that deployment's source),
this can disclose CI runner files that were never intended to be deployment
inputs.

The strongest demonstrated fact is unintended out-of-root read followed by an
actual `/v2/files` upload to an isolated mock Vercel API. The report should not
claim universal remote disclosure: source is protected by default, and
exploitability depends on the victim workflow and source visibility/access.

## Root cause

In `packages/client/src/utils/index.ts`, the code:

1. constructs `bulkRedirectsFullPath`;
2. validates only its lexical relative path;
3. uses following `stat()` to identify a directory;
4. recursively calls `readdir()` on that directory.

When the initial path is a symlink to an outside directory, `stat()` reports the
target as a directory and `fs.readdir()` enters it. Child paths such as
`<project>/redirects/canary.txt` are no longer symlinks themselves, so
`hashes()` reads their content normally.

## Reproduction

The retained isolated fixture is:

- `/Users/claw/bb/vercel-cli-bulkredirect-audit/project`
- `/Users/claw/bb/vercel-cli-bulkredirect-audit/outside/canary.txt`
- `project/redirects -> ../outside`
- published-package PoC:
  `/Users/claw/bb/vercel-cli-published-audit/repro.mjs`

Run:

```bash
cd /Users/claw/bb/vercel-cli-published-audit
npm install --ignore-scripts
node repro.mjs
```

Observed output:

```json
{
  "package": "@vercel/client@18.2.3",
  "expectedSha": "62c8f324631a2926ea0be9f04501a4cb28b34eee",
  "vulnerableMatch": [
    {
      "path": "redirects/canary.txt",
      "size": 27,
      "mode": 33188,
      "sha": "62c8f324631a2926ea0be9f04501a4cb28b34eee"
    }
  ],
  "normalMatch": [],
  "directTraversalMatch": []
}
```

The canary SHA is calculated independently from the outside file. Matching it
in the deployment inspection proves the outside content was read and selected
for upload, rather than merely listing the symlink.

### End-to-end upload confirmation

`e2e-upload.mjs` calls the published package's real `createDeployment()` entry
point. A localhost mock implements the deployment handshake, requests the
canary digest, and captures the subsequent `/v2/files` request body.

```bash
cd /Users/claw/bb/vercel-cli-published-audit
node e2e-upload.mjs
```

Observed:

```text
advertised path: redirects/canary.txt
uploaded digest: 62c8f324631a2926ea0be9f04501a4cb28b34eee
uploaded bytes equal canary: true
upload count: 1
```

This confirms the actual network-upload path with exact byte equality, not only
hash preparation. The endpoint and authorization header were confined to the
localhost fixture.

### Sibling path: `.vc-config.json` `filePathMap`

The same canonicalization defect bypasses the newer `filePathMap` containment
work when a mapped path has an in-root symlink as its parent. The isolated
fixture maps `secret.txt` to
`.vercel/output/escape/canary.txt`, where `escape` points outside the project.
The published package uploaded the exact outside bytes under that advertised
in-root path:

```text
canary sha256: 5da9ecf8f4348cb203dfeb71e3fedb8c28d59e14
uploaded bytes equal canary: true
```

Replay:

```bash
cd /Users/claw/bb/vercel-cli-published-audit
node filepathmap-repro.mjs
node filepathmap-e2e-upload.mjs
```

This is reported as a variant of the same root cause, not inflated into a
second bounty claim.

## Controls

1. The same directory with `prebuilt: false` does not contain the canary SHA;
   the normal path hashes only the literal symlink target `../outside`.
2. `bulkRedirectsPath: "../outside"` is rejected by the lexical traversal
   check and has zero canary matches.
3. Source-based tests against the stable tag passed all three assertions.
4. Upstream `main` commit `84878e532142f0ac584953695658b324eb9e5b80`
   still uses the same `stat()` followed by recursive `readdir()` sequence.
5. The actual upload handshake was reproduced twice, once for the
   bulk-redirect entry point and once for the `filePathMap` parent-symlink
   variant, with exact byte comparison at the mock API boundary.

## Suggested remediation

Canonicalize both the project root and candidate path with `realpath()` before
enumeration, then reject unless the candidate equals the root or begins with
`root + path.sep`. Apply the same containment validation to every recursively
enumerated child and fail closed on symlink races. Alternatively, use `lstat()`
and reject any symlink in the bulk-redirect path or descendants.

Add tests for:

- directory symlink to an outside directory;
- nested symlink escape inside an otherwise real directory;
- file symlink to an outside file;
- direct `..` traversal;
- safe in-root directory and file cases;
- race-resistant containment at file-open time.

## Duplicate review

Public searches of Vercel issues, pull requests, HackerOne disclosures, and web
results found no report for `bulkRedirectsPath` directory symlink traversal.
Internal duplicates cannot be ruled out.

## Submission readiness

The standalone ZIP independently proves the out-of-root read and exact HTTP
upload against the published stable package, including negative controls. It
does **not** yet prove a realistic non-privileged attacker can both influence
the victim deployment input and retrieve the uploaded bytes. Under Vercel's
current requirement for end-to-end attacker impact, this report should not be
submitted until that final boundary is demonstrated without relying on a
pre-privileged attacker or an unrealistic malicious-upstream assumption.

## Regression notes

The focused source fixture passed 3/3 tests. The independently installed
published package PoC passed. A full `@vercel/client` regression run was
attempted but could not complete because this detached monorepo checkout lacked
the built `@vercel/python-analysis/dist/index.cjs`; 6 unrelated tests passed
before dependency-loading failures. No target source code remains modified.
