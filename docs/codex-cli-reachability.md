# Codex CLI planner reachability

The cloud task has an installed Codex CLI. `codex login status` reports `Logged in using ChatGPT`. The redacted `codex doctor --json` report marks `auth.credentials` as OK, `network.provider_reachability` as failed, and `network.websocket_reachability` as a warning. An unauthenticated HTTPS HEAD request to `https://chatgpt.com/` fails at proxy CONNECT with HTTP 403, as does `https://bugcrowd.com/`. The task's managed environment reports an enforced restricted network policy with no custom allowed hosts; `/etc/codex/network-policy.json` has zero HTTP egress rules. This evidence places the failure before model authentication. It does not prove that credentials would succeed after the destination is permitted.

The investigator uses the officially installed `codex exec` CLI and the existing subscription login. It passes a supported configuration override for reasoning effort, requests a JSON-schema-constrained answer, and validates the returned choice against observed options. It does not read or copy authentication files. No Grok CLI was installed in this cloud executor.

## Verify on the existing authenticated local Mac

In a terminal on the connected Mac, run:

```bash
codex login status
codex doctor --summary
tmp_dir="$(mktemp -d)"
codex exec --ephemeral --skip-git-repo-check --sandbox read-only -C "$tmp_dir" \
  -c 'model_reasoning_effort="low"' -o "$tmp_dir/answer.txt" \
  'Return only JSON: {"ok":true}'
cat "$tmp_dir/answer.txt"
```

Expected success is CLI exit code 0 and a JSON answer. If the Mac succeeds while the cloud task still receives proxy CONNECT 403, the difference is environment egress policy. If the Mac fails, use the redacted `codex doctor --summary` and the sanitized CLI error to distinguish network reachability from authentication or CLI configuration. Do not print session files, copy credentials, unset the cloud proxy, or route through an unapproved tunnel. Then run `python3 tools/demo_autonomous_lab.py --planner codex --validate` from the PR checkout to test model-selected experiments end to end.
