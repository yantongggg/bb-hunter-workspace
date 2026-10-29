# Skills credential disclosure — isolated end-to-end PoC

This PoC demonstrates the complete local chain against published
`skills@1.7.4`:

1. A localhost Git repository requires HTTP Basic authentication.
2. An attacker without the victim credential, and with an incorrect credential,
   cannot clone it.
3. The victim installs the private skill using a token-bearing HTTPS-style URL.
4. `skills` prints the complete URL and stores it in both `source` and
   `sourceUrl` in `skills-lock.json`.
5. The lock is copied to an attacker-readable `shared` directory to model a
   project lock committed or published to collaborators.
6. The attacker extracts only the leaked URL, clones the private repository,
   and reads its private canary.

Everything is generated at runtime. The server listens only on
`127.0.0.1`, the token and canary are random throwaway values, telemetry is
disabled, and no external service is contacted.

## Run

Prerequisites: Node.js 20+, npm, and Git.

```bash
npm ci
npm run poc
```

Success exits zero and prints a JSON result in which every boolean is `true`.
Set `KEEP_FIXTURE=1` to retain the temporary directory shown in the output for
manual inspection. The default removes it.

## Security boundary modeled

The attacker may read the victim project's committed lock or retained CI log,
but has no initial access to the separate private skill repository. This is a
necessary precondition of the report; the PoC does not claim exposure when both
artifacts remain private to the same principal.
