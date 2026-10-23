# Low-rate in-scope infrastructure baseline

Date: 2026-10-23 UTC. Eight explicitly listed IP addresses were selected for a small reachability sample. One TCP connection per port was attempted sequentially with a two-second timeout and a pause between attempts. This was not a vulnerability scan.

| IP | TCP 80 | TCP 443 |
|---|---|---|
| 18.144.159.16 | closed or filtered | closed or filtered |
| 3.208.141.108 | closed or filtered | closed or filtered |
| 3.222.226.200 | closed or filtered | closed or filtered |
| 54.160.106.200 | closed or filtered | closed or filtered |
| 50.18.34.165 | closed or filtered | closed or filtered |
| 64.125.104.195 | closed or filtered | open |
| 82.144.244.58 | closed or filtered | closed or filtered |
| 12.109.179.242 | closed or filtered | closed or filtered |

The four other listed addresses in `64.125.104.194–198` were separately checked once on TCP 443; only `.195` connected. PTR for `.195` was under a Zayo reverse zone. Its TLS certificate identified a Cisco `dynamic-m.com` host. A single HTTPS HEAD to the listed IP timed out waiting for an HTTP status line. These observations do not establish that the service is vulnerable, and no further interaction was made.

No credentials, cookies, or response bodies were sent or saved. The other program infrastructure targets remain untested.
