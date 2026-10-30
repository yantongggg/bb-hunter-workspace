# Row-policy external-table shadowing PoC

This PoC runs an official ClickHouse release in one disposable, network-isolated Docker container. It uses only synthetic rows and removes the uniquely named container on exit.

## What it proves

An authenticated read-only user is subject to a persistent row policy whose predicate consults an allowlist table:

```sql
id IN (SELECT id FROM allowed_ids WHERE username = currentUser())
```

The baseline returns only the attacker's row. The same user then supplies a client-side external table named `allowed_ids`. ClickHouse resolves the policy dependency to that untrusted table and returns a victim row that the persistent policy hid.

Controls prove that:

- an external table with a different name does not change the result;
- an external table containing only the attacker's allowed ID does not change the result;
- qualifying the policy dependency as `default.allowed_ids` prevents the bypass;
- the attacker has only `SELECT` grants and cannot alter the policy or protected table.

## Run

```bash
./poc.sh clickhouse/clickhouse-server:26.10
./poc.sh clickhouse/clickhouse-server:26.9
./poc-http.sh clickhouse/clickhouse-server:head
```

Expected assertions:

```text
PASS: baseline policy returned only the attacker's row
PASS: unrelated external table did not affect the policy
PASS: same-name external table selected the attacker-chosen victim row
PASS: fully-qualified policy dependency resisted external-table shadowing
```

No public service, ClickHouse Cloud deployment, or third-party data is contacted.

`poc-http.sh` binds the container's HTTP interface only to a random `127.0.0.1` host port and demonstrates the same bypass through an ordinary multipart HTTP request. The native-protocol PoC keeps its container completely network-isolated.
