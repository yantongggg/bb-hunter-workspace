---
name: js-recon
description: "Extract API routes, parameters and secret kinds from local JavaScript, HAR and OpenAPI. Invoke for JS analysis, hidden endpoints, source maps or traffic ingest."
---

# JS / HAR / OpenAPI recon

Build a path inventory from **local files**. Do not fetch arbitrary JS from the internet unless the user already saved an in-scope bundle.

## Ingest

```bash
python3 tools/ingest_surface.py bundle.js traffic.har openapi.json \
  --out platforms/<platform>/<target>/surface.json
```

The tool writes path strings, HTTP methods, parameter **names**, and secret **kinds** (line numbers only). Secret values are discarded.

## What to keep

- First-party `/api`, `/v1|/v2|/v3`, `/graphql`, `/admin`, `/internal`, `/export`, `/webhook`, `/oauth`.
- `fetch` / `axios` / `XMLHttpRequest` URLs.
- Object-id parameter names (`userId`, `accountId`, `tenantId`, `orderId`, `fileId`).
- Routes present in a historical bundle but absent from the current UI (backend often still lives).
- Source-map files the user saved locally.

## What to ignore as findings

- Third-party analytics URLs.
- A path string that has never been observed on an in-scope host.
- Secret-kind detections: tell the user to rotate if it is their own key; do not copy the value into git.

## Output

Append a “Surface” section to the target README: path, likely method, auth guess, object id, priority. Hand the prioritized routes to `$api-surface-mapper` and `$api-authz-hunter`.
