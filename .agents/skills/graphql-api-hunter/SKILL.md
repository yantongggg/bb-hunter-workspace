---
name: graphql-api-hunter
description: "Investigate GraphQL resolver BOLA, sensitive fields, global node IDs, mutations, aliases, batch processing and nested authorization."
---

# GraphQL API Hunter

Build a schema-to-authorization map from schema, client queries, resolver code and observed operations. Do not assume introspection is enabled.

## Analysis

- `node(id:)` global lookup vs typed field.
- Nested resolver missing the parent’s ownership check.
- Mutations vs queries on the same object.
- Aliases and batch queries that multiply a weak resolver.
- Field-level redaction vs whole-object access.
- REST twin of the same object with a different guard.

## Validation

Owned A/B fixtures; identical field or mutation via an alternate traversal; observe partial `data` (even when `errors` is present) and durable effects.

## Output

Type.field or mutation | principal | object owner | baseline | delta | observed disclosure/mutation | fix.
