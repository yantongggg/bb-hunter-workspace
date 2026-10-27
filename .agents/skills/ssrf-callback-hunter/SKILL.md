---
name: ssrf-callback-hunter
description: "Investigate SSRF, webhooks, URL fetchers, link unfurls, PDF/image importers and callback authentication. Invoke for SSRF, webhook, or outbound-URL testing."
---

# SSRF / webhook / callback hunter

The invariant: the server must not fetch, write or trust a caller-controlled URL in a way that hits an unintended destination or forges a callback.

## Surfaces

Webhook endpoints, avatar/image URLs, PDF/HTML renderers, “import from URL”, link previews, SSO/OIDC metadata URLs, repository/clone URLs, payment processor callbacks, Slack/Teams integrations.

## Method

1. Baseline with a researcher-owned HTTPS listener (Interactsh, Burp collaborator, or a VPS you control). One request.
2. Confirm DNS lookup and HTTP fetch land on that listener. That is reachability, not yet impact.
3. One delta at a time: scheme (`http`, `file`, `gopher` only if the brief allows), redirect, DNS rebinding against **your** listener, internal hostname **only when the program explicitly allows it**.
4. For inbound webhooks: replay a signed callback with a self-owned job, then mutate secret, timestamp, or source IP headers and watch whether the job still completes.
5. Stop at the first durable effect (object created from fetched bytes, credential used, admin webhook accepted). Do not scan 169.254.169.254 unless the program’s policy allows cloud-metadata tests.

## Evidence

Listener log timestamps, one sanitized request, the resulting fixture state. Do not store fetched internal bodies. Label `confirmed` only with a demonstrated effect; DNS-only is `likely` at best.
