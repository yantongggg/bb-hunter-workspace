# List scope and Hosted Page boundaries

Date: 2026-10-23 UTC. All account and page fixtures were created by the researcher. No raw API response, customer data, cookie, or private key was saved.

## API

- B Accounts Read key: `GET /api/accounts` returned 200 and matched B's own account ID.
- Same key: `GET /api/lists?page[size]=1` returned 403.
- Same key: one `POST /api/lists` with a uniquely named self-owned fixture returned 403. No list was created.

The documented list creation scope is `lists:write`. The request used revision `2026-07-15` and did not follow redirects.

## Hosted Pages and WebApp

- A's own page `Rbz2ww` stayed Draft; B's page `RyVy8q` was Live.
- Public GET matrix: A host/A Draft 404, A host/B Live 404, B host/A Draft 404, B host/B Live 200 with the B page marker.
- B Live page unpublish/re-publish sequence: HTTP 200 → 404 → 200. UI showed Live → Draft → Live. No form was submitted.
- While signed into B, opening A's page editor by known ID displayed Not Found. While signed into A, opening B's page editor by known ID also displayed Not Found.

These observations support only the tested boundaries; they are not vulnerability findings or broad coverage of Klaviyo's assets.
