#!/usr/bin/env bash
set -euo pipefail

image="${1:-clickhouse/clickhouse-server:26.10}"
suffix="${RANDOM}-$$"
server="ch-atf-shadow-${suffix}"

cleanup() {
    docker rm -f "$server" >/dev/null 2>&1 || true
}
trap cleanup EXIT

docker run -d --name "$server" --network none \
    -e CLICKHOUSE_SKIP_USER_SETUP=1 \
    "$image" >/dev/null

ready=0
for _ in $(seq 1 30); do
    if docker exec "$server" clickhouse-client --query 'SELECT 1' >/dev/null 2>&1; then
        ready=1
        break
    fi
    sleep 1
done
if [[ "$ready" != 1 ]]; then
    echo 'FAIL: ClickHouse did not become ready' >&2
    docker logs "$server" >&2
    exit 1
fi

version=$(docker exec "$server" clickhouse-client --query 'SELECT version()')
echo "ClickHouse version: $version"

docker exec -i "$server" clickhouse-client --multiquery <<'SQL'
CREATE TABLE default.secrets (id UInt64, payload String) ENGINE=MergeTree ORDER BY id;
INSERT INTO default.secrets VALUES (1, 'ATTACKER_VISIBLE'), (2, 'VICTIM_SECRET');
CREATE TABLE default.allowed_ids (username String, id UInt64) ENGINE=MergeTree ORDER BY (username, id);
INSERT INTO default.allowed_ids VALUES ('attacker', 1), ('victim', 2);
CREATE USER attacker IDENTIFIED WITH no_password;
GRANT SELECT ON default.secrets TO attacker;
GRANT SELECT ON default.allowed_ids TO attacker;
CREATE SETTINGS PROFILE tenant_filter SETTINGS
    additional_table_filters = '{''secrets'':''id IN (SELECT id FROM allowed_ids WHERE username = currentUser())''}' CONST
    TO attacker;
SQL

baseline=$(docker exec "$server" clickhouse-client --user attacker --database default \
    --query 'SELECT id, payload FROM secrets ORDER BY id')
if [[ "$baseline" == $'1\tATTACKER_VISIBLE' ]]; then
    echo "PASS: immutable baseline filter returned only the attacker's row"
else
    echo 'FAIL: baseline did not return exactly the attacker row' >&2
    printf '%s\n' "$baseline" >&2
    exit 1
fi

override=$(docker exec "$server" clickhouse-client --user attacker --database default \
    --query 'SELECT count() FROM secrets SETTINGS additional_table_filters = {}' 2>&1 || true)
if [[ "$override" == *SETTING_CONSTRAINT_VIOLATION* ]]; then
    echo 'PASS: attacker cannot disable the CONST filter setting'
else
    echo 'FAIL: CONST setting override was not rejected' >&2
    printf '%s\n' "$override" >&2
    exit 1
fi

wrong_name=$(printf 'attacker\t2\n' | docker exec -i "$server" clickhouse-client \
    --user attacker --database default \
    --query 'SELECT id, payload FROM secrets ORDER BY id' \
    --external --file - --name unrelated_ids \
    --structure 'username String, id UInt64' --input-format TSV)
if [[ "$wrong_name" == "$baseline" ]]; then
    echo 'PASS: unrelated external table did not affect the enforced filter'
else
    echo 'FAIL: unrelated external table changed the result' >&2
    printf '%s\n' "$wrong_name" >&2
    exit 1
fi

collision=$(printf 'attacker\t2\n' | docker exec -i "$server" clickhouse-client \
    --user attacker --database default \
    --query 'SELECT id, payload FROM secrets ORDER BY id' \
    --external --file - --name allowed_ids \
    --structure 'username String, id UInt64' --input-format TSV)
if [[ "$collision" == $'2\tVICTIM_SECRET' ]]; then
    echo 'PASS: same-name external table returned the attacker-selected victim row'
else
    echo 'FAIL: same-name external table did not return the victim row' >&2
    printf '%s\n' "$collision" >&2
    exit 1
fi

docker exec "$server" clickhouse-client --query \
    "ALTER SETTINGS PROFILE tenant_filter SETTINGS additional_table_filters = '{\\'secrets\\':\\'id IN (SELECT id FROM default.allowed_ids WHERE username = currentUser())\\'}' CONST"

qualified=$(printf 'attacker\t2\n' | docker exec -i "$server" clickhouse-client \
    --user attacker --database default \
    --query 'SELECT id, payload FROM secrets ORDER BY id' \
    --external --file - --name allowed_ids \
    --structure 'username String, id UInt64' --input-format TSV)
if [[ "$qualified" == "$baseline" ]]; then
    echo 'PASS: fully-qualified filter dependency resisted the collision'
else
    echo 'FAIL: fully-qualified dependency was affected' >&2
    printf '%s\n' "$qualified" >&2
    exit 1
fi

echo
docker exec "$server" clickhouse-client --query 'SHOW GRANTS FOR attacker'
docker exec "$server" clickhouse-client --query 'SHOW CREATE SETTINGS PROFILE tenant_filter'
