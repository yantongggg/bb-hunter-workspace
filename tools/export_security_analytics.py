#!/usr/bin/env python3
"""Generate the versioned read-only Security Research Command Center export."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from bbintel.analytics_export import write_export


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = write_export(args.root.resolve(), args.output.resolve())
    print(json.dumps({"output": str(args.output), "records": len(payload["records"]),
                      "metrics": payload["metrics"], "omissions": len(payload["omissions"])},
                     indent=2))


if __name__ == "__main__":
    main()
