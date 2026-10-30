# DataLakeCatalog source-grant bypass PoC

This PoC uses only disposable Docker containers on a private Docker network. It publishes no host ports and contacts no public or third-party service.

## What it proves

The fixture user has `CREATE DATABASE` and `CREATE TEMPORARY TABLE`, but no `READ` or `WRITE` grant on `URL`, `S3`, or another external source.

1. A direct `url()` request is rejected with `READ ON URL` before a network request is made.
2. `CREATE DATABASE ... ENGINE = DataLakeCatalog` from the same user sends an HTTP request to the supplied catalog endpoint.
3. The mock's 404 response marker is returned to the user in the ClickHouse exception.

This demonstrates a source-access-control bypass and a host-filter-constrained SSRF/response oracle. It does **not** bypass ClickHouse's `remote_host_filter`.

## Run

Requirements: Docker with Linux containers and network access to pull the two official images if they are not already cached.

```bash
./poc.sh
```

Expected summary:

```text
PASS: direct URL source access was denied
PASS: DataLakeCatalog reached the mock without a URL/S3 source grant
PASS: remote response body was returned to the SQL caller
```

The script removes only the uniquely named containers and Docker network it creates.
