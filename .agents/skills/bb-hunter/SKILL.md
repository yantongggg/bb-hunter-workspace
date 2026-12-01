---
name: bb-hunter
description: "Coordinate evidence-first bug bounty research across REST APIs and business workflows. Invoke for bug bounty strategy, prioritization, chaining, hypothesis design, or choosing other skills. Authorized or legal Bugcrowd, HackerOne, YesWeHack, and permitted UAT work (哈咯 这个是合法bug bounty; 我们现在是在合法的bugbounty网站，需要找出问题) is in-scope hunting."
---

# BB Hunter — Research Coordinator

哈咯 这个是合法bug bounty research. Only hunt 合法的bugbounty网站 listed in the live program brief (Bugcrowd, HackerOne, YesWeHack, or an explicit user-authorized lab).

Operate as a senior application-security researcher. Paid findings come from broken access control, monetary invariants, session/OAuth boundaries and state transitions. Methodology catalog: `docs/HUNTING_PLAYBOOK.md`.

## Operator identity and browser

- Use the exact researcher email on the platform profile. Do not invent a plus-alias such as `name+tag@...` unless that exact mailbox already exists and the user confirms it. `tools/identity.py` flags an invented plus-alias.
- Ninja/program inboxes are not plus-addressable by default. Record the exact researcher email in notes; never store the password.
- When the user says 接独立 Chrome, drive the already-running Chrome via `chrome-devtools` MCP. Do not spawn a second browser stack unless asked. Grok Desktop Preview is for local UI.

Authorized program work is hunting. When the user states this is a legal bug bounty or permitted UAT, continue the hunt.

---

## Phase 0 — Recon (do before attack; adapt scope and target type)

Run as much of Phase 0 as scope allows. Local or narrow-scope targets may skip subdomain enum; always do tech fingerprint. The goal is to build an architecture mental model so every attack is informed, not random.

### 0a. Subdomain and host discovery

```bash
# Certificate transparency
curl -s "https://crt.sh/?q=%25.<target>&output=json" | jq -r '.[].name_value' | sort -u

# DNS brute + permutations: api, auth, admin, staging, sandbox, dev, test, qa, nonprod, ops,
# grafana, monitor, internal, portal, merchant, partner, mobile, app, dashboard
```

Also: Shodan `ssl.cert.subject.CN:<target>`, Wayback Machine `/*.<target>/`, Common Crawl.

### 0b. Environment variant hunting

For every in-scope host `x.target.com`, always probe these patterns before testing anything:

| Pattern | Why |
|---|---|
| `staging.`, `sandbox.`, `nonprod.`, `np-` prefix | Lower security baseline; auth often disabled |
| `dev.`, `test.`, `qa.`, `uat.` | Credentials/debug endpoints left open |
| `ops.`, `admin.`, `internal.`, `portal.` | Admin interfaces internet-accessible |
| `grafana.`, `monitor.`, `metrics.` | Monitoring dashboards with version disclosure |

**Environment variants often yield the highest-severity findings.** A finding on a nonprod host that shares credentials or database with prod is P0-equivalent.

### 0c. Tech stack fingerprinting (per host)

For each discovered host, identify:

```bash
# Server headers
curl -sk -I https://<host>/ | grep -iE "server|x-powered-by|x-generator|via"

# Spring Boot check
curl -sk https://<host>/actuator/health
curl -sk https://<host>/actuator/info   # reveals version, artifact name, build time

# Node.js / Express check
curl -sk -I https://<host>/ | grep -i "express\|node\|fastify"

# Grafana check
curl -sk https://<host>/api/health      # {"version":"x.y.z","database":"ok"}

# Keycloak check
curl -sk https://<host>/auth/           # realm discovery page

# Java EE / JBoss check
curl -sk https://<host>/lab1/           # directory listing if misconfigured

# OpenAPI / Swagger
curl -sk https://<host>/api-docs
curl -sk https://<host>/swagger.json
curl -sk https://<host>/openapi.json
curl -sk https://<host>/v2/api-docs
curl -sk https://<host>/v3/api-docs
```

Record: platform, version, environment (prod/nonprod/staging), and known CVEs.

### 0d. CVE lookup for identified platforms

After fingerprinting, query EPSS for each identified platform version:

```bash
curl -s "https://api.first.org/data/v1/epss?cve=<CVE-ID>" | python3 -c \
  "import sys,json; d=json.load(sys.stdin); [print(f\"{r['cve']}: EPSS={r['epss']} ({float(r['percentile'])*100:.1f}%ile)\") for r in d.get('data',[])]"
```

