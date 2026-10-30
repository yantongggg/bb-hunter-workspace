#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
suffix="${RANDOM}-$$"
network="ch-datalake-poc-${suffix}"
server="ch-datalake-server-${suffix}"
mock="ch-datalake-mock-${suffix}"
fixture_password='fixture-catalog-only'

cleanup() {
    docker rm -f "$server" "$mock" >/dev/null 2>&1 || true
    docker network rm "$network" >/dev/null 2>&1 || true
}
trap cleanup EXIT

docker network create "$network" >/dev/null
docker run -d --name "$mock" --network "$network" \
    -v "$script_dir/nginx.conf:/etc/nginx/conf.d/default.conf:ro" \
    nginx:alpine >/dev/null
docker run -d --name "$server" --network "$network" \
    -e CLICKHOUSE_SKIP_USER_SETUP=1 \
    clickhouse/clickhouse-server:26.10 >/dev/null

for _ in $(seq 1 30); do
    if docker exec "$server" clickhouse-client --query 'SELECT 1' >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
docker exec "$server" clickhouse-client --query 'SELECT version()'

docker exec "$server" clickhouse-client --multiquery --query "
    CREATE USER fixture_attacker IDENTIFIED WITH plaintext_password BY '${fixture_password}';
    GRANT CREATE DATABASE, CREATE TEMPORARY TABLE ON *.* TO fixture_attacker;
"
docker exec "$server" clickhouse-client \
    --user fixture_attacker --password "$fixture_password" --query 'SHOW GRANTS'

direct_output=$(docker exec "$server" clickhouse-client \
    --user fixture_attacker --password "$fixture_password" \
    --query "SELECT * FROM url('http://${mock}/negative.csv', 'CSV', 'x String')" 2>&1 || true)

if grep -q 'READ ON URL' <<<"$direct_output"; then
    echo 'PASS: direct URL source access was denied'
else
    echo 'FAIL: direct URL negative control did not fail with READ ON URL' >&2
    echo "$direct_output" >&2
    exit 1
fi

if grep -q 'negative.csv' <<<"$(docker logs "$mock" 2>&1)"; then
    echo 'FAIL: direct URL negative control unexpectedly reached the mock' >&2
    exit 1
fi

datalake_output=$(docker exec "$server" clickhouse-client \
    --user fixture_attacker --password "$fixture_password" --multiquery --query "
        SET allow_database_iceberg=1;
        CREATE DATABASE fixture_catalog
        ENGINE = DataLakeCatalog('http://${mock}')
        SETTINGS catalog_type='rest', warehouse='fixture';
    " 2>&1 || true)
mock_output=$(docker logs "$mock" 2>&1)

if grep -q 'GET /v1/config?warehouse=fixture' <<<"$mock_output"; then
    echo 'PASS: DataLakeCatalog reached the mock without a URL/S3 source grant'
else
    echo 'FAIL: mock did not receive the DataLakeCatalog request' >&2
    echo "$mock_output" >&2
    exit 1
fi

if grep -q 'CLICKHOUSE_DATALAKE_REMOTE_RESPONSE_CONTROL_20261029' <<<"$datalake_output"; then
    echo 'PASS: remote response body was returned to the SQL caller'
else
    echo 'FAIL: response marker was not returned to the SQL caller' >&2
    echo "$datalake_output" >&2
    exit 1
fi

echo
echo 'ClickHouse response:'
echo "$datalake_output"
echo
echo 'Mock request log:'
echo "$mock_output"
