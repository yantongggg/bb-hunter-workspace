# Spotlight actor × object × operation matrix — 2026-12-02

Status: product behavior is documented, app runtime untested. The site and owner fixture exist; trial installation is approved but unperformed after Chrome detached. The second identity's address is approved, but the invitation is unperformed. Do not treat this table as evidence of a vulnerability.

| Object / operation | A: author + site admin | B: ordinary user, no BBSYN project permission | Control and expected outcome | Status |
| --- | --- | --- | --- | --- |
| Jira `BBSYN-1` direct read | Marker visible | Marker absent/denied | `Browse Projects` currently names Administrators, Service Desk Team, add-on role, portal customers, Member and Atlassian Integrations; prove B has none of these paths | A tested; permission scheme read; B untested |
| Private Spotlight definition: list/detail | A's JQL, title, plan visible | A's private definition unavailable | B uses only A's own object ID, obtained from A | Untested |
| Shared gallery definition: list/detail | A can publish and read | Visibility governed by gallery View and referenced Jira permissions | Change one group policy at a time; compare list and direct detail | Untested |
| Shared Spotlight render | A can render `BBSYN-1` | B cannot receive marker, issue fields, or derived counts when Jira denies B | Compare B direct Jira baseline before any app claim | Untested |
| Dashboard gadget render | A's dashboard reads marker | B's view must use B's Jira permissions | Dashboard sharing policy is separate from gallery View; keep it controlled | Untested |
| Project access review | A as BBSYN project admin sees role members | B non-admin cannot see member list | Use only synthetic members; avoid personal data | Untested |
| Team gallery settings update | A can save group matrix | B cannot modify it | Persisted readback as A required after B attempt | Untested |

Priority 1: render with viewer identity across shared gallery and gadget, once B's direct Jira denial is established. Priority 2: private definition read with exact A-owned ID. Priority 3: settings write from B followed by A readback. Do not test vendor/Atlassian infrastructure or any customer instance.