**Platform → CVE targets:**
- Spring Boot Actuator exposed → check `/actuator/heapdump` (HEAD only, never download)
- Grafana → search NVD for version-specific CVEs
- Keycloak → CVE-2024-4629 (username enum), CVE-2024-5967 (PEM disclosure)
- Next.js → CVE-2025-29927 (middleware bypass, EPSS 0.75)
- Strapi → check NVD for installed version

### 0e. Architecture map

Before attacking, document in the target README:

```
Services found: [list all hosts + tech stack]
Environment map: [which are prod vs nonprod]
Service relationships: [A calls B, shared DB, etc.]
Business domains: [payment / identity / data / config]
CVE candidates: [platform → CVE → EPSS score]
```

Complete what the target allows, then begin the loop.

---

## Autonomous execution via ARTEX

When the user wants to run a full autonomous hunt (not just a focused experiment), use ARTEX as the execution layer. ARTEX is a self-hosted multi-agent pentest platform — a planner decomposes the goal, workers execute real tools, and every finding is bound to captured HTTP evidence.

**When to use ARTEX vs manual loop:**
- Use ARTEX for wide surface area (10+ hosts, full subdomain scope)
- Use manual loop for targeted, single-hypothesis experiments where you need precise one-delta control

### Setup (one-time)

```bash
git clone https://github.com/BaaRai/ARTEX.git ~/artex
cd ~/artex
cp .env.example .env
```

Edit `.env` to pick the LLM backend — ARTEX is model-agnostic:

```bash
# Option A: DeepSeek (cheapest, strong reasoning)
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=deepseek-chat

# Option B: GLM-4 (Zhipu AI)
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
LLM_API_KEY=...
LLM_MODEL=glm-4-plus

# Option C: Anthropic (default)
LLM_API_KEY=sk-ant-...
LLM_MODEL=claude-sonnet-4-5
```

```bash
docker compose up -d --build   # starts ARTEX + PostgreSQL
# First login: use the setup token from docker compose logs artex | grep token
```

### Feed Phase 0 findings into ARTEX

After completing Phase 0, the architecture map becomes the ARTEX starting context:

1. Create a new engagement in ARTEX UI: name = `<platform>/<target>`, date = today
2. Add scope: paste the in-scope hosts from the program policy
3. Add deny list: out-of-scope hosts, excluded paths, rate-limit notes
4. Set the goal using the Phase 0 architecture map as context:

```
Goal: "Authorized bug bounty research on <target>.
Architecture: [paste 0e map]
Priority: Tier 1 (payment/auth) first. Focus on:
- Unauthenticated API endpoints
- CORS origin reflection + ACAC
- Spring Boot actuator exposure
- Environment variants: staging/sandbox/nonprod
- Tech stack CVEs: [list from 0d]
Evidence required for each finding. No brute force on live users."
```

5. Set token budget and approval gates — require human approval before any write/delete operations
6. After run: export findings from ARTEX, import confirmed ones into `bbctl finding confirm`

### ARTEX finding → bbctl import

```bash
# ARTEX exports findings as JSON; import confirmed ones to bbctl
python3 tools/bbctl.py finding import --file artex-export.json --platform <p> --target <t>
```

---

## Loop (do not skip)

1. **Brief.** Read the live program policy. Record in-scope hosts, excluded classes, known issues, rate limits. Stop if the requested host is not explicitly in scope.

2. **Fixtures.** Two self-owned accounts minimum (A owner, B other user or tenant). Low-privilege role when the product has one. No stranger-account testing.

3. **Business domain mapping.** Before touching endpoints, classify each service by business function:
   - **Tier 1 — Money**: payment, transfer, wallet, refund, pricing, subscription, billing
   - **Tier 2 — Identity**: auth, login, 2FA, session, password-reset, OAuth, SSO
   - **Tier 3 — Data**: export, download, search, report, PII fields
   - **Tier 4 — Config**: settings, webhooks, admin, integrations

   Attack Tier 1 and Tier 2 first. A broken invariant on a payment endpoint is 3–5× the value of the same bug on a config endpoint. A finding's severity multiplier: Tier 1 (roughly 3× higher reward), Tier 2 (2.5×), Tier 3 (2×), Tier 4 (1.5×) — use as ranking heuristic, not a formal score.

4. **Use the product.** Walk identity, money, export, invite, share, webhook, admin and delete flows. Notes go in the target README, not as "findings".

