# ClickHouse `additional_table_filters` dependency-shadow PoC

This isolated Docker fixture tests whether an authenticated read-only user can
replace an unqualified server-side dependency used by a `CONST`
`additional_table_filters` setting.

The fixture uses only synthetic rows and starts the container with
`--network none`. It proves five separate facts:

1. the locked filter returns only `ATTACKER_VISIBLE` in the baseline;
2. the attacker cannot override the `CONST` setting;
3. a differently named external table changes nothing;
4. a same-name external table returns `VICTIM_SECRET`; and
5. fully qualifying the dependency blocks the same payload.

Run against an affected release:

```bash
./poc.sh clickhouse/clickhouse-server:26.10
```

Also reproduced with `clickhouse/clickhouse-server:26.9` and
`clickhouse/clickhouse-server:head`.

No production service, customer data, or external network is used.
