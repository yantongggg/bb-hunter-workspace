# AI SDK MCP App cross-call state leak — isolated run

## Result

`@ai-sdk/react@4.0.161` was reproduced three consecutive times in a local
jsdom fixture. Reusing one `experimental_MCPAppRenderer` instance for a new
`toolCallId` without MCP App metadata left the prior untrusted app frame mounted
and sent it both the new tool input and result.

```json
{
  "package": "@ai-sdk/react@4.0.161",
  "oldAttackerFrameRemainedMounted": true,
  "victimInputSentToOldApp": true,
  "victimOutputSentToOldApp": true,
  "messagesStayedBoundToProxyOrigin": true,
  "keyedRemountPreventedLeak": true,
  "capturedMethods": [
    "ui/notifications/tool-input",
    "ui/notifications/tool-result"
  ]
}
```

## Controls

- The second tool part had a different `toolCallId` and no MCP App metadata.
- The resource came from the renderer's `loadResource` path; the caller did not
  pin a stale resource prop.
- `postMessage` stayed bound to the configured proxy origin, ruling out origin
  spoofing as the cause.
- Changing the React key to the victim `toolCallId` forced a remount, removed
  the stale frame, and prevented the leak.
- Only synthetic canaries were used; no remote MCP server or Vercel service was
  contacted.

## Source

- Upstream commit: `f8507823abe78471d6b3cfa2da91a63118edbff4`
- Affected cache: `packages/react/src/mcp-apps/app-renderer.tsx`, where
  `cachedApp` is retained by `resourceUri` but not scoped to `part.toolCallId`.
- Public searches found no issue, PR, or disclosed report describing this exact
  stale-app cross-tool state leak.

## Replay

```bash
cd /Users/claw/bb/labs/ai-sdk-mcp-app-state-leak
npm ci
npm run poc
```

PoC file SHA-256:
`98a66655f3afc8548a9299c1cc220408e46040c6cff3896974dba166af9a2585`

## Triage limitation

Technical confidence is high, but submission readiness is not. The primary
MCP Apps tutorial keys each renderer by `part.toolCallId`, which prevents this
transition. The reference component API also supports changing `part` props
without stating that component identity is a security requirement. Establish a
normal supported unkeyed integration path before submission; do not overstate
impact based only on a caller that ignores the keyed tutorial example.