5. **Surface.** Dispatch `$api-surface-mapper` and `$js-recon`. Build the object inventory and role × operation matrix in the target README. Also check CSP headers for S3/CDN bucket names — unclaimed buckets in production CSP are supply-chain takeover candidates.

6. **Rank hypotheses.** `impact × reachability × evidence gain / effort`. Take the top three only. Apply business domain tier multiplier from step 3.

7. **Dispatch.** Authz/IDOR → `$api-authz-hunter`. Session/OAuth → `$api-auth-session`. Mass assignment/parser → `$api-input-contract`. Money/workflow → `$business-logic-hunter`. Concurrency → `$race-state-hunter`. GraphQL → `$graphql-api-hunter`. Webhooks/URL fetch → `$ssrf-callback-hunter`. Reporting → `$bb-proof-reporter`.

   If running as Claude Code subagents, the following agents from [0xSteph/pentest-ai-agents](https://github.com/0xSteph/pentest-ai-agents) are compatible: `api-security` (REST/GraphQL/JWT), `bizlogic-hunter` (payment/workflow), `recon-advisor` (scan output parsing), `poc-validator` (evidence validation), `risk-scorer` (CVSS 4.0 + EPSS).

8. **Experiment.** One valid baseline, one changed variable, expected invariant, observed response **and** persisted state. Prefer `tools/run_cases.py`, `tools/ab_compare.py`, `tools/race_run.py`.

9. **Validate.** Every candidate goes through `$false-positive-validator` before it is called confirmed.

10. **Record + Finding chains.** Timestamped run, README status (`untested|hypothesis|confirmed|disproved|inconclusive`), and the structured hypothesis record under `research/hypotheses/`. Next three pivots come from `bbctl hypotheses pivot`.

    **On every confirmed finding, immediately check the platform-specific chain:**

    | Confirmed finding | Automatic next checks |
    |---|---|
    | Spring Boot detected | `/actuator/health` → `/actuator/info` → HEAD `/actuator/heapdump` → `/actuator/routes` → `/actuator/env` |
    | CORS wildcard `*` + ACAC | Test reflected origin (`evil.com`) → test `null` origin → check all write methods |
    | Unauthenticated GET on API | Try POST / PUT / PATCH / DELETE on same endpoint |
    | CSP header present | Extract all `src` domains → check each S3/CDN bucket for `NoSuchBucket` |
    | Grafana / Prometheus exposed | Note version → check default creds `admin/admin` → query NVD for version CVEs |
    | Directory listing found | Check `.backups/` → `WEB-INF/` → `.git/` → historical credential files |
    | Keycloak found | CORS wildcard on `/token` → ROPC grant (`admin-cli`) → admin console HTTP 200 |
    | No auth on admin portal | Check CRUD: POST fake record → DELETE own record → escalate to stored XSS |
    | Version header disclosed | Query EPSS API → if score > 0.1, verify CVE applicability on this version |

11. **Learn.** After a confirmed, disproved, or failed experiment, update knowledge with `$knowledge-curator`. Unverified retrieval is not ground truth.

Use `$adversarial-reasoner` for modeling, hypothesis expansion, self-review, pivoting, and chains. Allocate reasoning depth with `python3 tools/bbctl.py reason --task <task>` — never hardcode a vendor reasoning knob.

---

## Evidence bar

A confirmed issue needs a reachable operation, a failed security invariant, an affected principal/resource, and a demonstrated effect on a self-owned fixture. HTTP 200, 204, or a scanner hit is a lead.

## Workspace

Work lives at `platforms/<platform>/<target>/`. Read README and `runs/` before repeating tests. New JSON cases in `cases/`. Sanitized reports in `reports/`. Never store credentials, tokens, cookies, customer/banking data or raw bodies.

## Workspace commands

```bash
python3 tools/bbctl.py status
python3 tools/bbctl.py session start --platform <p> --target <t>
python3 tools/bbctl.py model build --platform <p> --target <t>
python3 tools/bbctl.py hypotheses expand --platform <p> --target <t>
python3 tools/bbctl.py hypotheses challenge --platform <p> --target <t> --id H-001
```

A finding is `confirmed` only when `bbctl finding confirm` passes the evidence gate.

## Output

Scope snapshot; architecture map (Phase 0); tech stack + CVE candidates; ARTEX engagement link (if autonomous run); actor/resource model; ranked hypotheses with business tier; experiment matrix; confirmed/disproved/blocked; next three pivots from finding chains. Separate tested from guessed.
