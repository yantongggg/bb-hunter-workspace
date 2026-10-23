#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -d .git ]]; then echo 'Clone the repository first.' >&2; exit 1; fi
if [[ -z "$(git remote get-url origin 2>/dev/null || true)" ]]; then echo 'Missing Git origin.' >&2; exit 1; fi
msg="$*"
if [[ -z "$msg" ]]; then msg="chore: save sanitized research"; fi
git add -A
git diff --cached --check
if git diff --cached --name-only | grep -Eiq '(^|/)(secret|credential|cookie|raw|capture|private)(/|\.|$)|\.(har|pcap|key|pem|p12)$'; then
  echo 'Sensitive filename staged; review and unstage before retrying.' >&2
  exit 1
fi
if git diff --cached --quiet; then echo 'Nothing to push.'; exit 0; fi
git commit -m "$msg"
git push -u origin HEAD
