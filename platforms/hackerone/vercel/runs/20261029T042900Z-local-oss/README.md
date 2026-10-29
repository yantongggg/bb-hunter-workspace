# Local OSS execution evidence — 2026-10-29

No Vercel production traffic was sent. All endpoints, repositories, tokens, and
files used by these experiments were local fixtures owned by the researcher.

## Vercel CLI upload boundary

Published package: `@vercel/client@18.2.3` (from `vercel@58.4.4`).

The mock deployment API requested the advertised digest and captured the actual
`/v2/files` upload body. The bulk-redirect fixture uploaded the exact bytes of
an out-of-root canary as `redirects/canary.txt`:

```text
canary sha256: 62c8f324631a2926ea0be9f04501a4cb28b34eee
uploaded digest: 62c8f324631a2926ea0be9f04501a4cb28b34eee
uploaded bytes equal canary: true
upload count: 1
```

The `.vc-config.json` `filePathMap` variant uploaded a second out-of-root
canary through an in-root parent symlink:

```text
advertised path: .vercel/output/escape/canary.txt
canary sha256: 5da9ecf8f4348cb203dfeb71e3fedb8c28d59e14
uploaded bytes equal canary: true
```

Replay:

```bash
cd /Users/claw/bb/vercel-cli-published-audit
node e2e-upload.mjs
node filepathmap-e2e-upload.mjs
node filepathmap-repro.mjs
```

## `skills` credential handling

Published package: `skills@1.7.4`. A fake token and Git's `url.*.insteadOf`
redirected a GitLab-looking URL to a local repository. Telemetry was disabled.
The CLI printed the complete credential-bearing URL and wrote it verbatim to
both `source` and `sourceUrl` in the project `skills-lock.json`.

```text
Source: https://oauth2:FAKE_CANARY_TOKEN@gitlab.example.com/company/platform/private-skills.git
skills-lock.json line 5 source: contains FAKE_CANARY_TOKEN
skills-lock.json line 6 sourceUrl: contains FAKE_CANARY_TOKEN
```

Replay fixture: `/Users/claw/bb/vercel-skills-credential-audit`. The token is a
non-secret canary and the Git operation resolves only to the local fixture.

### Two-principal impact confirmation

A later standalone fixture replaced the Git rewrite with a localhost smart-HTTP
repository protected by a random Basic-auth token. It established the complete
confidentiality chain:

```text
unauthenticated clone denied: true
wrong-credential clone denied: true
victim skills@1.7.4 install succeeded: true
terminal and both lock fields contained credential: true
attacker recovered exact credential from exposed lock: true
attacker clone with leaked credential succeeded: true
attacker read private canary: true
```

The chain passed four consecutive source runs and one fresh-ZIP extraction run,
each with a new token and canary. Artifact:

```text
artifacts/skills-credential-e2e-poc.zip
sha256 92f45c96e9b8d5e53f416f4e260a79df8eca9a51d1cc3633e997ced6500ddc14
```

The Vercel CLI technical artifact also passed three source runs and one
fresh-ZIP extraction run:

```text
artifacts/vercel-cli-symlink-upload-poc.zip
sha256 55d5227b8ae3858758155df674d97bcee0abc4ea38fe85fc8a1708fb52ee7045
```

## Regression

- `skills@1.7.4` focused private-repository suite: 4/4 passed.
- TypeScript type-check: passed.
- Full Vitest run: 977/978 passed; the sole failure was the distribution test
  invoking a missing bare `pnpm` binary from its subprocess environment.
- The same distribution build passed when executed with `corepack pnpm build`,
  and the generated `dist/cli.mjs --help` ran successfully.
- Target source checkout was restored to a clean worktree after the audit test.
