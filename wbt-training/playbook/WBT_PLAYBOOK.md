# WBT Competition Playbook
*Updated autonomously after each training round.*

---

## 1. Three-Hour Clock

| Phase | Time | Activity |
|-------|------|----------|
| Recon | T+00–10 | Product map, risk map, test charter |
| Design | T+10–25 | Test conditions, top 10 risky test cases |
| Core execution | T+25–100 | P0/P1 tests; track tests, defects and minutes by area |
| Depth/NFR | T+100–120 | Mobile, keyboard, perf, TZ, concurrency |
| Reproduce & dedup | T+120–140 | Reproduce every candidate, kill duplicates |
| Summary | T+140–175 | Build the four-slide stakeholder report |
| Submission audit | T+175–180 | Final evidence and report check |

## 2. Priority System

| Tier | Criteria | Time budget |
|------|----------|-------------|
| P0 | Core business workflow broken | Unlimited |
| P1 | Data integrity or security failure | High |
| P2 | Recovery, NFR, role boundary | Medium |
| P3 | Cosmetic, observation only | Low / skip |

## 3. High-ROI Test Areas (every app)

1. **State transitions** — can objects reach illegal states? (Draft→Done without required steps)
2. **Role boundaries** — can lower-privilege roles perform high-privilege actions via UI AND API?
3. **Duplicate/idempotent actions** — double-click create, rapid double-submit, Back+resubmit
4. **Calculations** — totals, counters, percentages, timezone conversions; test 0, 0.01, fractional (1.001), negative
5. **Empty/zero/max/negative inputs** — boundary conditions on every numeric/text field
6. **Filter + pagination** — do filters survive pagination? Do counts stay accurate?
7. **Stale state** — open form in Tab A, submit in Tab B, what happens in Tab A?
8. **Soft-delete visibility** — do archived/deleted records still appear in reports or APIs?
9. **Special chars in text fields** — test `<XSS Test>` in every free-text field displayed back to user
10. **Cascading deletes** — delete a parent with children: are children orphaned or blocked?
11. **VAT/tax toggle** — when tax is ON, does the total field actually include the tax amount?
12. **Dashboard/summary staleness** — do metrics update when underlying state changes (archive/cancel)?

## 4. Stop Rules

- If a charter yields no signal in 5 min → pivot to next highest risk
- If the same area yields 3 PASS in a row → move to next risk area
- If a finding cannot be reproduced → HYPOTHESIS only, don't file
- Final 25 min: STOP new exploration, focus on evidence and summary

## 5. Bug Report Non-Negotiables

Every filed report must have:
1. Title: `[Area] Brief description of broken behavior`
2. Severity: Critical/High/Medium/Low with one-sentence justification
3. Steps: numbered, deterministic (another tester can follow)
4. Actual result: specific observed output
5. Expected result: source of oracle (spec / business rule / standard)
6. Evidence: screenshot, response body, or automated verification

**Fail fast on severity**: over-inflation is penalized; under-inflation is safer.

## 6. NFR Checklist

- [ ] Mobile 375px: horizontal overflow? tap targets < 44px?
- [ ] Keyboard: every action reachable without mouse?
- [ ] ARIA/labels: form fields have accessible names?
- [ ] Load perf: does any action freeze the browser for > 3 s?
- [ ] Error recovery: what happens on bad input, server error, network drop?
- [ ] TZ: are dates/times displayed in user's local timezone?

## 7. Summary Template Checklist

- Overall test coverage: what was tested, what was not
- Results summary: X reports filed (Y critical, Z high, …)
- Top 3 risks to release
- Recommendation: GO / CONDITIONAL-GO / NO-GO with reason
- Confidence level and what would change the recommendation

---

## 8. Heuristics from Blind Rounds (evidence-backed only)

