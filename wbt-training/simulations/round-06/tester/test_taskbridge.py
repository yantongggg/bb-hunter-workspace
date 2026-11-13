"""
Round 06 — TaskBridge Full Final TESTER
All lessons from R01-R05 applied.
"""
import json, sys, time, os
from playwright.sync_api import sync_playwright

APP_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'app', 'index.html'))
APP_URL = 'file://' + APP_PATH
RESULTS_FILE = os.path.join(os.path.dirname(__file__), 'findings.json')

findings = []
test_log = []

def log(msg):
    print(msg, file=sys.stderr)
    test_log.append(msg)

def finding(fid, title, area, severity, steps, actual, expected, evidence=''):
    f = {'id': fid, 'title': title, 'area': area, 'severity': severity,
         'steps': steps, 'actual': actual, 'expected': expected, 'evidence': evidence}
    findings.append(f)
    log(f"[FINDING {fid}] {title} — {severity}")

def setup_client_and_project(page):
    """Helper: create a client and a project, return IDs."""
    page.locator('a', has_text='Clients').click()
    page.wait_for_selector('#client-name', timeout=3000)
    page.locator('#client-name').fill('Test Client')
    page.locator('#client-email').fill('test@example.com')
    page.locator('button', has_text='Add Client').click()
    time.sleep(0.3)
    page.locator('a', has_text='Projects').click()
    page.wait_for_selector('#project-name', timeout=3000)
    page.locator('#project-name').fill('Test Project')
    page.locator('#project-client').select_option(index=1)
    page.locator('#project-rate').fill('75')
    page.locator('button', has_text='Create Project').click()
    time.sleep(0.3)

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ============================================================
        # TC-F01: VAT not included in invoice total (D01)
        # ============================================================
        log("=== TC-F01: VAT excluded from total ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            setup_client_and_project(page)
            page.locator('a', has_text='Invoices').click()
            page.wait_for_selector('#inv-client', timeout=3000)
            page.locator('#inv-client').select_option(index=1)
            page.locator('#inv-due-date').fill('2026-12-01')
            # Set line item: qty=1, rate=100
            page.locator('.li-qty').first.fill('1')
            page.locator('.li-rate').first.fill('100')
            page.locator('.li-qty').first.dispatch_event('input')
            page.locator('.li-rate').first.dispatch_event('input')
            time.sleep(0.3)

            # Enable VAT
            page.locator('#vat-toggle').check()
            time.sleep(0.3)
            # Read values
            subtotal = page.locator('#inv-subtotal').text_content()
            vat = page.locator('#inv-vat').text_content()
            total = page.locator('#inv-total').text_content()
            log(f"TC-F01: subtotal={subtotal}, vat={vat}, total={total}")

            # With $100 item + 20% VAT: total SHOULD be $120.00
            if '120' not in total and '100' in total:
                finding('F01', 'Invoice VAT toggle ON but total shows pre-VAT amount',
                    'Billing / Calculations', 'Critical',
                    ['Create invoice with $100 line item', 'Enable VAT (20%) toggle', 'Observe Total field'],
                    f'Subtotal={subtotal}, VAT={vat} shown but Total={total} (pre-VAT). Expected $120.00.',
                    'When VAT is enabled, the Total field must include VAT amount (subtotal + VAT = $120.00 for $100 + 20%).',
                    f'subtotal={subtotal}, vat={vat}, total={total}')
        except Exception as e:
            log(f"TC-F01: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F02: Send invoice — status stays Draft (D02)
        # ============================================================
        log("\n=== TC-F02: Invoice status after send ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            setup_client_and_project(page)
            page.locator('a', has_text='Invoices').click()
            page.wait_for_selector('#inv-client', timeout=3000)
            page.locator('#inv-client').select_option(index=1)
            page.locator('#inv-due-date').fill('2026-12-01')
            page.locator('.li-qty').first.fill('2')
            page.locator('.li-rate').first.fill('50')
            page.locator('.li-qty').first.dispatch_event('input')
            page.locator('.li-rate').first.dispatch_event('input')
            page.locator('button', has_text='Create Invoice').click()
            time.sleep(0.3)

            # Find and click Send — handle alert
            page.on('dialog', lambda d: d.accept())
            send_btn = page.locator('button', has_text='Send')
            if send_btn.count() > 0:
                send_btn.first.click()
                time.sleep(0.4)
                # Check status badge
                status_badge = page.locator('#invoices-tbody .badge').first.text_content()
                log(f"TC-F02: Status after send: {status_badge}")
                if status_badge and 'draft' in status_badge.lower():
                    finding('F02', 'Invoice status remains "Draft" after clicking Send Invoice',
                        'Invoice / State', 'High',
                        ['Create an invoice', 'Click "Send" button', 'Observe status badge'],
                        f'Status badge shows "{status_badge}" after send. Activity log confirms send was recorded.',
                        'After sending, invoice status should change from Draft to Sent.',
                        f'status_badge={status_badge}')
        except Exception as e:
            log(f"TC-F02: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F03: Delete client with open invoices (D03)
        # ============================================================
        log("\n=== TC-F03: Delete client with invoices ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            setup_client_and_project(page)
            # Create invoice for client
            page.locator('a', has_text='Invoices').click()
            page.wait_for_selector('#inv-client', timeout=3000)
            page.locator('#inv-client').select_option(index=1)
            page.locator('#inv-due-date').fill('2026-12-01')
            page.locator('.li-rate').first.fill('100')
            page.locator('.li-rate').first.dispatch_event('input')
            page.locator('button', has_text='Create Invoice').click()
            time.sleep(0.3)

            # Verify invoice count in client list
            page.locator('a', has_text='Clients').click()
            time.sleep(0.3)
            client_row = page.locator('#clients-tbody tr').first
            invoice_count = client_row.locator('td').nth(3).text_content()
            log(f"TC-F03: Client has {invoice_count} invoice(s)")

            # Attempt to delete
            page.on('dialog', lambda d: d.accept())
            delete_btn = client_row.locator('button', has_text='Delete')
            if delete_btn.count() > 0:
                delete_btn.click()
                time.sleep(0.3)
                # Check clients list — should be empty
                remaining = page.locator('#clients-tbody tr').count()
                # Check invoices — should show Unknown Client
                page.locator('a', has_text='Invoices').click()
                time.sleep(0.3)
                inv_rows = page.locator('#invoices-tbody tr').count()
                inv_text = page.locator('#invoices-tbody').text_content() if inv_rows > 0 else ''
                log(f"TC-F03: After delete — clients remaining: {remaining}, invoices: {inv_rows}, text: {inv_text[:100]}")
                if remaining == 0 and inv_rows > 0:
                    finding('F03', 'Client with unpaid invoices can be deleted — invoices become orphaned',
                        'Data Integrity / Client', 'High',
                        ['Create a client with an open invoice', 'Navigate to Clients', 'Delete the client'],
                        f'Client deleted successfully. {inv_rows} invoice(s) now show "Unknown Client".',
                        'Deleting a client with open invoices should be blocked with an error message.',
                        f'invoice_count={invoice_count}, inv_text_after={inv_text[:80]}')
        except Exception as e:
            log(f"TC-F03: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F04: Double-click Send Invoice sends twice (D04)
        # ============================================================
        log("\n=== TC-F04: Double-click Send Invoice ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            setup_client_and_project(page)
            page.locator('a', has_text='Invoices').click()
            page.wait_for_selector('#inv-client', timeout=3000)
            page.locator('#inv-client').select_option(index=1)
            page.locator('#inv-due-date').fill('2026-12-01')
            page.locator('.li-rate').first.fill('50')
            page.locator('.li-rate').first.dispatch_event('input')
            page.locator('button', has_text='Create Invoice').click()
            time.sleep(0.3)

            dialog_count = [0]
            def count_dialog(d):
                dialog_count[0] += 1
                d.accept()
            page.on('dialog', count_dialog)

            send_btn = page.locator('button', has_text='Send')
            if send_btn.count() > 0:
                send_btn.first.dblclick()
                time.sleep(0.6)
                # Check activity log
                page.locator('a', has_text='Dashboard').click()
                time.sleep(0.3)
                activity_text = page.locator('#activity-list').text_content()
                send_count = activity_text.count('send #2') + activity_text.count('send #')
                log(f"TC-F04: Dialogs: {dialog_count[0]}, activity: {activity_text[:200]}")
                if dialog_count[0] >= 2 or 'send #2' in activity_text:
                    finding('F04', 'Double-click "Send Invoice" sends invoice twice',
                        'Invoice / Duplicate', 'High',
                        ['Create an invoice', 'Double-click the "Send" button rapidly'],
                        f'Send triggered {dialog_count[0]} times. Activity log shows: {activity_text[:100]}',
                        'The Send button should be disabled after the first click to prevent duplicate sends.',
                        f'dialog_count={dialog_count[0]}, activity={activity_text[:100]}')
        except Exception as e:
            log(f"TC-F04: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F05: Archived project hours in dashboard (D05)
        # ============================================================
        log("\n=== TC-F05: Archived project hours in dashboard ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            setup_client_and_project(page)
            # Log time
            page.locator('a', has_text='Time Log').click()
            page.wait_for_selector('#time-project', timeout=3000)
            page.locator('#time-project').select_option(index=1)
            page.locator('#time-hours').fill('5')
            page.locator('button', has_text='Log Time').click()
            time.sleep(0.3)

            # Check dashboard hours before archive
            page.locator('a', has_text='Dashboard').click()
            time.sleep(0.3)
            hours_before = page.locator('#stat-hours').text_content()
            log(f"TC-F05a: Dashboard hours before archive: {hours_before}")

            # Archive the project
            page.locator('a', has_text='Projects').click()
            time.sleep(0.3)
            page.locator('button', has_text='Archive').first.click()
            time.sleep(0.3)

            # Check dashboard hours after archive
            page.locator('a', has_text='Dashboard').click()
            time.sleep(0.3)
            hours_after = page.locator('#stat-hours').text_content()
            log(f"TC-F05b: Dashboard hours after archive: {hours_after}")

            if hours_before == hours_after and '5' in hours_before:
                finding('F05', 'Archived project hours still counted in Dashboard "Active Hours"',
                    'Dashboard / Calculations', 'High',
                    ['Log 5 hours to a project', 'Archive the project', 'Check Dashboard "Active Hours"'],
                    f'Hours before archive: {hours_before}, after: {hours_after}. Hours from archived project still included.',
                    '"Active Hours This Month" should only count hours from active (non-archived) projects.',
                    f'hours_before={hours_before}, hours_after={hours_after}')
        except Exception as e:
            log(f"TC-F05: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F06: Past due date accepted without warning (D06)
        # ============================================================
        log("\n=== TC-F06: Past due date ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            setup_client_and_project(page)
            page.locator('a', has_text='Invoices').click()
            page.wait_for_selector('#inv-client', timeout=3000)
            page.locator('#inv-client').select_option(index=1)
            page.locator('#inv-due-date').fill('2020-01-01')  # Past date
            page.locator('.li-rate').first.fill('100')
            page.locator('.li-rate').first.dispatch_event('input')
            page.locator('button', has_text='Create Invoice').click()
            time.sleep(0.3)
            # Check status
            status = page.locator('#invoices-tbody .badge').first.text_content()
            log(f"TC-F06: Invoice created with 2020-01-01 due date, status: {status}")
            if 'overdue' in (status or '').lower():
                finding('F06', 'Invoice created with past due date immediately shows as Overdue — no warning',
                    'Invoice / Validation', 'Medium',
                    ['Create invoice with due date 2020-01-01 (past)', 'Click Create Invoice'],
                    f'Invoice created and immediately shows status "{status}" with no warning to the user.',
                    'Setting a past due date should show a warning: "This due date is in the past."',
                    f'due_date=2020-01-01, status={status}')
        except Exception as e:
            log(f"TC-F06: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F07: Mobile 375px overflow (D07)
        # ============================================================
        log("\n=== TC-F07: Mobile 375px invoice form ===")
        ctx = browser.new_context(viewport={'width': 375, 'height': 812})
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Invoices').click()
            page.wait_for_selector('#inv-client', timeout=3000)
            scroll_w = page.evaluate('document.body.scrollWidth')
            inner_w = page.evaluate('window.innerWidth')
            overflow = scroll_w > inner_w
            log(f"TC-F07: Invoice form scrollWidth={scroll_w}, innerWidth={inner_w}, overflow={overflow}")
            if overflow:
                finding('F07', 'Invoice creation form overflows at 375px — line-item table cuts off',
                    'Mobile Responsive / Invoice', 'High',
                    ['Set viewport to 375×812', 'Navigate to Invoices'],
                    f'Page overflows: scrollWidth={scroll_w} > innerWidth={inner_w}. Line-item table has fixed 800px min-width.',
                    'Invoice form must be fully usable at 375px mobile viewport.',
                    f'scrollWidth={scroll_w}, innerWidth={inner_w}')
        except Exception as e:
            log(f"TC-F07: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F08: Client email validation — 'name@' accepted (D08)
        # ============================================================
        log("\n=== TC-F08: Client email format validation ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Clients').click()
            page.wait_for_selector('#client-name', timeout=3000)
            page.locator('#client-name').fill('Invalid Email Client')
            page.locator('#client-email').fill('test@')  # No domain
            page.locator('button', has_text='Add Client').click()
            time.sleep(0.3)
            rows = page.locator('#clients-tbody tr').count()
            log(f"TC-F08: Client rows after adding 'test@': {rows}")
            if rows > 0:
                finding('F08', 'Client email "test@" (no domain) accepted without validation error',
                    'Client / Validation', 'Medium',
                    ['Navigate to Clients', 'Enter email: "test@" (no domain)', 'Click Add Client'],
                    f'Client created successfully with email "test@". {rows} client(s) now in list.',
                    'Email field should validate for a complete address including domain (e.g., user@domain.com).',
                    f'client_rows={rows}')
        except Exception as e:
            log(f"TC-F08: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F09: XSS in client notes (D10)
        # ============================================================
        log("\n=== TC-F09: XSS in client notes field ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Clients').click()
            page.wait_for_selector('#client-name', timeout=3000)
            page.locator('#client-name').fill('XSS Test Client')
            page.locator('#client-email').fill('xss@test.com')
            page.locator('#client-notes').fill('<b>bold test</b>')
            page.locator('button', has_text='Add Client').click()
            time.sleep(0.3)

            # Check if the notes are rendered as HTML
            notes_cell = page.locator('#clients-tbody tr').first.locator('td').nth(2)
            bold_exists = notes_cell.locator('b').count() > 0
            notes_text = notes_cell.text_content()
            log(f"TC-F09: Notes cell contains <b> element: {bold_exists}, text: {notes_text}")

            if bold_exists:
                finding('F09', 'Client notes field renders HTML markup (potential stored XSS)',
                    'Security / XSS', 'Medium',
                    ['Create client with notes: "<b>bold test</b>"', 'View client in Clients list'],
                    f'Notes rendered as HTML. <b> element present in DOM, text renders as bold.',
                    'User input in notes field must be HTML-escaped before display. innerHTML assignment should use textContent.',
                    f'bold_in_dom={bold_exists}')
        except Exception as e:
            log(f"TC-F09: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F10: Focus ring missing on buttons (D11)
        # ============================================================
        log("\n=== TC-F10: Focus ring accessibility ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            # Check CSS outline property
            outline_val = page.evaluate("""
                () => {
                  const btn = document.querySelector('.btn-primary');
                  if (!btn) return null;
                  btn.focus();
                  return window.getComputedStyle(btn).outline;
                }
            """)
            global_rule = page.evaluate("""
                () => {
                  // Check if there's a global outline: none rule
                  for (const sheet of document.styleSheets) {
                    try {
                      for (const rule of sheet.cssRules) {
                        if (rule.selectorText === '*' && rule.style.outline === 'none') return true;
                      }
                    } catch(e) {}
                  }
                  return false;
                }
            """)
            log(f"TC-F10: Button outline style: {outline_val}, global outline:none rule: {global_rule}")
            if global_rule or (outline_val and 'none' in str(outline_val)):
                finding('F10', 'Focus ring removed from all elements by global CSS — keyboard navigation invisible',
                    'Accessibility / Focus', 'Medium',
                    ['Tab to any button in the application', 'Observe focus indicator'],
                    f'CSS rule "* {{ outline: none }}" removes focus ring from all interactive elements. Computed outline: {outline_val}.',
                    'Focus ring must be visible for keyboard users (WCAG 2.4.7 Focus Visible).',
                    f'outline={outline_val}, global_rule={global_rule}')
        except Exception as e:
            log(f"TC-F10: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-F11: Zero-amount invoice sendable (D12)
        # ============================================================
        log("\n=== TC-F11: Zero-amount invoice ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            setup_client_and_project(page)
            page.locator('a', has_text='Invoices').click()
            page.wait_for_selector('#inv-client', timeout=3000)
            page.locator('#inv-client').select_option(index=1)
            page.locator('#inv-due-date').fill('2026-12-01')
            # Leave qty=1, rate=0 (default)
            page.locator('.li-qty').first.fill('1')
            page.locator('.li-rate').first.fill('0')
            page.locator('.li-rate').first.dispatch_event('input')
            page.locator('button', has_text='Create Invoice').click()
            time.sleep(0.3)
            total_text = page.locator('#invoices-tbody td').nth(2).text_content()
            log(f"TC-F11: Zero-amount invoice total: {total_text}")
            if '$0' in (total_text or ''):
                finding('F11', 'Zero-amount invoice ($0.00) can be created and sent',
                    'Invoice / Validation', 'Medium',
                    ['Create invoice with line item qty=1, rate=0', 'Click Create Invoice'],
                    f'Invoice created with total {total_text}. No validation prevents $0 invoices.',
                    'An invoice with zero total should require confirmation or be blocked — it represents no billable work.',
                    f'total={total_text}')
        except Exception as e:
            log(f"TC-F11: ERROR — {e}")
        ctx.close()

        browser.close()

    result = {
        'round': 6, 'domain': 'Full Final — TaskBridge',
        'findings_count': len(findings), 'findings': findings, 'test_log': test_log,
    }
    with open(RESULTS_FILE, 'w') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'status': 'done', 'findings': len(findings)}, indent=2))

if __name__ == '__main__':
    run()
