#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python3 tools/run_cases.py --platform bugcrowd --target bitso-mbb-og --case BASE-001-public-home.json --execute --timeout 12
