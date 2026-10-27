#!/usr/bin/env python3
"""Compare two sanitized results.jsonl snapshots."""
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("previous", type=Path)
p.add_argument("current", type=Path)
a = p.parse_args()


def load(path: Path):
    if path.name != "results.jsonl":
        p.error("Expected results.jsonl files")
    with path.open(encoding="utf-8") as f:
        return {row["case_file"]: row for line in f if (row := json.loads(line.strip()))}


old, new = load(a.previous), load(a.current)
print("| Case | Previous | Current | HTTP | Body hash |")
print("|---|---|---|---|---|")
for name in sorted(old.keys() | new.keys()):
    before, after = old.get(name, {}), new.get(name, {})
    bhash = (before.get("response_sha256") or "-")[:12]
    ahash = (after.get("response_sha256") or "-")[:12]
    print(
        f"| {name} | {before.get('verdict', '-')} | {after.get('verdict', '-')} | "
        f"{before.get('status', '-')} → {after.get('status', '-')} | {bhash} → {ahash} |"
    )
