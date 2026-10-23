# MCP host root baseline · 2026-10-23 08:11 UTC

- Target was the explicitly listed `http://mcp.klaviyo.com/` root.
- One unauthenticated GET, with redirects disabled, returned HTTP 301 and `Location: https://mcp.klaviyo.com/`.
- The redirected HTTPS URL was not followed or tested because the brief entry shown to the researcher specified the HTTP URL. This only establishes a redirect at the listed root, not a vulnerability or coverage of MCP operations.
