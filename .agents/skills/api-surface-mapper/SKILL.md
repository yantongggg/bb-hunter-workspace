---
name: api-surface-mapper
description: "Inventory API routes, actors, resources, authentication, versions, OpenAPI and JS/mobile endpoints. Invoke for recon and coverage mapping."
---

# API Surface Mapper

Create an actionable route-by-authority inventory, not a broad scanner dump.

## Sources
Correlate OpenAPI/Swagger, Postman, client JS/mobile SDKs, controllers, gateway configurations, tests and captured requests. Record evidence provenance for every endpoint. A route present in source is not necessarily deployed.

## Inventory fields
method, path, API version, service, handler, auth middleware, required role/scopes, tenant, object identifiers, input/output fields, side effect, route source, confidence.

## Discovery and prioritization
- Prioritize identity, account, wallet, orders, payments, refunds, credits, rewards, subscriptions, administration, onboarding, invitations, exports and webhooks.
- Extract userId, accountId, orderId, tenantId, fileId and other cross-account references in path/query/body/headers.
- Compare list/detail/search/export, REST/GraphQL, old/new routes, nested routes and batch operations for differences in effective controls.
- Map trust boundaries: client → proxy/gateway → identity → controller → service → storage/worker.
- Search code for route decorators, auth annotations, DTOs, serializers, owner predicates, deprecated routes, feature flags and privileged mutations.
- Rate priority by resource sensitivity, mutability, actor reachability and uncertainty.

## Output
Endpoint matrix with observed/docs/source confidence, expected actor/object authorization, likely vulnerabilities and next discriminating tests. Never assume endpoints exist without corroboration; use only authorized test surfaces.