### H-01: Checkout button is the primary idempotency target (R08)
For every flow that ends in a final commit action (Place Order, Book, Submit, Send):
1. Record state count before (e.g. orders.length, booking rows, messages sent).
2. Perform a controlled duplicate action on that specific button (double-click, or two rapid JS clicks).
3. Compare state count after — expect exactly +1; if +2 or more, file as High/Critical.

**Counterexample**: Do not apply this to read-only controls (sort, filter, page nav, accordion toggle) — only to actions that create or irrevocably mutate server state.

**Report-writing lesson**: When asserting a system IS idempotent ("coupons work correctly"), prove it: apply the same action twice and log both state snapshots. An assertion without a second-application test is an untested claim, not a verified result.

### H-02: Tax and discount order verification (R08)
For any app with taxes AND discounts:
1. Record subtotal before discount.
2. Apply the discount.
3. Compute expected tax two ways: tax(undiscounted) vs tax(discounted).
4. Check which matches the displayed tax line.
5. In MYR jurisdiction: SST applies to the full undiscounted amount; a discount reducing the tax base is a defect.

**Counterexample**: Some jurisdictions legitimately apply tax post-discount — confirm spec before filing.

### H-03: Mobile testing scope (R08)
Set viewport to 375×812 and navigate to EVERY page or section in the app — not just the landing page. Any section with a fixed-width table, form, or min-width container is a candidate. Measure scrollWidth vs innerWidth after each navigation.

### H-04: XSS payload class — event handlers, not script tags (R09)
When testing any text field that is rendered back to the user, inject an **event-handler payload**, not a script tag:
```
<img src=x onerror="document.title='XSS'">
```
`innerHTML` **never executes `<script>` elements** — they are parsed but not evaluated. Event handlers (onerror, onload, onmouseover) ARE triggered. A `<script>` test that "passes" is NOT evidence the field is safe — it only proves script-tag injection is blocked. Test with:
1. `<img src=x onerror="document.title='XSS-CONFIRMED'">` — fires immediately on render
2. `<svg onload="document.title='XSS-SVG'">` — alternative vector

After injecting, check `document.title` or observe the DOM; do NOT rely on a visible alert().

### H-05: One finding per root cause — deduplication discipline (R09)
If you find multiple symptoms of the **same underlying code defect**, file **ONE finding** that covers all evidence scenarios. Example: "No capacity check on booking" covers both (a) full class overbooked and (b) partial class overbooked beyond remaining spots — these are the same `if(available < attendees)` check missing. File one finding, include both evidence scenarios as numbered sub-cases. Never file two separate findings for the same root cause.

**Counterexample**: F04 (full class overbooking) and F05 (over-capacity attendees) in R09 were filed separately but both stem from the same missing capacity check in `submitBooking()`. Judges penalize this as a duplicate (-5 points each).

### H-06: Double-click — use 50ms async gap (R09)
If rapid JS `.click()` calls or Playwright `.dblclick()` produce only 1 record, the synchronous pair may have been collapsed. Use a **50ms async gap** to force the event loop to flush between clicks:
```python
page.evaluate("""
    () => new Promise(r => {
        document.getElementById('submit-btn').click();
        setTimeout(() => { document.getElementById('submit-btn').click(); r(); }, 50);
    })
""")
```
Then count resulting records. If still 1, try 100ms, then 200ms. Only conclude "idempotent" after the async gap test shows 1 result.

### H-10: Aggregate stats — re-check after every state-machine mutation (R10)
Any time you test a state-machine defect (creating a task in an archived project, cancelling a booking, restoring a deleted record), immediately navigate to the Dashboard/summary page and check EVERY aggregate stat. Ask for each stat:
- What **should** be excluded?
- Is that category currently excluded?

Pattern: "After F06 test (created task in Archived project), check Active Tasks count. It should exclude Archived projects — if it goes up, D10 is confirmed."

**Rule:** Every state-machine test produces a secondary dashboard re-check. Write it into your test steps before executing.

