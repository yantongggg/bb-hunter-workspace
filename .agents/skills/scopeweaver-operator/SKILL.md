---
name: scopeweaver-operator
description: "Connect Codex to a local ScopeWeaver/ARTEX backend through its read-first MCP adapter, inspect jobs and findings, and document reproducible authorized lab results."
---

# ScopeWeaver Operator

ScopeWeaver is a standalone multi-agent pentesting server and interface. Codex accesses it through the adapter in the external ScopeWeaver checkout; a project skill alone does not install or launch the backend.

1. Read integrations/scopeweaver/README.md when the adapter is unavailable. Do not assume the server is installed or ready.
2. Check scopeweaver_health, then inspect tasks, coverage and findings with the MCP tools. Distinguish queued, running, completed, failed and unverified results.
3. Task creation and pause/resume require the separate SCOPEWEAVER_ALLOW_WRITES=true setting. When asked to run a job, use only the specified lab or explicitly authorized test scope; record exactly what was submitted and confirm the returned task ID. Never infer completion from task creation.
4. Validate findings independently with the user's CTF fixture or bug bounty case definitions. An autonomous scan finding is a lead until supported by a reproducible observation.
5. Save sanitized task metadata, test dates, coverage and evidence references under ctf/<event>/<challenge>/runs/ or platforms/<platform>/<target>/runs/. Do not commit credentials, target secrets, raw traffic or other sensitive evidence.
6. If the MCP adapter or backend fails, report which component failed: Node adapter, HTTP server, PostgreSQL, authentication, configured model, or task status. Never silently retry writes that may already have been accepted.

## Important boundaries

- The bundled MCP adapter exposes health and read tools, plus optional task control; it does not expose arbitrary shell/HTTP actions to Codex.
- The ScopeWeaver backend needs its own configured LLM API or Ollama instance. A Codex sign-in/subscription is not automatically a ScopeWeaver API credential.
- The project intentionally does not vendor or execute upstream ARTEX/ScopeWeaver source. Review upstream updates before changing the pinned revision.
