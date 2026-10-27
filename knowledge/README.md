# Knowledge layers

| Layer | Path | Meaning |
|---|---|---|
| 1 Sources | `layer1-sources/` | Public research, standards, academy, write-ups. Unverified until reproduced. |
| 2 Verified | `layer2-verified/` | Reproduced experiments and validated findings. |
| 3 Techniques | `layer3-techniques/` | Reusable technical understanding. |
| 4 Skills | `layer4-skills/` plus `.agents/skills/` | Operational procedures that apply a technique. |
| Failed | `failed/` | Invalid assumptions and failed experiments. Kept on purpose. |

Seed and retrieve:

```bash
python3 tools/bbctl.py knowledge seed
python3 tools/bbctl.py knowledge retrieve --query "BOLA export"
python3 tools/bbctl.py knowledge stats
```

`verification_status` distinguishes `unverified`, `playbook-derived`, `source-extracted`, `lab-validated`, `experimentally-validated`, `failed`, and `superseded`. Retrieval never treats a record as ground truth by default.