### H-11: Role-switching attribution test (R10)
Mid-session, switch from one role to another (e.g., PM → Viewer → Dev), perform any write action (create, edit, delete), then check the Audit Log. Verify:
1. The actor field shows the NEW role (not the previous one)
2. The actor field is not `null`, `undefined`, or empty

If attribution is wrong, file a Low/Medium defect. This often manifests because session state is captured at login time and not re-read when the role dropdown changes.

### H-12: FP prevention — spec-match test before filing (R11)
**Before filing any finding**, run this two-step check:
1. **Spec match**: Does the product brief explicitly state this behavior is required or forbidden? If the spec is silent (e.g., "delete must show confirmation dialog"), do NOT file.
2. **Functional equivalence**: For naming/label differences (e.g., app shows "Sent" but brief says "Outstanding"), check if the two labels are functionally equivalent. "Sent unpaid invoice" ≈ "Outstanding." Only file if the difference causes a functional gap, not a cosmetic rename.

**Common FP traps:**
- Missing confirmation dialogs (UX nice-to-have, not a defect unless spec requires it)
- Dashboard stat label naming differences (verify function, not name)
- Missing pagination on small data sets (not a defect unless stated)
- No character count on text fields (not a defect unless spec says limited)
- Hardcoded single-currency or single-locale behavior (by design for MVP)

### H-13: Stored XSS — navigate to the render view (R11)
After injecting an XSS payload (e.g., notes field), do NOT only check the list view. The payload executes where it is **rendered**, which is usually the **detail view** or a **dedicated display page**. Steps:
1. Inject `<img src=x onerror="document.title='XSS-CONFIRMED'">` in the notes/description field
2. Submit/save the record
3. **Navigate explicitly to the DETAIL view** (not the list)
4. Check `document.title` or run: `page.evaluate("document.querySelector('[id*=notes],[class*=note],[id*=desc]').innerHTML")`
5. If the payload is in the innerHTML, the XSS is confirmed even if `document.title` hasn't changed yet

Conclude "no XSS" ONLY after checking the detail view. A list view that doesn't render HTML is not evidence the app is safe.

### H-14: Targeted aria-hidden on widget parent containers (R12)
When checking for aria-hidden on custom widgets (date pickers, calendars, custom dropdowns):
1. Check the parent containers of the native input, not just top-level `[aria-hidden]` scan:
```python
page.evaluate("""
    () => {
        const dateInput = document.querySelector('input[type=date],#f-dob,[class*=date],[class*=picker]');
        if (!dateInput) return 'no date input found';
        let el = dateInput;
        const chain = [];
        while (el && el !== document.body) {
            chain.push({ tag: el.tagName, id: el.id, class: el.className.substring(0,30), ariaHidden: el.getAttribute('aria-hidden') });
            el = el.parentElement;
        }
        return chain.filter(e => e.ariaHidden);
    }
""")
```
2. If any parent in the chain has `aria-hidden="true"`, the native input is hidden from screen readers — file as High.

**Counterexample**: A modal overlay with `aria-hidden="true"` while the modal itself is closed — this is intentional. Only flag when a widget with interactive children is hidden while the page is in its ACTIVE/OPEN state.

### H-15: CSS-only required field indicators (R12)
Required field markers can be CSS-only via `::before` pseudo-element:
```python
page.evaluate("""
    () => {
        const labels = document.querySelectorAll('label');
        return Array.from(labels).map(label => {
            const before = getComputedStyle(label, '::before').content;
            const textContent = label.textContent;
            const hasRealAsterisk = textContent.includes('*') || textContent.includes('required');
            return { text: textContent.trim().substring(0,20), pseudoBefore: before, hasRealAsterisk };
        }).filter(l => l.pseudoBefore !== 'none' && l.pseudoBefore !== '""');
    }
""")
```
If `pseudoBefore` is `'"*"'` or similar and `hasRealAsterisk` is false, the marker is CSS-only and invisible to screen readers — file as Medium (WCAG 1.4.1, colorblind users cannot distinguish color without the visual asterisk in the DOM).

