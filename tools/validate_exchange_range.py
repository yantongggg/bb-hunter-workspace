#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

from bbintel.exchange_policy import validate_range


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate additive exchange commits")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    args = parser.parse_args()
    print(json.dumps(validate_range(args.repo, args.base, args.head), indent=2))


if __name__ == "__main__":
    main()
