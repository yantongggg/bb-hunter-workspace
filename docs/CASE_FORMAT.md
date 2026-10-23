# Case JSON schema (v1)

Case JSON files contain id, title, category, actor, preconditions, invariant, request (method, same-host relative path, headers, optional body), and assert (optional HTTP status, body_contains, body_not_contains).

Example:

```json
{
  "id": "AUTHZ-001",
  "title": "Own profile baseline (edit path for target)",
  "category": "api-authz-hunter",
  "actor": "researcher-controlled-test-user",
  "preconditions": "Edit placeholder endpoints and use owned test fixtures; inspect before/after state.",
  "invariant": "An actor may access only their own profile",
  "request": {
    "method": "GET",
    "path": "/api/v1/me",
    "headers": {
      "Authorization": "Bearer ${BB_TEST_TOKEN}"
    },
    "body": null
  },
  "assert": {
    "status": 200,
    "body_contains": [],
    "body_not_contains": []
  }
}
```

Use variables like ${BB_TEST_TOKEN} in definitions and set their values in the *local environment* before execution; never commit those values. The runner is dry-run by default; --execute explicitly sends HTTP requests. Requests remain on a configured HTTPS origin and redirects are not followed. The runner processes the response in memory and writes only metadata, timings, hashes and assertion booleans. A test PASS/FAIL verdict is not equivalent to a security vulnerability.
