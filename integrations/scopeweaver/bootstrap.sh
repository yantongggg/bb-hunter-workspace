#!/usr/bin/env bash
set -euo pipefail

workspace_root="$(cd "$(dirname "$0")/../.." && pwd)"
checkout_dir="$workspace_root/tools/_external/scopeweaver"
source_repo="https://github.com/cskwork/scopeweaver.git"
pinned_commit="f354c9201eefe29abbde6b3797f07c59112ee1be"

for executable in git node npm; do
  if ! command -v "$executable" >/dev/null 2>&1; then
    printf 'Missing requirement: %s\n' "$executable" >&2
    exit 1
  fi
done

node_major="$(node -p 'Number(process.versions.node.split(".")[0])')"
if [ "$node_major" -lt 22 ]; then
  printf 'ScopeWeaver MCP adapter needs Node.js 22 or later.\n' >&2
  exit 1
fi

if [ -e "$checkout_dir" ]; then
  printf 'Existing checkout was preserved: %s\n' "$checkout_dir" >&2
  printf 'Review it manually; this script does not overwrite or update existing files.\n' >&2
  exit 1
fi

mkdir -p "$workspace_root/tools/_external"
git clone --branch dev "$source_repo" "$checkout_dir"

if ! git -C "$checkout_dir" cat-file -e "$pinned_commit^{commit}"; then
  printf 'Pinned ScopeWeaver commit was not present after cloning; stop and inspect.\n' >&2
  exit 1
fi

git -C "$checkout_dir" checkout --detach "$pinned_commit"
(
  cd "$checkout_dir/adapters/agent"
  npm ci --ignore-scripts
)

printf '\nPrepared ScopeWeaver source at %s\n' "$checkout_dir"
printf 'It is not running. Follow integrations/scopeweaver/README.md for Docker, login and Codex MCP configuration.\n'
