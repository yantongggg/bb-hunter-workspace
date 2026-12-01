# CTF Lessons 2026-11-07

This is an **exposed regression fixture**, not a blind benchmark. It replays
mistakes observed while working on CSCTF 2026 and checks deterministic policy:

- a checksum, format match, or HTTP 200 is not platform acceptance;
- an exact rejection disproves the submitted candidate;
- broad scanning stops after a service manifest is already known;
- malformed and transport failures trip a circuit breaker.

Run:

```bash
python3 benchmarks/ctf-lessons-20261107/run.py
```

The report is written to `artifacts/ctf-lessons-20261107/`. Do not mix these
seen cases into the sealed or blind evaluation sets.

