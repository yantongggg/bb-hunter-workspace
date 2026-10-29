# ClickHouse · Bugcrowd

**Program entry point:** https://github.com/ClickHouse/ClickHouse/security/policy/

**Scope checked:** 2026-10-29 against ClickHouse's current GitHub Security Policy and the checked-out upstream source

**Current status:** One independently reproduced candidate; clean-room PoC and program-exclusion review pending

## Scope and safety boundaries

- The ClickHouse project directs vulnerability reports to its public Bugcrowd program. This workspace limits testing to the open-source `clickhouse-server` repository and disposable localhost containers.
- Current upstream `SECURITY.md` lists supported branches 26.10, 26.9, 26.8, and 26.3. The execution fixture uses official image `clickhouse/clickhouse-server:26.10`, version 26.10.3.7, digest `sha256:739e099abd1157390960a59e4532d21781d8fde57e6e4151cb920ea02c30b1ce`.
- Source was read at upstream commit `86e0a62bf7d16aaafcddaf6fe21aa6eaeb2bed77`. The source checkout is not modified.
- Do not test ClickHouse Cloud, third-party deployments, customer data, or public infrastructure. Do not perform denial-of-service or destructive testing.
- All file contents, identities, credentials, mounts, and symlinks used here are disposable local fixtures. No real credentials are stored in this target workspace.
- A successful request is not a finding. A candidate must have an attacker-realistic precondition, a deterministic negative control, demonstrated impact, and a rule/scope check before reporting.

## Current hypotheses

| ID | Boundary | Controlled test | Status |
|---|---|---|---|
| H-001 | `filesystem()` table function and symlinks | Direct outside path versus the same file through an in-root symlink | Rejected: upstream integration tests and changelog show this behavior is intentional |
| H-002 | `DatabaseFilesystem` documented containment | Direct database path, symlink database root, then a legal root with a symlinked table path | Rejected: requires a host actor to pre-place the symlink |
| H-003 | `DataLakeCatalog` source authorization | Direct `url()` negative control versus catalog GET/OAuth POST from the same source-unprivileged user | Validated candidate on 26.9 and 26.10 |

## Evidence summary

- Direct database path `/fixture-outside` was rejected with `BAD_ARGUMENTS`.
- Database root `outside_link`, a symlink resolving outside `user_files`, was also rejected with `BAD_ARGUMENTS`.
- A legal `Filesystem` database rooted at `user_files` read `outside_link/secret.csv` and returned only the fixture marker `CLICKHOUSE_DATABASE_FILESYSTEM_ESCAPE_CONTROL_20261029`.
- A low-privilege fixture user with `SELECT` and `FILE` access could read the same marker after an administrator created the database, but could not create a database without `CREATE DATABASE`.
- No SQL-only method to create the required filesystem symlink was demonstrated, so H-002 is rejected.
- A user with `CREATE DATABASE` but no URL/S3 source grant was denied a direct `url()` call, yet `DataLakeCatalog` issued GET and POST requests to a private-network mock and returned error response bodies.
- H-003 reproduced on official versions 26.10.3.7 and 26.9.27.3. `remote_host_filter` remains enforced; the demonstrated bypass is of source-specific authorization, not the host filter.

## Next validation gates

1. Run H-003's packaged PoC from a clean Docker state and preserve its output.
2. Confirm the live Bugcrowd brief does not exclude DataLakeCatalog or beta/experimental components.
3. Prepare a conservative Medium-severity report that states the `CREATE DATABASE` prerequisite and host-filter limitation.
4. Treat the public source TODO as duplicate/known-issue risk; do not claim novelty until triage confirms it.
