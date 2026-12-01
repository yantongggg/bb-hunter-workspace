# BBSYN Browse Projects permission checkpoint

Time: 2026-12-01T17:20:37Z (2026-12-02 Asia/Kuala_Lumpur)
Status: inconclusive for cross-user access; configuration read only.

Actor: A, owner/admin of the researcher-owned Atlassian site. B is not yet present.
Invariant: A user without BBSYN project Browse Projects permission must not read issue `BBSYN-1` directly or through Spotlight.
Prerequisites: synthetic `BBSYN-1` exists with marker `BBSYN_PRIVATE_CONTROL_20261202`; A read it successfully.
Baseline: Jira project settings → Access → Space permissions → `Browse Projects` lists six grants: Administrators role, Service Desk Team role, atlassian-addons-project-access role, Service Space Customer portal access, Member role, and Atlassian Integrations user. It does not list all authenticated users.
One modification: none; this was a read-only scheme check.
Expected outcome: after inviting B as a site user without any of these grants, direct Jira read should deny B. This is not yet observed.
Observed outcome: permission configuration only. No B session or Spotlight test was run. A restriction in the request channel is not treated as a Browse Projects control.
Replay: In the owned site, open project `BBSYN` → Space settings → Access → Space permissions; inspect the `Browse Projects` row. Then use B's separate browser session to open `/browse/BBSYN-1` before testing the app.
Next: obtain B, verify its project roles and direct denial, then compare Spotlight rendering with the same B identity.
