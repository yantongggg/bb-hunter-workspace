---
name: scout
description: "Build and refresh a local pocket of official bug bounty program briefs while the researcher is signed in; rank targets for later bounded research."
---

# Scout — signed-in inventory and policy refresh

Use the researcher's existing authenticated browser session when available. Never ask for, copy, export, or persist passwords, cookies, tokens, or browser profile data. Read program listings and official briefs through the browser UI only. No target probing or submissions in this role.

## Login-window sweep

1. Enumerate accessible Bugcrowd bounty listings, following visible pagination and sorting/filter controls. Cover the pages available in this session; record the page count and any inaccessible pages. Save visible cards with `python3 tools/scout_pocket.py ingest-listings --from-file <sanitized-cards-json>` before opening briefs, so a browser timeout does not lose the inventory. Do not claim "all" if the site hides results or a page failed. Include HackerOne or other platforms only when the user has an accessible signed-in session there.
2. For every plausible paid program, open its official brief. Wait for the target resource table to finish loading. Capture the exact in-scope host strings and relevant policy excerpt, exclusions, allowed methods, rate limits, account restrictions, test-data requirements, and special conduct rules. Save a program with unmet prerequisites or ambiguous scope as `readiness: blocked` with a specific reason; only `readiness: ready` enters the runner's testing queue. Do not infer hosts from marketing sites.
3. Capture the published maximum bounty, launch or update date if shown, and an actual competition signal if exposed (e.g. visible researcher/submission counts). Use `unknown` if absent. A low submission count is a proxy, not proof of low competition.
4. Check visible disclosed reports or program duplicate information. Mark `visible_match` when a specific intended issue is already reported; otherwise use `no_visible_match` only for a search with a cited URL and query. Hidden submissions remain `unknown`. Never claim complete duplicate clearance.
5. Save all eligible briefs to the local pocket using `python3 tools/scout_pocket.py ingest --from-file <sanitized-json>`. The JSON is a list of program objects. See fields in `tools/scout_pocket.py`. Keep the handoff outside Git; the command writes `~/.local/share/research-observatory/scout-pocket.json` with mode 0600. Delete temporary capture files after import. Preserve previous pocket entries and refresh changed ones.
6. Report how many listing pages and program briefs were actually checked, how many were saved, and how many were blocked. Rank by visible duplicate signal, competition evidence, bounty, and launch recency. Do not fabricate missing numbers.

## Before testing a selected program

When the signed-in session still works, reopen that program's official brief and check for changed scope, exclusions, rate limits, account rules, and other requirements. Recheck visible disclosures/duplicate information for the specific planned issue. Update the pocket and `bbctl scope` record before Hunter sends a target request. If the session has expired, use the dated pocket snapshot for offline selection and bounded research only where the recorded policy clearly permits it; mark policy freshness and duplicate status as unverified, and stop if any relevant rule is ambiguous or contradicted by a newer public policy. A status code or absence of a visible report never proves novelty.

The scheduled CLI runner cannot inherit the user's Chrome login. The browser Scout must perform the signed-in sweep and import its sanitized inventory while login is available. The runner consumes that pocket on later ticks. The first signed-in sweep is incomplete until the pocket file exists and `scout_pocket.py list` shows the saved programs.
