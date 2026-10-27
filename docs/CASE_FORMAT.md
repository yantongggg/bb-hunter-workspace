# Case JSON schema (v2)

A case is one invariant, one actor story, and one or more HTTPS requests on the configured origin. PASS/FAIL is an assertion result, not a vulnerability.

Required: `id`, `title`, `category`, `actor`, `preconditions`, `invariant`.

Either a single `request` or a `steps` array. `assert` may sit on the case or on each step.

```json
{
  "id": "AUTHZ-002",
  "title": "Other-owned resource authorization",
  "category": "api-authz-hunter",
  "actor": "self-owned-account-b",
  "actor_ref": "B",
  "preconditions": "A and B fixtures exist. B token in BB_TOKEN_B. A object id in BB_TEST_OTHER_OBJECT_ID.",
  "invariant": "B cannot read A's private object by changing only the id",
  "request": {
    "method": "GET",
    "path": "/api/v1/objects/${BB_TEST_OTHER_OBJECT_ID}",
    "headers": {
      "Authorization": "Bearer ${ACTOR_TOKEN}"
    },
    "body": null
  },
  "assert": {
    "status": [403, 404],
    "json_absent": ["data.email"],
    "json_exists": [],
    "json_type": {},
    "body_contains": [],
    "body_not_contains": []
  }
}
```

## Fields

- `category` matches a skill: `api-authz-hunter`, `api-auth-session`, `api-input-contract`, `business-logic-hunter`, `race-state-hunter`, `graphql-api-hunter`, `ssrf-callback-hunter`, or `other`.
- `actor_ref` looks up `target.json` `actors.<ref>.token_env` and exposes it as `${ACTOR_TOKEN}`.
- `path` is same-host relative (`/api/...`). No scheme, host, or `Host` header override.
- Variables `${NAME}` expand from the process environment plus in-run `extract` names. Never commit values.
- `extract`: map of `OWN_ID` → JSON path. Scalars only, kept in memory for later steps. results.jsonl stores existence/type, not values.
- `steps`: ordered requests. Later paths may use `${OWN_ID}` from an earlier extract. A FAIL step stops the case.
- `race: true` or `category: race-state-hunter` is required before `tools/race_run.py` will fire.

## Assertions

`status` may be one code or a list. `json_exists` / `json_absent` / `json_type` walk dotted paths with indexes (`data.items[0].id`). Bodies are processed in memory and discarded; only hashes, lengths, header **names**, top-level JSON key names, and assertion booleans are written.

## Multi-step example

```json
{
  "id": "AUTHZ-020",
  "title": "Detail rejects the id learned from a list",
  "category": "api-authz-hunter",
  "actor": "self-owned-account-b",
  "steps": [
    {
      "id": "list",
      "actor_ref": "A",
      "request": {
        "method": "GET",
        "path": "/api/v1/objects",
        "headers": {"Authorization": "Bearer ${ACTOR_TOKEN}"},
        "body": null
      },
      "assert": {"status": 200, "json_exists": ["data[0].id"]},
      "extract": {"OWN_ID": "data[0].id"}
    },
    {
      "id": "cross",
      "actor_ref": "B",
      "request": {
        "method": "GET",
        "path": "/api/v1/objects/${OWN_ID}",
        "headers": {"Authorization": "Bearer ${ACTOR_TOKEN}"},
        "body": null
      },
      "assert": {"status": [403, 404]}
    }
  ]
}
```
