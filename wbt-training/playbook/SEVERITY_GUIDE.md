# Severity Guide

## Decision Tree

```
Is there any workaround?
├── No
│   └── Is ALL business blocked or is there data loss/security breach?
│       ├── Yes → CRITICAL
│       └── No → HIGH
└── Yes (workaround exists)
    └── Does it affect most users doing a core workflow?
        ├── Yes → HIGH
        └── No
            └── Is it cosmetic only?
                ├── Yes → LOW
                └── No → MEDIUM
```

## Examples

| Severity | Example |
|----------|---------|
| Critical | Checkout proceeds without charging; user data exposed to other users; login bypass |
| High | 10% discount applies 10 times (coupon stacking); archived tasks appear in live board; developer can approve own PRs |
| Medium | Date picker shows MM/DD when locale is DD/MM; completed task can reopen without re-logging time; no mobile layout for settings page |
| Low | Button alignment off by 4px; tooltip text truncated; success toast disappears too quickly |

## Calibrated Competition Cases

| Evidence | Severity |
|---|---|
| Self-approval changes only a local/demo status; no payment, irreversible action or cross-user corruption proved | Medium |
| Self-approval triggers payment, irreversible workflow or cross-user corruption | High |
| Wrong/stale display-only aggregate; no downstream action proved | Low |
| 375px page-level overflow pushes core transaction columns/actions off-screen | High |
| Localized cosmetic mobile overflow with core workflow fully usable | Medium |

Do not infer Critical from “financial” or “authorization” language alone.
Critical requires demonstrated broad compromise, data loss, security breach or
business-wide blockage.

## Common Inflation Traps

| Trap | Reality |
|------|---------|
| "Anyone could see this" (UI only) | Medium if no data exposure |
| "This could be a security issue" (theoretical) | Don't file without proof of impact |
| "Could cause data loss" (hypothetical) | Must demonstrate actual data loss path |
| Slow page (5s) | Medium if no timeout/crash |
| Validation message wording | Low / observation only |

## Priority vs Severity

- **Severity** = how bad is the impact
- **Priority** = how urgently should it be fixed

They often match but not always:
- Low severity / High priority: embarrassing UI bug on login page
- High severity / Low priority: edge case affects 0.01% of users
