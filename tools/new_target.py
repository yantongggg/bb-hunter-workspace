#!/usr/bin/env python3
"""Create per-platform target directory from templates; never sends HTTP."""
import argparse, json, re, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def valid_slug(s):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", s):
        raise argparse.ArgumentTypeError("Target must contain lowercase letters, digits or hyphens, length 2-63")
    return s
p=argparse.ArgumentParser()
p.add_argument("--platform",required=True,choices=("bugcrowd","yeswehack","hackerone"))
p.add_argument("--target",required=True,type=valid_slug)
a=p.parse_args()
dest=ROOT/"platforms"/a.platform/a.target
if dest.exists(): p.error("Target already exists: "+str(dest))
shutil.copytree(ROOT/"templates"/"target",dest)
for name in ("README.md","target.json"):
    f=dest/name
    f.write_text(f.read_text(encoding="utf-8").replace("{{TARGET}}",a.target).replace("{{PLATFORM}}",a.platform),encoding="utf-8")
json.loads((dest/"target.json").read_text(encoding="utf-8"))
print("Created:",dest.relative_to(ROOT))
print("Edit target.json and cases; dry-run before execution.")
