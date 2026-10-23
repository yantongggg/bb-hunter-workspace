---
name: api-authz-hunter
description: "Investigate BOLA, IDOR, BFLA, cross-tenant access, role authorization, field-level permissions and sensitive exports."
---

# API Authorization Hunter — BOLA / BFLA / Tenant Isolation

Build a **principal × object × operation** matrix.

## Test actors
A = owner; B = other user; C = other tenant; read-only role; privileged role. Use controlled test fixtures.

## Key surfaces
- Detail vs list/search/export/download, signed URLs and asynchronous job retrieval.
- Create/update/delete/approve/transfer endpoints; nested objects with mismatched parent ownership.
- Privileged functions exposed through alternate, mobile, legacy or bulk endpoints.
- Client-controlled tenantId, ownerId, userId, expand/include/fields/filter and sortable properties.
- Object property authorization: edit allowed does not mean changing role, status or balance allowed.
- GraphQL node resolver and other indirect references that bypass guarded routes.

## Controlled comparison
1. Baseline valid operation on A-owned fixture; record pre-state.
2. Swap exactly one actor, role, tenant or resource identifier.
3. Compare HTTP response, visible fields and **persisted object effect**. 200 empty is not necessarily a leak; 403 with changed data may be a bug.
4. Test multiple paths to the same object without collecting real users' data.
5. For white-box checks trace controller → auth policy → query predicate → mutation transaction; distinguish missing code guard from reachable issue.

## Report
Role/object matrix, baseline versus mutation, expected policy, observed unauthorized disclosure/action, relevant source path, confidence, minimal sanitized reproduction, server-side identity-bound authorization fix and regression case.
