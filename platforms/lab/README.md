# Lab targets

Local evaluation only. `lab: true` in `target.json` allows `http://127.0.0.1`. These are not bug bounty programs.

```bash
python3 tools/lab_server.py --port 8471
export BB_TOKEN_A=token-a BB_TOKEN_B=token-b
python3 tools/run_cases.py --platform lab --target shop-lab --execute
python3 tools/bbctl.py evaluate
```
