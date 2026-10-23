# ScopeWeaver + Codex integration

ScopeWeaver is the English/Korean localization of ARTEX discussed in the linked Reddit post. Both links describe the same project family; a second ARTEX installation is unnecessary.

This repository keeps the adapter instructions and a pinned bootstrap recipe. **It does not contain ScopeWeaver's AGPL-3.0 application code, run services automatically, or supply an LLM API key.** Upstream: https://github.com/cskwork/scopeweaver

Reviewed starting point: dev commit f354c9201eefe29abbde6b3797f07c59112ee1be. Review its changelog and verification notes before changing the pin.

## 1. Prepare the external checkout on your own computer

Requirements: git, Docker Desktop + Docker Compose, Node.js 22+ and npm. From the bb-hunter-workspace root:

~~~bash
bash integrations/scopeweaver/bootstrap.sh
~~~

The script checks out the pinned source under tools/_external/scopeweaver/ and installs only the adapter's locked Node dependencies with lifecycle scripts disabled. This external directory is Git-ignored. It does not start a backend or modify Codex global configuration.

## 2. Start the separate server

~~~bash
cd tools/_external/scopeweaver
cp .env.example .env
~~~

Edit the local .env: replace POSTGRES_PASSWORD with a unique password. Choose either an LLM API key in .env/UI or a supported local Ollama model. **Do not commit .env or put your secret into config checked into this repository.**

Before Docker starts, change the upstream docker-compose.yml published port from 8787:8787 to 127.0.0.1:8787:8787 so the web dashboard stays on your computer's loopback interface. The adapter itself uses 127.0.0.1:8787.

~~~bash
docker compose up -d --build
~~~

Open http://127.0.0.1:8787/setup and create an admin password. Keep the credentials for your own local environment. ScopeWeaver requires PostgreSQL and a configured LLM for actual autonomous tasks; the first successful dashboard load alone does not establish LLM readiness.

The project's README also documents the bundled optional Ollama Compose profile if you want local inference. Cloud model choices can send challenge or target information to their provider.

## 3. Connect ScopeWeaver to Codex

The pinned checkout already contains an official adapter in adapters/agent/. In your Mac terminal, with the intended credentials set through your shell or secret manager, run:

~~~bash
export SCOPEWEAVER_URL=http://127.0.0.1:8787
export SCOPEWEAVER_PASSWORD='replace-with-your-existing-scopeweaver-admin-password'
codex mcp add scopeweaver -- node "/ABSOLUTE/PATH/TO/bb-hunter-workspace/tools/_external/scopeweaver/adapters/agent/src/mcp.js"
codex mcp list
~~~

Replace the absolute path with the real location of your clone. For explicit environment forwarding, use the template in codex-mcp.example.toml in your user Codex config (usually ~/.codex/config.toml); do not put passwords into that TOML file.

By default, the adapter is **read-only**. To allow the user to schedule or pause jobs, set SCOPEWEAVER_ALLOW_WRITES=true for the Codex process and restart the MCP connection. Creating a task can begin work immediately if a model is configured. The adapter can inspect health, tasks, coverage and findings; it does not make ScopeWeaver's scanner run inside Codex.

Use the $scopeweaver-operator skill to inspect ScopeWeaver tasks. Use $ctf-solver for the hands-on solve.py / writeup workflow.

## 4. Verify each layer

~~~bash
node --version                # Node 22+
docker compose ps             # while inside tools/_external/scopeweaver
codex mcp list
~~~

- ScopeWeaver dashboard should load at http://127.0.0.1:8787.
- MCP health should report whether the backend and LLM are ready.
- Read-only list_tasks should work after login.
- A lab task should be considered complete only after task state and findings are inspected.

## Notes

- ScopeWeaver's own API/backend needs an independently configured model provider or Ollama. A ChatGPT/Codex subscription is not an automatic OpenAI API key for the server.
- This is an autonomous security-testing service; prefer isolated CTF targets and your own lab fixtures before evaluating any authorized bounty program.
- Current pin was selected on 2026-10-23 from the project's dev branch; upstream verification notes acknowledge tests and limitations. Don't treat upstream self-reported results as independently verified here.
- Update deliberately after checking upstream changes; the bootstrap refuses to touch a preexisting checkout, so it never overwrites local research.
- Upstream license and notices remain in the separate checkout: AGPL-3.0. No code has been copied into this workspace.
