#!/usr/bin/env bash
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
python3 tools/run_cases.py --platform bugcrowd --target launchdarkly-mbb-og --case AUTHZ-001-own-projects.json --execute --timeout 12
