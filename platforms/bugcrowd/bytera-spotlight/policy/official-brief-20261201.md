# Bytera Spotlight — official Bugcrowd brief snapshot

[Official Bytera engagement](https://bugcrowd.com/engagements/bytera-market), read signed-in on 2026-12-01. Ongoing paid bounty started 2026-06-30. The [Spotlight Marketplace listing](https://marketplace.atlassian.com/apps/2333382001/spotlight-ai-charts-reports-for-jira?hosting=cloud) appears in its in-scope target table with API Testing, Atlassian Forge and NodeJS tags, and 0 displayed known issues. The brief shows 5 rewarded vulnerabilities and 59 joined researchers. Rewards for this group: P1 $1,500; P2 $900; P3 $300; P4 $100.

The program is for Bytera's app, not Atlassian Forge, Jira/Confluence Cloud, infrastructure, or real customer instances/data. Use only a researcher-owned Atlassian Cloud instance named `bugbounty-test-<actual Bugcrowd username>.atlassian.net`; the brief says not to create additional test instances outside this namespace. Install the specific app there. Do not use customer credentials or validate access to discovered customer data. The app must be tested with its own functionality and owned synthetic Jira issues/projects. Reports sharing a root cause should be grouped.

This snapshot enables **passive documentation and architecture work only** until the owned instance and app are actually installed. The Marketplace listing is a program identifier, not a test origin. Atlassian signup may require accepting terms; handle that in the browser at action time. Recheck the current brief before live tests.

## Recheck — 2026-12-02

The signed-in live brief still shows Spotlight as in scope with 0 displayed known issues; the brief's own last-update timestamp is 2026-11-04 07:47:14 UTC. It explicitly excludes automated scanners, customer instances/data, findings requiring pre-compromised Atlassian accounts or already-granted admin access, and non-confidential IDs. A cross-user finding therefore needs B to read a synthetic marker without A's credentials or an admin privilege. The single owned site exists, but app installation remains pending at a free-trial/terms confirmation step.
