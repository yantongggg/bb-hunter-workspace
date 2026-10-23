---
name: api-input-contract
description: "Investigate mass assignment, parser differences, HTTP parameter pollution, DTO/schema gaps, type confusion, property-level authorization and bulk operations."
---

# API Input & Contract Hunter

Trace HTTP request → gateway parser → framework parser → DTO/schema → domain model → authorization → database/worker.

## Test families
1. **Mass assignment**: compare intended writable fields against role, tier, balance, price, ownerId, tenantId, verified, status, permissions and approval flags. Check persistent effect on self-owned fixtures.
2. **Property-level authorization**: distinguish permission to update a resource from permission to update/read each sensitive field.
3. **Parser differentials**: duplicate JSON keys, content types, booleans/null, array versus scalar, duplicate query parameters, encoding/nested structures across middleware layers.
4. **Method differences**: POST/PUT/PATCH, JSON Patch, batch mutation, default resets, accidental overwrites of security controls.
5. **Query/export**: filter/expand/include/sort/export bypassing row- or property-level restrictions.
6. **Async trust**: background consumer accepting a field rejected or normalized differently at API gateway.

## Method
Start with a valid request; modify one controlled value or type; compare error, handler path and persisted state. Parser acceptance is only a lead until a security consequence is established.

## Output
Field constraint matrix, source of truth, expected and actual state, confidence, root cause and minimal regression case. Refer to api-authz-hunter or business-logic-hunter when findings cross those boundaries.
