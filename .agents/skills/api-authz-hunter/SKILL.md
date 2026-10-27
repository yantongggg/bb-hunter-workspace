---
name: api-authz-hunter
description: "Investigate BOLA, IDOR, BFLA, cross-tenant access, role authorization, field-level permissions and sensitive exports."
---

# API Authorization Hunter — BOLA / BFLA / Tenant Isolation

Build a **principal × object × operation** matrix. Two self-owned fixtures are mandatory. Technique catalog: `docs/HUNTING_PLAYBOOK.md`.

## Matrix

A = owner, B = other user, C = other tenant (when the product has tenancy), read-only role, privileged role. For every object: list, detail, update, delete, export, share, async job retrieve.

## Deltas (one per experiment)

1. Replace A’s object ID with B’s while authenticated as A (then reverse).
2. Same path, other verb (`GET` denied does not imply `PATCH`/`DELETE` denied).
3. Path ID correct, extra `userId`/`accountId`/`tenantId` in query or body.
4. List/search/export/csv/async versus detail for the same object.
5. Nested child ID whose parent belongs to B.
6. GraphQL `node(id:)` / alias / batch versus the REST twin (`$graphql-api-hunter`).
7. Array wrap or duplicate keys (`id[]`, JSON list) if the parser is suspicious (`$api-input-contract`).
8. Silent 204: follow with GET or UI reload of B’s fixture.

UUID/hash IDs still use B’s real ID from the second account. Do not brute-force stranger IDs.

## Comparison

Record baseline on A-owned fixture. After the delta, compare HTTP, visible fields, **and persisted object state**. 200 with empty body is not a leak; 403 with mutated data is a bug.

```bash
python3 tools/ab_compare.py --platform <p> --target <t> --case <file.json> --execute
```

## Output

Role/object matrix, baseline vs delta, expected policy, observed disclosure or mutation, confidence. Hand confirmed leads to `$false-positive-validator` then `$bb-proof-reporter`.
