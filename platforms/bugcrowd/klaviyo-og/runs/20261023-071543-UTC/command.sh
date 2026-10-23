#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python3 tools/run_cases.py --platform bugcrowd --target klaviyo-og --case AUTHZ-003-reverse-cross-account-detail.json --execute --timeout 12
