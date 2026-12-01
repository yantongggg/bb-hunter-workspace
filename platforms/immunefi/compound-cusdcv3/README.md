# Compound Finance · cUSDCv3

Status: deployed implementation identified; source review in progress; no finding. Official policy snapshot: `policy/official-scope-20261201.md`.

Mainnet proxy implementation and source equivalence: `research/architecture.md`. Next: test fund-moving state transitions and delegated permissions against this version. Avoid public issues and audit root causes.

Latest local discriminator: `runs/20261201T172732Z-stale-index-local/run.md` proves that a 30-year no-accrual warp can make a collateral withdrawal use stale debt; the same call after accrual reverts. This is a documented design choice with no realistic mainnet timing or qualifying loss shown, so it is not a finding.

Only read-only mainnet RPC queries and public source retrieval so far; no mainnet transactions or exploit runs.
