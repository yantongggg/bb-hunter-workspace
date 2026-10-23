# Hosted Page forwarded-host boundary · 2026-10-23 08:16 UTC

- Target: self-owned B live page `https://company2-sa2nwi.myklpages.com/l/RyVy8q`, under the explicitly listed Hosted Pages wildcard.
- One baseline GET and two GETs adding either `X-Forwarded-Host` or `Forwarded: host=` with the self-owned A page hostname were sent. No other hostnames or paths were tried.
- All three responses were HTTP 200, exactly 5,675 bytes, with the same SHA-256 digest prefix `dfecffc95ebe` and no `Location` header.
- The forwarded host headers did not visibly alter the B page response. This is a negative result for these two header forms only; no vulnerability confirmed.
