# Risk Checklist — Apply at Recon Phase

Work through this list in the first 10 minutes. Check every area that is present in the app.

## Money / Totals
- [ ] Discount stacks (two coupons, coupon + sale)
- [ ] Rounding on fractional amounts
- [ ] Currency edge cases (zero, negative, over-limit)
- [ ] Price changes after adding to cart/basket

## State Machine
- [ ] Can objects skip required states?
- [ ] Can objects regress to states they should not revisit?
- [ ] Is there a "ghost" state after soft-delete?

## Roles & Permissions
- [ ] Can a lower-privilege role see higher-privilege data?
- [ ] Can a lower-privilege role perform higher-privilege ACTIONS?
- [ ] Do API calls have the same permission checks as UI?
- [ ] Cross-user data access (can I see another user's records?)

## Duplicate & Idempotent Actions
- [ ] Double-click Create button → duplicate record?
- [ ] Back+Forward after form submit → re-submits?
- [ ] Rapid-fire submit → race condition?

## Dates & Times
- [ ] Is "today" calculated in server TZ or user TZ?
- [ ] Do date range filters include both endpoints?
- [ ] Does scheduling account for daylight saving?

## Data Integrity
- [ ] Can a record be in an impossible state? (e.g., Done with 0 hours logged)
- [ ] Do cascading deletes work correctly?
- [ ] Do calculations update when dependencies change?

## Pagination / Filtering
- [ ] Does filter + paginate show correct total?
- [ ] Does "all items" count match sum of filtered counts?
- [ ] Archived/deleted items in live lists?

## Error & Recovery
- [ ] What happens when required field is empty?
- [ ] Server error during form submit — is data saved or lost?
- [ ] Session expiry during long form — is data lost?

## NFR Quick Scan
- [ ] 375px viewport: overflow, invisible elements?
- [ ] Keyboard-only: every action reachable?
- [ ] Any action that freezes browser > 3 s?
- [ ] Screen reader: form fields labeled?

## Security (mention only, don't over-focus)
- [ ] Auth: access to resources you should not own?
- [ ] Input: does the app reflect user input unsanitized?
