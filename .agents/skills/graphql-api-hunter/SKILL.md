---
name: graphql-api-hunter
description: "Investigate GraphQL resolver BOLA, sensitive fields, global node IDs, mutations, aliases, batch processing and nested authorization."
---

# GraphQL API Hunter

Build a schema-to-authorization map from available schemas, client queries, resolver code and observed operations. Do not assume introspection is enabled.

## Analysis
- Sensitive types and fields, mutations, node(id) global lookup, pagination, unions and nested relations.
- Trace authenticated viewer, tenant and role context down each resolver/service call.
- Investigate nested resolver missing guard where parent query checks ownership.
- Compare global node lookup, list/detail, REST and GraphQL routes to the same object.
- Investigate mutation fields, output field policies, tenant-aware caching and query alias/batching authorization differences.
- For query-cost issues, use controlled depth/cost measurement without live exhaustion.

## Validation
Owned actor A/B fixtures; identical field or mutation via alternate traversal; observe partial data/errors and durable effects. Distinguish field redaction from true object access.

## Output
Type.field or mutation | principal | object owner | baseline | delta | observed disclosure/mutation | guard path | fix.
