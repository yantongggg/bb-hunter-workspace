# Unpublished OAuth application boundary · 2026-10-23 08:08 UTC

## Fixture and scope

- A owns unpublished, uninstalled application `BC A OAuth Test 20261023`, API resource ID `01M5KVYJ27FBMSTHHM155VAX98`.
- B's key has only `accounts:read` and `applications:read`; the key value and raw responses are not saved here.
- All requests went to the explicitly in-scope `https://a.klaviyo.com/api/*`; application requests used `revision: 2026-10-15.pre`.

## Observed results

| Actor and request | Observed |
|---|---|
| B `GET /api/accounts` | HTTP 200, expected B account |
| B `GET /api/applications?filter=contains(name,'BC A OAuth Test 20261023')&page[size]=1` | HTTP 200, A draft absent |
| B `GET /api/applications/01M5KVYJ27FBMSTHHM155VAX98` | HTTP 200, basic application attributes present, `oauth_callback_urls` null, no credential-like attribute names |
| Anonymous `GET /api/applications/01M5KVYJ27FBMSTHHM155VAX98` | HTTP 403 |

The [official Get Application reference](https://developers.klaviyo.com/en/reference/get_application_beta) says non-owners may receive only basic identifying fields for an unpublished application. The [OpenAPI schema](https://raw.githubusercontent.com/klaviyo/openapi/main/openapi/beta/apis/get_application_beta.json) says `oauth_callback_urls` is returned only to the owner and null otherwise. The observed B response is consistent with those boundaries. HTTP 200 alone is not a vulnerability; no unauthorized owner-only setting or credential was observed.

The A application has no callback URL configured, so this run cannot prove redaction of a nonempty owner value. That limits this negative result; it does not create a finding.
