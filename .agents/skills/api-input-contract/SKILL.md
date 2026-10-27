---
name: api-input-contract
description: "Investigate mass assignment, parser differences, HTTP parameter pollution, DTO/schema gaps, type confusion, property-level authorization and bulk operations."
---

# API Input & Contract Hunter

Trace HTTP → gateway parser → framework parser → DTO → domain → authorization → storage.

## Families

1. **Mass assignment:** writable fields vs role, price, ownerId, tenantId, verified, status, permissions.
2. **Property-level authz:** permission to update the object ≠ permission to update every field.
3. **Parser differentials:** duplicate JSON keys, `id` vs `id[]`, array vs scalar, duplicate query params, charset/content-type switches.
4. **Method differences:** POST/PUT/PATCH, JSON Patch, batch, default resets of security fields.
5. **Query/export:** filter/expand/include/sort leaking extra rows or properties.
6. **Async trust:** worker accepts a field the API rejected.

## Method

Valid request, one changed value or type, compare error path and **persisted state**. Parser acceptance is a lead until a security consequence exists. Pivot to `$api-authz-hunter` or `$business-logic-hunter` when the effect is ownership or money.
