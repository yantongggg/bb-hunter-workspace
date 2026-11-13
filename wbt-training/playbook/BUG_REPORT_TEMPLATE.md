# Bug Report Template

**Title**: [Module] Short description of broken behavior

**Environment**
- Browser: Chrome 130 / Firefox 131 / Safari 17
- Viewport: 1280×800 (or specify if mobile)
- OS: macOS 15 / Windows 11
- Date/Time: YYYY-MM-DD HH:MM TZ

**Feature**: Which feature/module is affected

**Preconditions**:
1. User is logged in as [role]
2. [Any required state]

**Test Data**:
- Username: [example]
- Input values: [example]

**Steps to Reproduce**:
1. Navigate to [page]
2. [Action]
3. [Action]
4. Observe [element/result]

**Actual Result**:
> Specific observed output. Quote error messages exactly. Include HTTP status codes if relevant.

**Expected Result**:
> What should happen, with the source of the oracle (business rule #N / spec page X / industry standard / common sense).

**Reproducibility**: Always / Intermittent (N/M attempts) / Once

**Business Impact**:
> One to two sentences explaining what a real user or the business loses because of this defect.

**Affected Scope**: Which users, roles, workflows, or data are affected.

**Severity**: Critical / High / Medium / Low
*Justification*: One sentence.

**Priority**: P0 / P1 / P2 / P3

**Evidence**: [Screenshot filename] / [HTTP response] / [Automated test output]

**Workaround**: [If any] / None known

**Additional Notes**: [Optional]

---
## Severity Guide

| Level | Criteria |
|-------|----------|
| Critical | Data loss, security breach, complete workflow blocked for all users |
| High | Core workflow broken for some users OR significant data corruption |
| Medium | Workaround exists but causes friction; affects subset of users |
| Low | Cosmetic, minor inconvenience, edge case with minimal impact |

**Inflation trap**: only Critical if no workaround exists AND business impact is immediate.
