# Client-supplied external table shadows a row-policy dependency and bypasses row-level security

## Summary

ClickHouse evaluates persistent row-policy expressions in the reader's query context. If a policy references a server-owned table without a database qualifier, an authenticated user can supply a client external table with the same name. ClickHouse resolves the policy dependency to the attacker-controlled table before the current-database table, allowing the attacker to choose which protected rows pass the policy.

The issue is reachable through both the native protocol and the default HTTP API. A read-only fixture user retrieved a synthetic victim row that the baseline policy hid on 26.9.27.3, 26.10.3.7, and the current `head` image 26.11.1.880.

## Attack conditions

- The attacker is an authenticated ClickHouse user with `SELECT` on a row-policy-protected table.
- The applicable policy reads an unqualified table dependency, for example an allowlist subquery or a Set table on the right side of `IN`.
- The attacker can send an external table using a normal ClickHouse client feature or HTTP multipart request. No `CREATE TABLE`, `CREATE TEMPORARY TABLE`, row-policy administration, or write grant is required.

## Steps to reproduce

1. Run the attached PoC against an official image:

   ```bash
   ./poc.sh clickhouse/clickhouse-server:26.10
   ```

2. The PoC creates synthetic rows and a read-only `attacker` user. Its policy is:

   ```sql
   CREATE ROW POLICY isolate_secrets ON default.secrets
   USING id IN (
       SELECT id FROM allowed_ids WHERE username = currentUser()
   ) TO attacker;
   ```

3. Observe that the baseline returns only:

   ```text
   1  ATTACKER_VISIBLE
   ```

4. The attacker sends the same query with a client external table named `allowed_ids` containing the row `attacker, 2`.

5. Observe that the protected query returns:

   ```text
   2  VICTIM_SECRET
   ```

6. Run the HTTP variant to reproduce using multipart form data:

   ```bash
   ./poc-http.sh clickhouse/clickhouse-server:head
   ```

## Controls

- An external table with a different name leaves the baseline unchanged.
- A same-name external table containing only the attacker's legitimate ID leaves the baseline unchanged.
- Replacing `allowed_ids` with `default.allowed_ids` in the stored policy prevents the same native and HTTP payloads.
- `SHOW GRANTS` confirms the attacker has only `SELECT` on the two fixture tables.
- The issue reproduces in independent containers on two releases and the current development image.

## Impact

This breaks ClickHouse row-level security. In a shared analytics deployment, an authenticated tenant can select arbitrary row identifiers through the injected policy dependency and read another tenant's protected data. The demonstrated impact is cross-identity disclosure of a non-public synthetic secret; it is not inferred from an HTTP status or error message.

Suggested priority: **P2 / High**, subject to ClickHouse's deployment assumptions and Bugcrowd triage.

## Root cause

`Context::resolveStorageIDImpl` resolves an unqualified name against `external_tables_mapping` before the current database. The row-policy AST is resolved at read time in the reader's context, so a client-controlled external table participates in resolving a persistent security policy.

Relevant source at audited commit `86e0a62bf7d16aaafcddaf6fe21aa6eaeb2bed77`:

- `src/Interpreters/Context.cpp`, lines 9405-9422: unqualified names resolve against the query context's `external_tables_mapping` first.
- `src/Interpreters/AddDefaultDatabaseVisitor.h`, lines 52-58: names matching query external tables are tracked specially instead of being treated as ordinary server tables.
- `src/Access/RowPolicyCache.cpp`, lines 95-100: the persisted policy filter is stored as a parsed expression and later resolved for the reader.

## Suggested remediation

Resolve and bind every table/dictionary dependency in a persistent row policy to a server-owned qualified identity outside the reader's external-table namespace. As a defense in depth measure, reject a policy whose security dependency remains dynamically resolvable to client-owned objects.

## Public-adjacent known behavior

Open PR #126643 states that row-policy filters reading other tables or dictionaries are resolved against the reader's current database and are not covered by its creation-time validation. It does not describe client external-table shadowing, a no-extra-privilege bypass, or the demonstrated cross-identity disclosure. This adjacent public limitation is disclosed here so triage can assess duplicate/known-issue status accurately.