**Counterexample**: If `aria-required="true"` or `role="group"` with a legend states "* required" — that provides sufficient programmatic information.

### H-16: Explicit gridColumn span at 768px (R12)
At 768px viewport, section headings in multi-column forms should span all columns. Check:
```python
page.set_viewport_size({'width': 768, 'height': 1024})
page.evaluate("""
    () => Array.from(document.querySelectorAll('h2,h3,h4,[class*=section-title],[class*=section-header]'))
        .map(el => ({
            text: el.textContent.trim().substring(0,25),
            gridColumn: getComputedStyle(el).gridColumn,
            parentGridColumns: getComputedStyle(el.parentElement).gridTemplateColumns
        }))
""")
```
A heading with `gridColumn: "auto"` or `gridColumn: "1"` inside a 2-column grid is broken — it only occupies one column instead of spanning both. File as Medium.

### H-17: Select option truncation — title attribute check (R12)
Long select options get truncated by the browser. Without a `title` attribute the truncated text is inaccessible:
```python
page.evaluate("""
    () => {
        const truncated = [];
        document.querySelectorAll('select').forEach(sel => {
            const selWidth = sel.clientWidth;
            sel.querySelectorAll('option').forEach(opt => {
                if (opt.textContent.length > 20) {
                    truncated.push({
                        selectId: sel.id,
                        optionText: opt.textContent.trim().substring(0,40),
                        textLength: opt.textContent.length,
                        hasTitle: !!opt.title
                    });
                }
            });
        });
        return truncated;
    }
""")
```
If `hasTitle` is false and the text is visibly truncated, file as Medium.

### H-18: sessionStorage persistence on back navigation (R12)
Forms should persist user data to sessionStorage so the Back button doesn't erase input:
```python
# Fill a few fields
page.fill('#f-first', 'TestFirstName')
page.fill('#f-last', 'TestLastName')
# Navigate away (simulate going to another section or page)
page.evaluate("history.pushState({}, '', '#step2')")
page.go_back()
# Check if values are retained
first_val = page.evaluate("document.getElementById('f-first')?.value")
last_val = page.evaluate("document.getElementById('f-last')?.value")
# If '' instead of 'TestFirstName', sessionStorage persistence is missing
```
If values are lost on back navigation, file as Low/Medium depending on spec.

### H-19: Mandatory rounding test for money apps (R13)
For any app that displays monetary totals, test floating-point rounding:
```python
# Submit 3+ expenses with 3-decimal precision amounts
for amount in [1.005, 2.005, 3.005]:
    # fill and submit expense
    pass
# Check displayed total
displayed_total = page.evaluate("document.querySelector('[class*=total-approved],[id*=total]')?.textContent")
# Calculate expected:
# Accurate sum: 1.005+2.005+3.005=6.015 → toFixed(2) = 6.02
# JS toFixed(2) each: 1.01+2.01+3.01=6.03
# If displayed = 6.03, it's the wrong calculation
```
If the app uses `expenses.reduce((sum, e) => sum + parseFloat(e.toFixed(2)), 0)` instead of `expenses.reduce((sum, e) => sum + e, 0).toFixed(2)`, totals will drift. File as High.

### H-20: Category/type option initial status (R13)
For apps with category or type dropdowns, submit ONE expense per option and check the initial status of each:
```python
categories = page.evaluate("Array.from(document.querySelectorAll('#e-cat option')).map(o => o.value)")
for cat in categories:
    # Submit expense with this category
    # Check initial status badge
    status = page.evaluate("document.querySelector('[class*=status-badge],[class*=badge]')?.textContent")
    # If status != 'Pending' for any category, file as Medium
```
"Other" auto-approval, "Internal" bypass, etc. are common seeded defects.

