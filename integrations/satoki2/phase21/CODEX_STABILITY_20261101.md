# Codex CLI stability gate — 2026-11-01

## Outcome

GO to start a new matched run. This is an operational readiness decision, not
evidence of autonomous discovery uplift.

- Codex CLI: `0.165.0`
- Authentication: ChatGPT login status returned success
- Model: `gpt-6.1-sol`
- Direct BB Hunter adapter: 3/3 consecutive structured calls succeeded
- SATOKI2 planning-only adapter: 3/3 consecutive structured calls succeeded
- SATOKI2 pin: `1b4d4aef978189584717117ab750b0d13e725d37`
- Target traffic during preflight: none
- Automatic retries: none
- Runtime: 47.17 seconds

The SATOKI2 no-target probes all selected `pause`, as expected. The gate does
not expose a surface catalog, actor credentials, oracle facts, or an HTTP
executor.

## Remediation

Codex subprocess failures are now classified as authentication, hardware-key,
policy, rate-limit, model availability, server, transport, schema,
configuration, provider, timeout, or generic CLI failures. Evidence retains
only the class, retry eligibility, exit code, and stdout/stderr byte counts.
Raw provider output is not persisted because it can contain sensitive request
material.

`retry_eligible` is diagnostic only. Neither the planner nor the benchmark
automatically retries an interrupted model call. This preserves failed trials
and unknown token usage instead of manufacturing a completed result.

The Phase 2.1 benchmark now requires a matching successful preflight artifact
for the same model and SATOKI2 pin. Its final report records the preflight hash,
and each interrupted run records its sanitized provider failure metadata.

## Limitation

The historical interrupted trials did not retain provider stderr, so their
specific root cause remains unknowable and must stay classified as provider
interruptions. Passing this gate shows current readiness only; it does not
guarantee that a long benchmark will not encounter a later provider outage.
