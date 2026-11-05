# Security Research Command Center analytics export v1

This is a read-only, versioned contract. It does not modify the existing Claude-built
frontend and does not authorize target execution, finding confirmation, submission or
automatic exchange writes.

Generate a payload with:

```bash
python3 tools/export_security_analytics.py \
  --output artifacts/security-research-analytics-v1.sample.json
```

The JSON Schema is `contracts/security-research-analytics.v1.schema.json`. A future
`src/api/types.ts` consumer can map the top-level payload to:

- `schema`, `generated_utc`, `source_commit`;
- `records: AnalyticsRecord[]`;
- `metrics: AnalyticsMetrics`;
- `omissions: AnalyticsOmission[]`.

Every record has a stable record ID, timestamp, source ID/path/hash, provenance producer
and references, verification status, and a closed set of sanitized attributes. The export
intentionally excludes titles, claims, observations, evidence bodies, exploit steps,
flags, credentials, cookies and raw traffic.

## Record semantics

- `ctf_outcome`: only structured outcomes explicitly marked verified/passed/solved.
- `finding_lifecycle`: hypothesis/finding status without vulnerability detail.
- `research_partner`: RC, FB, RQ, REVIEW and ACK activity. A reviewed RC is `reviewed`,
  never a verified vulnerability. An FB `VALIDATED` outcome is at most
  `independently_validated`, never vendor accepted.
- `model_adoption`: hash-bound enriched evidence of model consideration/adoption.
- `model_review` and `deepseek_review`: advisory/review metadata when timestamped records
  exist; advice cannot change evidence.
- `model_run`: model identifier and aggregate request/token/runtime fields only.
- `evidence_integrity`: schema-validated sanitized evidence metadata.
- `vendor_acceptance`: emitted only from an explicit vendor acceptance record; none is
  inferred from reports, local validation or prose.

Metrics are separate: adoption rate, useful experiment rate, independent-validation rate,
false-confirmation rate and actual vendor-acceptance rate. Missing denominators or missing
authoritative data are `null`, not zero and not guessed. `record_counts` reports only
exported records, including explicit zeroes for supported record types. Adoption rate uses
all source-linked enriched adoption evidence plus frozen benchmark adoption rows; the other
benchmark rates come from the frozen Phase 4 summary when present.

The exporter validates ACK hashes against their referenced FB/RQ and validates every final
payload against the schema with date-time format checking. Unsupported, invalid or
untimestamped sources are listed under `omissions` rather than silently converted.

## Phase 5 compatibility

The `bb-hunter.security-research-analytics.v1` envelope and legacy scalar metrics remain
available. Phase 5 adds the versioned `bb-hunter.security-research-metrics.v1` operand
contract. Loose v1 consumers may ignore it; strict schema consumers must update to the
current v1 schema before accepting the additive extension.

`record_id` now includes the immutable activity kind (`RC`, `REVIEW`, `FB`, `RQ`, or
`ACK`). The underlying `source.id`, source path and content hash remain unchanged. This
repairs RC/REVIEW collisions without rewriting provenance or dropping history, and the
new identity is stable across repeated exports. Dashboard composite identity
(`record_id + source.path`) remains supported until older v1 snapshots are retired.
