# ClickHouse · Bugcrowd

**Program entry point:** https://github.com/ClickHouse/ClickHouse/security/policy/

**Scope checked:** 2026-10-29 against ClickHouse's current GitHub Security Policy and the checked-out upstream source

**Current status:** One high-confidence row-filter bypass family with two independently reproduced control paths, plus one lower-impact source-grant candidate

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
| H-004 | Row-policy dependency binding | Baseline policy read versus a same-name client external table, wrong-name control, and fully-qualified counterfactual | Validated candidate on 26.9 and 26.10 |
| H-005 | Immutable `additional_table_filters` dependency binding | CONST-profile baseline versus same-name external table, override rejection, wrong-name control, and fully-qualified counterfactual | Validated second control path on 26.9, 26.10, and head; bundle with H-004 |

## Evidence summary

- Direct database path `/fixture-outside` was rejected with `BAD_ARGUMENTS`.
- Database root `outside_link`, a symlink resolving outside `user_files`, was also rejected with `BAD_ARGUMENTS`.
- A legal `Filesystem` database rooted at `user_files` read `outside_link/secret.csv` and returned only the fixture marker `CLICKHOUSE_DATABASE_FILESYSTEM_ESCAPE_CONTROL_20261029`.
- A low-privilege fixture user with `SELECT` and `FILE` access could read the same marker after an administrator created the database, but could not create a database without `CREATE DATABASE`.
- No SQL-only method to create the required filesystem symlink was demonstrated, so H-002 is rejected.
- A user with `CREATE DATABASE` but no URL/S3 source grant was denied a direct `url()` call, yet `DataLakeCatalog` issued GET and POST requests to a private-network mock and returned error response bodies.
- H-003 reproduced on official versions 26.10.3.7 and 26.9.27.3. `remote_host_filter` remains enforced; the demonstrated bypass is of source-specific authorization, not the host filter.
- A read-only user subject to a `currentUser()`-scoped allowlist row policy saw only `ATTACKER_VISIBLE` in the baseline.
- Supplying a client external table with the same name as the policy's unqualified allowlist dependency changed the filter result and returned `VICTIM_SECRET` without changing grants or the stored policy.
- Wrong-name and attacker-ID-only external tables did not bypass the policy. Fully qualifying the dependency as `default.allowed_ids` prevented the same payload.
- H-004 independently reproduced on official versions 26.10.3.7, 26.9.27.3, and current `head` image 26.11.1.880.
- The same root cause also affects a row policy written as `id IN allowed_set` when the server-owned dependency is a Set-engine table; this is treated as reachability evidence, not a second finding.
- The bypass is reachable through both the native protocol and a multipart request to the default HTTP API; no `CREATE TEMPORARY TABLE` grant is needed.
- H-005 proves the same attacker-controlled resolution primitive also defeats an administrator-assigned `CONST` `additional_table_filters` profile: the attacker cannot clear the setting, but a same-name external table changes the filter result from `ATTACKER_VISIBLE` to `VICTIM_SECRET`.
- H-005 independently reproduced on 26.9.27.3, 26.10.3.7, and head 26.11.1.880; the HTTP multipart path reproduced on 26.10.3.7, and the final ZIP replayed from a clean extraction on 26.9.27.3.
- ClickHouse's own settings documentation distinguishes the ordinary `filter` setting from access control and explicitly directs security restrictions to row policies or `additional_table_filters`, so the locked-profile boundary is intended rather than inferred.
- Public duplicate search found correctness bugs involving `additional_table_filters`, but no matching request-scoped external-table dependency-shadow bypass. Private duplicate risk remains unknowable.

## Next validation gates

1. Perform one final exact-duplicate search across public issues, pull requests, advisories, and the security changelog.
2. Consolidate H-004 and H-005 into one row-filter bypass report because both reach the same external-first name-resolution primitive.
3. Test distributed query forwarding to determine whether the bypass is node-local or cluster-wide.
4. Prepare the row-filter bypass family as the primary P2 candidate with the fully-qualified-name counterfactual as the suggested mitigation.
5. Keep H-003 secondary because of its stronger prerequisites and known-issue risk.
