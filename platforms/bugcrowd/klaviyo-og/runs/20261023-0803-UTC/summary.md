# Owned OAuth application visibility check · 2026-10-23 08:03 UTC

## Fixture and actor

- A account owns an unpublished, uninstalled OAuth application named `BC A OAuth Test 20261023`.
- B account used a private key limited to `accounts:read` and `applications:read`. The key value was not recorded in this workspace.
- Requests targeted the explicitly in-scope `https://a.klaviyo.com/api/*` with `revision: 2026-10-15.pre` for the application endpoints.

## Observed

| Request | Result | Meaning |
|---|---:|---|
| B `GET /api/accounts` | 200, expected B account | Authenticated B baseline |
| B `GET /api/applications?filter=contains(name,'BC A OAuth Test 20261023')&page[size]=1` | 200, A draft absent | No evidence of cross-account draft listing |
| B `GET /api/applications/OAUTH:<A client UUID>` | 400 | Inconclusive: the UI OAuth client ID appears different from the API application resource ID; do not treat as an authorization result |

The helper printed only statuses, the draft-name presence Boolean, and no response bodies. The researcher shared this sanitized output. The key was separately disclosed in chat during an earlier failed shell attempt and remains active by the user's choice; its value is omitted here.

## Next condition

The [official Get Application OpenAPI schema](https://raw.githubusercontent.com/klaviyo/openapi/main/openapi/beta/apis/get_application_beta.json) shows a separate application resource `id` (example ULID) and `client_id` attribute (example UUID). After this run, A's own Manage Apps list showed the application link `/manage-apps/01M5KVYJ27FBMSTHHM155VAX98`. That ID is now available for one B detail comparison. No vulnerability is confirmed by this run.
