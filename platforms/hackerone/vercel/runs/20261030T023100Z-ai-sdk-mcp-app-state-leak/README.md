# AI SDK MCP App cross-call state leak — isolated run

## Result

`@ai-sdk/react@4.0.161` was first reproduced three consecutive times in a local
jsdom fixture, then reproduced three more times through the unkeyed
`MessagePart({ part })` wrapper shape published in the official component
reference. Reusing one `experimental_MCPAppRenderer` instance for a new
`toolCallId` without MCP App metadata left the prior untrusted app frame mounted
and sent it both the new tool input and result.

```json
{
  "package": "@ai-sdk/react@4.0.161",
  "officialReferenceWrapperShapeUsed": true,
  "sameCallUpdateReachedApp": true,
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
- A metadata-free update for the original `toolCallId` still reached the app.
  This positive control confirms the cache's legitimate streaming purpose and
  distinguishes it from the missing cross-call scope.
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
`a43d878220d0512e890b0294b22aecb094291e193c9463fde4c95b541b698a9f`

## Triage limitation

Technical confidence is high. The primary MCP Apps tutorial keys each renderer
by `part.toolCallId`, which prevents this transition, but the separate official
component reference publishes an unkeyed wrapper and does not state that React
identity is a security requirement. The feature is experimental, so bounty
acceptance and severity remain lower than the technical confidence. Do not
overstate synthetic canaries as evidence of real customer-data exposure.
