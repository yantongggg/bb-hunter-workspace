# Bytera Spotlight research

**Status:** The single permitted researcher-owned site `bugbounty-test-cici.atlassian.net` was created on 2026-12-02. The user explicitly approved Spotlight's 30-day trial, listed permissions, Marketplace/Bytera terms, and possible USD 12.50/month post-trial charge on 2026-12-02. The install button has **not** been clicked because the Chrome automation connection detached immediately before that action. No live app experiment or finding. [Official program](https://bugcrowd.com/engagements/bytera-market); [scope snapshot](policy/official-brief-20261201.md).

## Why this target

Spotlight's [vendor changelog](https://bytera.tech/docs/spotlight/changelog/) dates its first public release to 2026-09-11. The brief showed 59 joined researchers, 5 rewarded issues across Bytera, and 0 known issues on Spotlight. The owned Atlassian developer namespace is feasible without the paid API subscription that disqualified CoinDesk Data. P1 pays $1,500, so prioritize proof of a real cross-user or restricted-project disclosure, not low-impact anomalies.

## Product architecture (documented, unverified in runtime)

The [vendor overview](https://bytera.tech/docs/spotlight/) describes four data sources: JQL-based issue charts, sprint velocity, project access reviews, and AI-composed custom **read-only** plans over Jira/Jira Software/JSM REST APIs. A shared Team gallery stores published report definitions. [Vendor privacy details](https://www.bytera.tech/apps/spotlight/privacy/) say app data remains in Atlassian Forge storage, including report definitions, authors and sharing settings. This is a product model; no internal resolver code or deployed endpoint has been inspected.

Trust boundaries: viewer vs author vs gallery administrator; one Jira project vs another; current user Jira permission vs Forge app permission; AI-composed plan vs approved read-only operations. The vendor [FAQ](https://bytera.tech/docs/spotlight/troubleshooting/) says project role members should only be shown to project administrators and that reports use the viewer's permissions. These are testable invariants on owned projects.

## Top three chains to discriminate

| Actor / prerequisite | Baseline → one delta | Expected outcome | Status |
| --- | --- | --- | --- |
| A project admin and B ordinary member on one owned site; private synthetic issue in A-only project | B opens an A-authored chart that references A-only JQL | B cannot read hidden issue fields through rendered chart or export | Hypothesis |
| A author, B restricted gallery viewer | A saves private definition, then publishes the same definition to team gallery | B sees only definitions allowed by gallery policy; no hidden prompt/JQL leakage | Hypothesis |
| B ordinary member, A project admin | B requests project access review for B-visible project, then A-only project | B cannot see A-only role membership | Hypothesis |

Before live tests, confirm the exact app UI operations and whether the feature is available on the installed edition. One valid baseline, one change, persisted readback, self-owned synthetic data only. If the app consistently uses the viewer's Jira permissions, pivot to gallery publish/view/edit state transitions rather than repeat generic JQL probes.

## CVE checkpoint

Public search on 2026-12-01 found no vendor-specific Spotlight CVE. Atlassian Data Center CVEs are not applicable to this Cloud Forge app without evidence of the affected component. The first public release and September security changes are more useful variant leads than speculative CVE matching.

## Current deployment checkpoint

The live Marketplace listing on 2026-12-02 displayed Spotlight 4.0.0 released 2026-12-01. Its release notes say `report:personal-data` was added. The install review lists read access to Jira issues, projects, JQL, boards, sprints, and user information, plus app storage. It shows a 30-day free trial followed by an estimated USD 12.50/month for the 5-user developer site. The vendor [pricing page](https://bytera.tech/pricing/) says free for sites up to 10 users, which conflicts with the live Marketplace estimate; treat the Marketplace checkout as the current billing signal. Starting the trial also accepts Marketplace and Bytera agreements, so installation waits for action-time approval. No payment method was entered.

The owned site now contains one company-managed Jira Service Management project, `BBSYN` ("BB Synthetic Restricted"), with request-channel access set to Restricted. Synthetic issue `BBSYN-1` has marker `BBSYN_PRIVATE_CONTROL_20261202`; the owner read it back. The `Browse Projects` scheme grants named project roles/portal access rather than all site users, but B's direct Jira denial remains **untested**. The user supplied and approved a second self-owned Bugcrowd Ninja address for Atlassian; invitation and mailbox access are not yet verified. Keep the exact address out of Git. No app test has run.
