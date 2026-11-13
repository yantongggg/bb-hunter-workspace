# Reusable Test Charter Patterns

Format: *Explore [area] using [technique] to discover [risk]*

## State Machine Charters
- Explore task/order status transitions using boundary inputs to discover illegal state skipping
- Explore archived/cancelled record visibility using role filters to discover ghost data in live views
- Explore sequential workflows using step-skipping attempts to discover enforced-order violations

## Role/Permission Charters
- Explore admin-only actions using a standard user account to discover missing permission checks
- Explore another user's data URLs while logged in as a different user to discover authorization failures
- Explore API endpoints directly (bypass UI) using a low-privilege token to discover API-only permission gaps

## Data Integrity Charters
- Explore calculated fields (totals, percentages, counts) using boundary inputs to discover arithmetic bugs
- Explore cascade behavior using delete/archive operations to discover orphaned records or stale counts
- Explore concurrent actions using two browser tabs to discover race conditions and last-write-wins bugs

## Duplicate Action Charters
- Explore create/submit actions using rapid double-click and form re-submit to discover duplicate record creation
- Explore Back/Forward navigation after form submit to discover browser history re-submission

## NFR Charters
- Explore all pages at 375px viewport using Chrome DevTools device emulation to discover mobile layout defects
- Explore all interactive elements using keyboard-only navigation to discover keyboard trap and focus order issues
- Explore data-heavy pages using large datasets to discover performance degradation or pagination failures

## Timezone/Calculation Charters
- Explore date-relative logic (overdue, upcoming, "today") using UTC+8 offset to discover timezone calculation errors
- Explore monetary calculations using edge values (0.01, 0.99, 100.00) to discover rounding defects
