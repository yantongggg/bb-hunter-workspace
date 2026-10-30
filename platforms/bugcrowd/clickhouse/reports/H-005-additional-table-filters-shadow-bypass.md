# Draft — Immutable `additional_table_filters` bypass via external-table dependency shadowing

- **Status:** independently reproduced technical candidate
- **Suggested priority:** P2 / High candidate
- **Duplicate relationship:** same core name-resolution primitive as H-004; treat as a second control path in one consolidated report

## Summary

An authenticated read-only user can bypass an administrator-assigned,
`CONST` `additional_table_filters` row filter when its expression consults an
unqualified server-side table. A request-scoped external table with the same
name replaces that dependency and lets the user choose which rows pass.

The user cannot disable the filter setting directly. The bypass instead changes
the data used by the filter while leaving the settings profile and grants
unchanged.

## Security invariant

A user governed by an immutable server-side row filter must not be able to
replace that filter's server-owned allowlist dependency with request data.

## Demonstrated impact

In the isolated two-tenant fixture:

- the baseline returned only `1 ATTACKER_VISIBLE`;
- an attempt to clear the filter failed with `SETTING_CONSTRAINT_VIOLATION`;
- a differently named external table changed nothing;
- a same-name external table returned `2 VICTIM_SECRET`; and
- fully qualifying `default.allowed_ids` blocked the payload.

The result reproduced on ClickHouse `26.9.27.3`, `26.10.3.7`, and head
`26.11.1.880`. HTTP multipart reproduced on `26.10.3.7`.

## Attacker prerequisites

The attacker needs an authenticated SQL account with `SELECT` on the shared
protected table and whatever access the filter normally requires for its
allowlist lookup. The deployment must use a locked `additional_table_filters`
entry with an unqualified table dependency, and the client interface must
support external tables.

No table creation, policy/profile modification, data write, or administrative
permission is required.

## Reproduction

```bash
unzip clickhouse-additional-table-filters-shadow-poc.zip
cd additional-table-filters-shadow-poc
chmod +x poc.sh
./poc.sh clickhouse/clickhouse-server:26.10
```

Expected output includes all five `PASS` assertions and shows only two grants:
`SELECT` on `default.secrets` and `default.allowed_ids`.

## Business impact

If a multi-tenant analytics deployment uses locked settings-profile filters to
restrict rows, a low-privilege tenant can read another tenant's transactions,
events, or operational records. This can create customer-data exposure,
incident-response cost, contractual liability, and regulatory-notification
risk. The PoC proves only synthetic cross-identity disclosure; it does not claim
that a real customer deployment was compromised.

## Controls and mitigation signal

The fully-qualified counterfactual shows that binding persistent filter
dependencies to their intended database prevents this specific collision.
Persistent access-control expressions should not resolve server-owned names
through request-scoped external-table mappings.

## Root-cause and duplicate note

H-004 demonstrates the same client-controlled name-resolution primitive in a
stored row policy. H-005 reaches `additional_table_filters`, which is stored as
a constrained settings-profile value and parsed through a different control
path, but both expressions ultimately resolve an unqualified table name through
the request context, where external tables take priority. The default reporting
position is therefore one consolidated row-filter bypass family, not two bounty
claims.
