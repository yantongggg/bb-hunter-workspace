# Suggested title

DataLakeCatalog bypasses URL/S3 source grants, allowing authenticated SSRF and error-response disclosure

# Target

`https://github.com/ClickHouse/ClickHouse` — `clickhouse-server`

# Suggested weakness and severity

- Primary: CWE-918 — Server-Side Request Forgery (SSRF)
- Contributing cause: CWE-862 — Missing Authorization
- Suggested priority: Medium / P3, conservatively rated because the attacker needs `CREATE DATABASE`, the relevant DataLake feature flag must be enabled for the query, and `remote_host_filter` is still enforced.

# Summary

ClickHouse source grants are intended to independently control access to external backends such as `URL` and `S3`. An authenticated user with `CREATE DATABASE` but without any URL/S3 source grant is correctly blocked from calling `url()`; however, the same user can create a `DataLakeCatalog` database and make ClickHouse contact attacker-selected catalog and OAuth endpoints.

This allows GET requests to an attacker-selected catalog base path, POST requests to an attacker-selected `oauth_server_uri`, and disclosure of HTTP error response bodies through SQL exceptions. The requests remain subject to `remote_host_filter`; this report does not claim a bypass of that filter.

The behavior reproduced on official ClickHouse 26.10.3.7 and 26.9.27.3 images.

# Preconditions

- Authenticated SQL user with `CREATE DATABASE`.
- No `READ`/`WRITE ON URL`, `S3`, or other external source grant is needed.
- `allow_database_iceberg=1` can be set for the query unless the administrator separately constrains that setting.
- The destination must be allowed by `remote_host_filter`.

# Steps to reproduce

1. Extract the attached PoC ZIP on a host with Docker.
2. Run `./poc.sh`.
3. Observe the fixture user's grants:

   ```text
   GRANT CREATE DATABASE, CREATE TEMPORARY TABLE ON *.* TO fixture_attacker
   ```

4. Observe that a direct `url()` call fails before network access:

   ```text
   ACCESS_DENIED: necessary to have the grant READ ON URL
   ```

5. The script then runs, as the same user:

   ```sql
   SET allow_database_iceberg=1;
   CREATE DATABASE fixture_catalog
   ENGINE = DataLakeCatalog('http://<private-docker-mock>')
   SETTINGS catalog_type='rest', warehouse='fixture';
   ```

6. Observe the mock receive:

   ```text
   GET /v1/config?warehouse=fixture HTTP/1.1
   User-Agent: ClickHouse/26.10.3.7 (official build)
   ```

7. Observe ClickHouse return the mock's synthetic response marker in the SQL exception:

   ```text
   CLICKHOUSE_DATALAKE_REMOTE_RESPONSE_CONTROL_20261029
   ```

The PoC prints three `PASS` assertions and deletes only its uniquely named containers/network. It publishes no host ports and contacts no non-fixture service.

# Additional OAuth branch

Setting an attacker-selected `oauth_server_uri` and a synthetic `catalog_credential` caused:

```text
POST /oauth-raw-2 HTTP/1.1
Content-Type: application/x-www-form-urlencoded
Content-Length: 103
```

The request body is constructed from attacker-controlled `auth_scope`, client secret, and client ID. A synthetic 404 body was returned to the SQL caller. This branch is included as supporting evidence, not required for the main PoC.

# Impact

An operator may grant a service account permission to create databases while deliberately withholding source grants so it cannot make external connections. `DataLakeCatalog` defeats that separation. The account can:

- probe HTTP services reachable from the ClickHouse server and permitted by `remote_host_filter`;
- select catalog URL prefixes and query parameters;
- send OAuth-form POST requests to a selected path with controlled credential/scope values;
- receive error status and response-body content in SQL errors;
- persist a catalog definition when a minimally valid config response is supplied, causing later catalog operations to make additional requests.

This can expose internal service responses or reach internal control-plane endpoints that are network-accessible to ClickHouse but not directly reachable by the SQL user. The report does not claim access to hosts denied by `remote_host_filter` or unauthenticated exploitation.

# Root cause

At commit `86e0a62bf7d16aaafcddaf6fe21aa6eaeb2bed77`, `DataLakeCatalog` is registered as external but without `source_access_type`. The adjacent TODO explicitly notes the missing runtime-dependent/composite source-check mechanism:

- `src/Databases/DataLake/DatabaseDataLake.cpp:2076-2088`

When a database engine has no `source_access_type` and `table_engines_require_grant` is disabled, ClickHouse implicitly grants use of that engine regardless of source grants:

- `src/Access/ContextAccess.cpp:313-333`

The REST and OAuth clients then perform network I/O with a host filter but without checking the user's source grant:

- `src/Databases/DataLake/HTTPBasedCatalogUtils.cpp:44-68`
- `src/Databases/DataLake/HTTPBasedCatalogUtils.cpp:109-132`
- `src/Databases/DataLake/RestCatalog.cpp:830-878`

# Suggested remediation

Before any catalog construction, DNS resolution, credential discovery, OAuth exchange, or HTTP request:

1. Determine the catalog endpoint source type and required underlying storage source types from `catalog_type`, endpoint schemes, and table engine selection.
2. Require the corresponding source grants for the query context, including filtered URL checks for both the catalog endpoint and a custom `oauth_server_uri`.
3. For composite catalogs, require every applicable source grant rather than selecting only one static `source_access_type`.
4. Add regression tests asserting that a user with `CREATE DATABASE` but no source grant gets `ACCESS_DENIED` and that the mock server receives zero requests.
5. Preserve `remote_host_filter` as a separate defense; it is not a replacement for user-specific source authorization.

# Known-issue / scope note

The source contains a TODO acknowledging that `DataLakeCatalog` lacks a polymorphic `source_access_type`. I did not find a public GitHub issue describing this concrete authorization bypass, GET/POST SSRF, and response oracle. This may nevertheless be internally known. The affected engine is beta/experimental, so the current Bugcrowd brief should be checked for any explicit exclusion before submission.
