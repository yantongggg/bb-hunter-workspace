# Run 20261023-112751-UTC

Target: bugcrowd/launchdarkly-mbb-og
Cases: 2
Summary: {'PASS': 2, 'FAIL': 0, 'OBSERVED': 0, 'ERROR': 0}
No raw HTTP bodies or credentials stored.

| Case | Method / Path | HTTP | Verdict |
|---|---|---|---|
| BASE-001 | GET /api/v2/projects | 401 | PASS |
| BASE-002 | GET /private/ | 404 | PASS |

Replay with command.sh (supply any local credential variables again).
PASS/FAIL alone does not confirm a vulnerability.
