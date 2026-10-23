#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
OWNER="yantongggg"
REPO="bb-hunter-workspace"
command -v gh >/dev/null || { echo 'Install GitHub CLI, then gh auth login.' >&2; exit 1; }
gh auth status >/dev/null
if gh repo view "$OWNER/$REPO" >/dev/null 2>&1; then
  echo "Remote already exists. Clone: git clone https://github.com/$OWNER/$REPO.git" >&2
  exit 1
fi
if [[ ! -d .git ]]; then git init -b main; fi
if [[ -z "$(git rev-parse --verify HEAD 2>/dev/null || true)" ]]; then
  git add -A
  git commit -m "chore: initialize private BB Hunter Workspace"
fi
gh repo create "$OWNER/$REPO" --private --source=. --remote=origin --push
