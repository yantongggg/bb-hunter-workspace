---
name: uat-case-result-md
description: "Record every test case and result in UAT-CASES.md. Invoke after a hunt session, case run, or when the user asks to persist UAT results."
---

# UAT case results

把全部testcase 和 result记录起来 in `UAT-CASES.md` at the target root or `research/UAT-CASES.md`.

Allowed results: `pass`, `fail`, `blocked`, `untested`. An empty observation is `untested`, never `pass`.

```bash
python3 -c "from uat_matrix import write; from pathlib import Path; write(Path('UAT-CASES.md'), rows)"
```

Preserve any prior file content; append the matrix. Do not overwrite earlier hunt notes.
