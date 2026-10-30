# Draft — credential-bearing Git URLs leak to terminal output and `skills-lock.json`

**Submission status:** not submitted. Requires researcher approval.

**Asset:** Vercel Labs `skills` CLI

**Affected versions tested:** `skills@1.7.4`

**Current main checked:** `92a9a34ac3bf88e695e468b90c7bf32f163d32c8`

**Affected source:**

- <https://github.com/vercel-labs/skills/blob/92a9a34ac3bf88e695e468b90c7bf32f163d32c8/src/add.ts#L95-L116>
- <https://github.com/vercel-labs/skills/blob/92a9a34ac3bf88e695e468b90c7bf32f163d32c8/src/add.ts#L1835-L1842>
- <https://github.com/vercel-labs/skills/blob/92a9a34ac3bf88e695e468b90c7bf32f163d32c8/src/add.ts#L1400-L1417>

**Candidate severity:** Low–Medium (credential exposure; impact depends on token
permissions and whether logs or the project lock are shared)

**Program class:** Open Source — Tier 1 (explicitly lists `Skills`)

**PoC artifact:** `skills-credential-e2e-poc.zip`

**PoC SHA-256:**
`92f45c96e9b8d5e53f416f4e260a79df8eca9a51d1cc3633e997ced6500ddc14`

## Summary

When a user installs a private GitLab or self-hosted Git repository using an
HTTPS URL containing userinfo credentials, `skills add` prints the complete URL
to the terminal and persists it verbatim in both `source` and `sourceUrl` in the
project's `skills-lock.json`. The project lock is designed to be checked into
version control, so a repository read token can be exposed through CI logs,
terminal capture, or repository history.

GitLab officially supports token-authenticated clone URLs of the form
`https://oauth2:<token>@host/group/repo.git` and
`https://<username>:<deploy_token>@host/group/repo.git`, making this a reachable
input form rather than a synthetic parser edge case.

## Security invariant

Credentials present in a supported source URL must never be emitted to logs or
persisted in a shareable lock file.

## Prerequisites

- A private GitLab or self-hosted Git repository.
- The user supplies a credential-bearing HTTPS clone URL to `skills add`.
- Exposure occurs if terminal/CI output is retained or `skills-lock.json` is
  shared or committed.

No attacker-supplied repository content is required to trigger the leak.

## End-to-end isolated reproduction

The submission PoC creates a localhost smart-HTTP Git repository protected by a
random Basic-auth token and containing a random private canary. It models two
principals: the victim may read the private skill repository; the attacker may
read a committed/shared project lock but has no initial repository credential.
No external service, real token, or Vercel production endpoint is used.

```bash
unzip skills-credential-e2e-poc.zip
cd skills-credential-e2e-poc
npm ci
npm run poc
```

The PoC first verifies that unauthenticated and incorrect-credential clones are
both denied. The victim then runs the real published `skills@1.7.4` CLI. The
attacker receives only the generated `skills-lock.json`, extracts the URL
password, and uses it to clone the protected repository and read the private
canary.

Successful output:

```jsonc
{
  "package": "skills@1.7.4",
  "unauthenticatedCloneDenied": true,
  "wrongCredentialCloneDenied": true,
  "victimInstallSucceeded": true,
  "terminalOutputContainedCredential": true,
  "lockSourceContainedCredential": true,
  "lockSourceUrlContainedCredential": true,
  "attackerRecoveredExactCredential": true,
  "attackerCloneWithLeakedCredentialSucceeded": true,
  "attackerReadPrivateCanary": true
}
```

The complete test passed four consecutive runs with independently generated
tokens and canaries.

## Expected versus actual

- **Expected:** clone authentication may be passed to Git, but output and
  durable metadata contain a redacted or credential-free URL.
- **Actual:** the token is printed once and persisted twice in a project lock
  intended for sharing. A principal who cannot access the private skill
  repository can recover the token from that lock and read its private canary.

## Root cause

On current main:

1. `getLockSource()` returns the original `parsedUrl` for every non-GitHub HTTP
   host (`src/add.ts:95-112`), retaining URL userinfo.
2. `getProjectLockSourceUrl()` returns the original URL for generic Git and
   GitLab sources (`src/add.ts:115-116`).
3. Source display interpolates `parsed.url` directly (`src/add.ts:1835-1842`).
4. Global/project lock construction persists the unredacted URL.

The problem is credential handling, not the decision to support private
repositories or to preserve their source for later updates.

## Demonstrated impact

The test proves an end-to-end confidentiality boundary failure: the attacker is
denied access without the token and with an incorrect token, then obtains the
credential solely from the victim's generated project lock and successfully
reads a canary from the separate private skill repository. The same credential
also appears in ordinary CLI output, creating an independent CI-log sink.

The demonstrated token is read-only and scoped to one repository. Broader token
permissions, write access, account compromise, or public exposure are not
claimed.

## Controls and false-positive review

- The token and private canary are random, runtime-only values.
- Unauthenticated and incorrect-credential clones are denied before the victim
  run, establishing that the private content is not public.
- The victim installation and attacker clone both traverse Git smart HTTP,
  proving this is the normal successful path rather than an error-only leak.
- The attacker obtains the successful credential only from the exposed lock.
- Telemetry was disabled, isolating the two demonstrated local sinks.
- Published `skills@1.7.4` and current upstream main contain the same behavior.
- Public duplicate search found issue #523 about the CLI retrieving a GitHub
  credential, but no issue describing inline URL credentials being printed and
  written into `skills-lock.json`. Internal duplicates remain possible.

## Suggested remediation

Parse every HTTP(S) source URL once and construct a sanitized representation
with username/password removed before it reaches output, telemetry, JSON, error
messages, or either lock format. Keep authentication ephemeral and delegated to
Git credential helpers, environment-backed askpass, or another secret store.

Add regression tests for:

- GitLab personal, deploy, project, group, and CI job token URL forms;
- generic self-hosted Git HTTP credentials;
- URL-encoded usernames and passwords;
- success and failure/error output;
- project and global lock files;
- `--json` output and telemetry payloads;
- SSH and credential-free URLs remaining unchanged.

## Evidence status and limitations

**End-to-end locally verified OSS candidate.** Vercel's current HackerOne policy
explicitly lists Skills as Tier 1 and requires local reproduction for OSS. The
complete two-principal chain and controls are reproduced against the latest
stable version tested. Acceptance and final severity remain Vercel's decision;
the chain requires a victim to use an inline credential URL and expose the
generated lock or CI output to a less-privileged principal. No real token was
used and no report has been submitted.

Evidence transcript:
`runs/20261029T064000Z-skills-e2e/README.md`.
