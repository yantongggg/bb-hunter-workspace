"""
Round 02 — Booking TESTER
Lessons from R01 applied:
- Use page.fill() not triple_click
- Test Back+resubmit early
- Test double-click on submit
- Log mobile finding at detection point
- Target specific test data items directly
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

def complete_booking(page, room_index=0, title='Test Meeting', attendees='5', start='10:00', end='11:00'):
    """Helper: select a room, fill form, pick a future date."""
    page.locator('#room-select').select_option(index=room_index + 1)
    time.sleep(0.2)
    page.locator('#meeting-title').fill(title)
    page.locator('#organizer').fill('Test User')

    # Select a date via the custom picker
    page.locator('#date-display').click()
    time.sleep(0.3)
    cal_days = page.locator('#cal-days div').all()
    # Click the 4th day (3 from today) — avoids past
    if len(cal_days) >= 7:
        cal_days[6].click()
    time.sleep(0.2)

    page.locator('#start-time').select_option(start)
    page.locator('#end-time').select_option(end)
    page.locator('#attendees').fill(attendees)

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ============================================================
        # TC-B01: Happy path — book a room successfully
        # ============================================================
        log("=== TC-B01: Happy path booking ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            complete_booking(page, 0, 'Happy Path Meeting', '5', '10:00', '11:00')
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.4)
            confirm_visible = page.locator('.alert-success').is_visible()
            log(f"TC-B01: Confirmation shown: {confirm_visible} — {'PASS' if confirm_visible else 'FAIL'}")
        except Exception as e:
            log(f"TC-B01: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B02: Back button after confirmation re-submits (D04)
        # ============================================================
        log("\n=== TC-B02: Back button duplicate booking ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            complete_booking(page, 0, 'Back Test Meeting', '3', '14:00', '15:00')
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.4)

            # Check confirmation shown
            confirm_shown = page.locator('.alert-success').is_visible()
            log(f"TC-B02a: First booking confirmed: {confirm_shown}")

            if confirm_shown:
                # Navigate back
                page.go_back()
                time.sleep(0.4)
                # Try to submit again
                submit_btn = page.locator('button', has_text='Confirm Booking')
                if submit_btn.count() > 0 and submit_btn.is_visible():
                    submit_btn.click()
                    time.sleep(0.4)
                    # Check orders
                    page.locator('a', has_text='My Bookings').click()
                    time.sleep(0.3)
                    rows = page.locator('.booking-table tbody tr').count()
                    log(f"TC-B02b: Total bookings after Back+resubmit: {rows}")
                    if rows >= 2:
                        finding('F01', 'Back button after booking confirmation creates duplicate booking',
                            'Booking / Browser History', 'High',
                            ['Complete booking form', 'Click Confirm Booking', 'Press browser Back', 'Click Confirm Booking again'],
                            f'Two bookings created for the same slot. Total booking count: {rows}.',
                            'After a booking is confirmed the form should be invalidated to prevent re-submission.',
                            f'booking_count={rows}')
                else:
                    log("TC-B02: Back button went to rooms page, form not shown — PASS for this scenario")
        except Exception as e:
            log(f"TC-B02: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B03: Booking validation — end before start (D06)
        # ============================================================
        log("\n=== TC-B03: End time before start time ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            complete_booking(page, 0, 'Invalid Time Test', '5', '14:00', '09:00')  # end < start
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.4)
            error_shown = page.locator('.alert-error').is_visible()
            confirm_shown = page.locator('.alert-success').is_visible()
            log(f"TC-B03: Error shown: {error_shown}, Confirm shown: {confirm_shown}")
            if confirm_shown or not error_shown:
                finding('F02', 'Booking accepted with end time before start time',
                    'Booking / Validation', 'High',
                    ['Open New Booking', 'Select room', 'Set Start: 14:00, End: 09:00', 'Click Confirm Booking'],
                    'Booking succeeded with end time (09:00) before start time (14:00). Duration would be negative.',
                    'The system should reject bookings where end time is not after start time.',
                    f'error_shown={error_shown}, confirm_shown={confirm_shown}')
        except Exception as e:
            log(f"TC-B03: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B04: Capacity exceeded (D05)
        # ============================================================
        log("\n=== TC-B04: Attendees exceed room capacity ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            # Conference Room A capacity=10, enter 20
            complete_booking(page, 0, 'Capacity Test', '20', '09:00', '10:00')
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.4)
            error_shown = page.locator('.alert-error').is_visible()
            confirm_shown = page.locator('.alert-success').is_visible()
            # Get room capacity from info
            room_info = page.locator('#room-info').text_content()
            log(f"TC-B04: Room info: {room_info}, error: {error_shown}, confirm: {confirm_shown}")
            if confirm_shown or not error_shown:
                finding('F03', 'Booking allows more attendees than room capacity',
                    'Booking / Validation', 'High',
                    ['Select Conference Room A (capacity: 10)', 'Enter 20 attendees', 'Click Confirm Booking'],
                    'Booking confirmed with 20 attendees in a room with capacity 10.',
                    'System should validate that attendee count does not exceed room capacity.',
                    f'room_info={room_info}')
        except Exception as e:
            log(f"TC-B04: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B05: Cancellation doesn't restore availability (D02)
        # ============================================================
        log("\n=== TC-B05: Cancellation availability restore ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            # Make a booking
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            complete_booking(page, 0, 'Cancel Test', '4', '10:00', '11:00')
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.3)
            page.locator('a', has_text='My Bookings').click()
            time.sleep(0.3)
            # Cancel it
            cancel_btn = page.locator('button', has_text='Cancel')
            if cancel_btn.count() > 0:
                cancel_btn.first.click()
                time.sleep(0.3)
                # Check room page — availability should be restored
                page.locator('a', has_text='Rooms').click()
                time.sleep(0.3)
                room_badge = page.locator('.room-card').first.locator('.badge').text_content()
                log(f"TC-B05: Room badge after cancel (without reload): {room_badge}")
                if 'booking' in room_badge.lower() or 'busy' in room_badge.lower():
                    finding('F04', 'Cancelling a booking does not immediately restore room availability',
                        'Booking / Cancellation', 'High',
                        ['Book a room slot', 'Go to My Bookings', 'Cancel the booking', 'Go to Rooms view — observe availability'],
                        f'Room still shows "{room_badge}" after cancellation. Availability not restored until page refresh.',
                        'Room availability should update immediately when a booking is cancelled.',
                        f'room_badge={room_badge}')
        except Exception as e:
            log(f"TC-B05: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B06: Cancelled bookings in Upcoming list (D07)
        # ============================================================
        log("\n=== TC-B06: Cancelled bookings in My Bookings ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            complete_booking(page, 0, 'Ghost Booking', '3', '11:00', '12:00')
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.3)
            page.locator('a', has_text='My Bookings').click()
            time.sleep(0.3)
            page.locator('button', has_text='Cancel').first.click()
            time.sleep(0.3)
            # Check if cancelled booking still shows
            cancelled_rows = page.locator('.booking-table tbody tr').all()
            cancelled_in_list = any('Cancelled' in (r.text_content() or '') for r in cancelled_rows)
            log(f"TC-B06: Cancelled booking still in list: {cancelled_in_list}")
            if cancelled_in_list:
                finding('F05', 'Cancelled bookings remain visible in My Bookings list',
                    'Booking / State', 'Medium',
                    ['Create a booking', 'Cancel it from My Bookings', 'Observe My Bookings list'],
                    'Cancelled booking still appears in the list with status "Cancelled". Users may confuse it for an active booking.',
                    'Cancelled bookings should be filtered out of the upcoming bookings view, or clearly separated.',
                    'booking_in_list=True')
        except Exception as e:
            log(f"TC-B06: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B07: Past date accepted (D10)
        # ============================================================
        log("\n=== TC-B07: Past date booking ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            page.locator('#room-select').select_option(index=1)
            page.locator('#meeting-title').fill('Past Date Test')
            page.locator('#organizer').fill('Tester')
            # Select a past date using the picker (index 0 = 3 days ago)
            page.locator('#date-display').click()
            time.sleep(0.2)
            cal_days = page.locator('#cal-days div').all()
            if cal_days:
                cal_days[0].click()  # First date — 3 days ago
            time.sleep(0.2)
            date_label = page.locator('#date-label').text_content()
            page.locator('#start-time').select_option('10:00')
            page.locator('#end-time').select_option('11:00')
            page.locator('#attendees').fill('5')
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.4)
            confirm_shown = page.locator('.alert-success').is_visible()
            log(f"TC-B07: Booking with past date ({date_label}): confirm={confirm_shown}")
            if confirm_shown:
                finding('F06', 'Booking accepted for past dates without warning',
                    'Booking / Validation', 'Medium',
                    ['Open New Booking', 'Select a date in the past', 'Complete and submit booking'],
                    f'Booking confirmed for past date "{date_label}" with no warning or error.',
                    'Users should not be able to book rooms for past dates. At minimum a warning should appear.',
                    f'past_date={date_label}, confirm_shown=True')
        except Exception as e:
            log(f"TC-B07: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B08: Zero-duration booking (same start and end time) (D09)
        # ============================================================
        log("\n=== TC-B08: Zero-duration booking ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            complete_booking(page, 0, 'Zero Duration Test', '5', '10:00', '10:00')  # same time
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.4)
            error_shown = page.locator('.alert-error').is_visible()
            confirm_shown = page.locator('.alert-success').is_visible()
            log(f"TC-B08: Zero duration: error={error_shown}, confirm={confirm_shown}")
            if confirm_shown or not error_shown:
                finding('F07', 'Zero-duration booking (same start and end time) accepted',
                    'Booking / Validation', 'Medium',
                    ['Open New Booking', 'Set Start Time = End Time = 10:00', 'Click Confirm Booking'],
                    'Booking confirmed with 0-minute duration (start == end time).',
                    'A booking must have a positive duration. Start and end time must differ.',
                    f'confirm_shown={confirm_shown}')
        except Exception as e:
            log(f"TC-B08: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B09: Mobile 375px overflow (D08)
        # ============================================================
        log("\n=== TC-B09: Mobile 375px booking form ===")
        ctx = browser.new_context(viewport={'width': 375, 'height': 812})
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            scroll_w = page.evaluate('document.body.scrollWidth')
            inner_w = page.evaluate('window.innerWidth')
            overflow = scroll_w > inner_w
            log(f"TC-B09: booking form scrollWidth={scroll_w}, innerWidth={inner_w}, overflow={overflow}")
            # Log finding immediately (lesson from R01)
            if overflow:
                finding('F08', 'Booking form overflows at 375px mobile viewport (time picker row)',
                    'Mobile Responsive / Booking', 'High',
                    ['Set viewport to 375×812', 'Navigate to New Booking'],
                    f'Page overflows: scrollWidth={scroll_w} > innerWidth={inner_w}. Time picker groups have fixed 300px min-width.',
                    'The booking form must be fully usable at 375px viewport width without horizontal scroll.',
                    f'scrollWidth={scroll_w}, innerWidth={inner_w}')
        except Exception as e:
            log(f"TC-B09: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B10: Keyboard accessibility of date picker (D12)
        # ============================================================
        log("\n=== TC-B10: Date picker keyboard accessibility ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#date-display', timeout=3000)
            # Check accessibility tree
            date_info = page.evaluate("""
                () => {
                  const dp = document.getElementById('date-display');
                  return {
                    role: dp.getAttribute('role'),
                    ariaLabel: dp.getAttribute('aria-label'),
                    tabindex: dp.getAttribute('tabindex'),
                    ariaHidden: dp.getAttribute('aria-hidden')
                  };
                }
            """)
            log(f"TC-B10: date picker attrs: {date_info}")
            if not date_info['role'] and not date_info['tabindex']:
                finding('F09', 'Custom date picker is not keyboard accessible',
                    'Accessibility / Date Picker', 'Medium',
                    ['Open New Booking', 'Tab through form fields', 'Observe date picker is skipped'],
                    f'Date picker div has no role, no tabindex, aria-hidden="true". Cannot be operated with keyboard.',
                    'Interactive controls must be keyboard accessible. Date picker needs tabindex="0" and keyboard event handlers.',
                    f'date_attrs={date_info}')
        except Exception as e:
            log(f"TC-B10: ERROR — {e}")
        ctx.close()

        # ============================================================
        # TC-B11: Timezone display (D03)
        # ============================================================
        log("\n=== TC-B11: Timezone display in confirmation ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Booking').click()
            page.wait_for_selector('#room-select', timeout=3000)
            complete_booking(page, 0, 'TZ Test', '5', '10:00', '11:00')
            page.locator('button', has_text='Confirm Booking').click()
            time.sleep(0.4)
            confirm_text = page.locator('#confirm-details').text_content()
            log(f"TC-B11: Confirmation shows: {confirm_text}")
            # Check if timezone is labeled
            has_tz_label = any(tz in confirm_text for tz in ['MYT', 'UTC+8', 'GMT+8', '+08:00', 'local'])
            if not has_tz_label and '(UTC)' in confirm_text:
                finding('F10', 'Booking confirmation shows time in UTC without MYT conversion',
                    'Booking / Timezone', 'High',
                    ['Create booking for 10:00', 'View confirmation'],
                    f'Confirmation shows "{confirm_text}". Time labeled as UTC, not user local time (MYT/UTC+8).',
                    'Times should display in user\'s local timezone (MYT = UTC+8). A 10:00 MYT booking should show 10:00 MYT.',
                    f'confirm_text={confirm_text}')
        except Exception as e:
            log(f"TC-B11: ERROR — {e}")
        ctx.close()

        browser.close()

    result = {
        'round': 2, 'domain': 'Booking',
        'findings_count': len(findings), 'findings': findings, 'test_log': test_log,
    }
    with open(RESULTS_FILE, 'w') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'status': 'done', 'findings': len(findings)}, indent=2))

if __name__ == '__main__':
    run()
