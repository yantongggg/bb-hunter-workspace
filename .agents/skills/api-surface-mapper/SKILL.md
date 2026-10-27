---
name: api-surface-mapper
description: "Inventory API routes, actors, resources, authentication, versions, OpenAPI and JS/mobile endpoints. Invoke for recon and coverage mapping."
---

# API Surface Mapper

Create a route-by-authority inventory, not a scanner dump. Pull JS/HAR/OpenAPI through `$js-recon` first.

## Sources

OpenAPI/Swagger, Postman, client JS/mobile SDKs, controllers, gateway configs, tests, captured HAR. Record provenance. A route in source is not necessarily deployed.

## Inventory fields

method, path, version, auth/scopes, tenant, object identifiers, inputs, side effect, source, confidence.

## Prioritize

Identity, account, wallet, orders, payments, refunds, credits, rewards, subscriptions, administration, onboarding, invitations, exports, webhooks. Compare list/detail/search/export, REST vs GraphQL, old vs new versions, nested and batch routes.

## Output

Endpoint matrix with observed/docs/source confidence, expected actor/object authorization, and the next discriminating tests. Hand ID-bearing routes to `$api-authz-hunter`.