### H-21: Pagination off-by-one — 3-page volume test (R13)
An off-by-one on page 2 only manifests when there are items on page 3. Test protocol:
1. Create exactly (page_size × 2 + 1) items — enough for 3 pages with 1 item on page 3
2. Navigate to page 3
3. Verify page 3 has exactly 1 item AND it is item #(2×page_size+1) in the sorted list
4. Total items across all pages must equal items created (no items lost)

The "no duplicates" check only catches copy-on-next-page bugs; it misses the skip bug.

### H-22: Focus ring — CSS stylesheet scan (R13)
Before concluding focus ring requires visual inspection, scan stylesheets programmatically:
```python
result = page.evaluate("""
    () => Array.from(document.styleSheets)
        .flatMap(ss => { try { return Array.from(ss.cssRules); } catch(e) { return []; } })
        .filter(r => r.style?.outline?.match(/^(none|0)/) || r.style?.outlineStyle === 'none')
        .map(r => ({ selector: r.selectorText, outline: r.style.outline }))
""")
```
Treat a matching CSS rule as a lead. Keyboard-focus an affected control and
inspect `:focus`/`:focus-visible` styles. File only when there is no visible
replacement indicator and the barrier is reproducible.

### H-23: XSS severity calibration (R13)
Stored XSS severity depends on the IMPACT BOUNDARY:
- **Single-user demo app** (no auth, no other users): **Medium** — attacker is the only user; self-XSS
- **Multi-user app** (staff view, admin panel, shared dashboard rendered to other users): **Critical/High** — stored payload affects other authenticated users
- **R15 TableMate** has a "Live Reservations staff view" shared across staff — XSS there IS Critical

Always check: "Is this rendered in a view that another user (staff, admin, manager) can see?"

### H-12 strict addendum — require an explicit oracle (R13)
There is no sealed manifest in the real competition. These categories are FP
traps unless supported by a stated rule, invariant, standard, or measurable
user barrier:
1. **Role-based visibility** → file only when the requirement or access model
   grants/forbids the action and the behavior violates it
2. **State machine restrictions** → file only when a stated transition/invariant
   is violated or persistent data becomes inconsistent
3. **Label naming differences** ("Meals" vs "Food", "Travel" vs "Transport", "Sent" vs "Outstanding") → skip if functionally equivalent; spec name ≠ app name is NOT a defect
4. **Accessibility findings** → file when NFR testing is in scope and a
   reproducible user barrier or applicable criterion is demonstrated; do not
   file from CSS/ARIA source text alone
5. **UX improvements** (no confirm on delete, no undo) → skip unless spec explicitly requires confirmation

The product brief is the primary oracle. Applicable standards, internal
consistency, and demonstrated data corruption can also support a finding. If no
oracle can be named, keep it as an observation.

### H-24: Inline status toggle scan in table rows (R14)
Before concluding no status-change is testable, check for inline controls inside table rows:
```python
page.evaluate("""
    () => Array.from(document.querySelectorAll('tbody tr td'))
        .filter(td => td.querySelector('select, input[type=checkbox], input[type=radio]'))
        .map(td => ({
            cellText: td.textContent.trim().substring(0,20),
            controlTag: td.querySelector('select, input')?.tagName,
            controlType: td.querySelector('input')?.type,
            options: td.querySelector('select') ? Array.from(td.querySelectorAll('option')).map(o=>o.value) : null
        }))
""")
```
If a status dropdown or checkbox is found inline, change its value and check if the header stats update (H-10).

### H-25: Phone/PII in URL after form submission (R14/R15)
After submitting a form that collects personal data (phone, email, ID), check the browser URL:
```python
url_after = page.url
sensitive_values = ['phone_value', 'email_value', 'name_value']
for val in sensitive_values:
    if val in url_after:
        # File as Medium: PII in URL via GET parameters or history.pushState
        pass
```
Also check: `page.evaluate("window.location.href")` and `page.evaluate("window.location.search")`.

---
*Lessons from simulations appended below after each round.*
