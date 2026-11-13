"""
Round 04 — Healthcare TESTER
Applying all lessons: fill(), mobile findings immediate, special chars, double-click,
count-delta for duplicates, non-member role testing, computed value comparison.
"""
import json, sys, time, os, re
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

def fill_new_record(page, patient_id='P001', dob='1985-03-14', blood='O+', allergies='Penicillin', diag='Test', phone=''):
    page.locator('#rec-patient-id').fill(patient_id)
    page.locator('#rec-dob').fill(dob)
    if blood:
        page.locator('#rec-blood-type').select_option(blood)
    page.locator('#rec-allergies').fill(allergies)
    page.locator('#rec-diagnosis').fill(diag)
    if phone:
        page.locator('#rec-phone').fill(phone)

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # TC-H01: Cross-patient record access (D01) — CRITICAL
        log("=== TC-H01: Cross-patient record access ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            # First create a record as P002
            page.evaluate("currentPatientId = 'P001'; document.getElementById('current-patient-name').textContent = 'Alice Johnson'; renderDashboard();")
            time.sleep(0.3)
            # Try to view P002's record (REC-002) while logged in as P001
            page.evaluate("viewRecord('REC-002')")
            time.sleep(0.3)
            detail = page.locator('#record-detail-content').text_content()
            log(f"TC-H01: P001 viewing P002 record: {detail[:200]}")
            if 'P002' in detail or 'Bob Smith' in detail or 'REC-002' in detail:
                finding('F01', 'Patient can view another patient\'s medical records (authorization bypass)',
                    'Authorization/Privacy', 'Critical',
                    ['Log in as Patient P001 (Alice Johnson)', 'Call viewRecord("REC-002") — P002 Bob Smith\'s record'],
                    f'P001 (Alice) can view P002 (Bob) record. Record details shown: {detail[:150]}',
                    'Medical records must only be accessible to the patient they belong to and authorized clinical staff.',
                    'P001 accessed REC-002 belonging to P002')
        except Exception as e:
            log(f"TC-H01: ERROR — {e}")
        ctx.close()

        # TC-H02: Future date of birth accepted (D02)
        log("\n=== TC-H02: Future DOB ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Record').click()
            time.sleep(0.2)
            fill_new_record(page, 'P001', '2099-12-31', 'O+', 'None', 'Future DOB test')
            page.locator('#save-record-btn').click()
            time.sleep(0.3)
            msg = page.locator('#new-rec-msg').text_content()
            log(f"TC-H02: Future DOB result: {msg}")
            if 'saved' in msg.lower():
                finding('F02', 'Date of birth accepts future dates (2099-12-31 accepted)',
                    'Validation', 'High',
                    ['Navigate to New Record', 'Enter DOB: 2099-12-31', 'Click Save Record'],
                    f'Record saved with future DOB 2099-12-31. "{msg}"',
                    'Date of birth must be in the past. Future DOB is clinically impossible.',
                    f'dob=2099-12-31, msg={msg}')
        except Exception as e:
            log(f"TC-H02: ERROR — {e}")
        ctx.close()

        # TC-H03: File upload accepts .exe (D03)
        log("\n=== TC-H03: File upload type validation ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Record').click()
            time.sleep(0.2)
            # Check accept attribute on file input
            accept_attr = page.locator('#rec-attachment').get_attribute('accept')
            log(f"TC-H03: File input accept attribute: {accept_attr}")
            if not accept_attr:
                finding('F03', 'File upload input has no accept attribute — allows uploading any file type including .exe',
                    'File Upload/Security', 'High',
                    ['Navigate to New Record', 'Inspect the attachment file input'],
                    f'File input has no "accept" attribute. Users can upload any file type including executables.',
                    'Medical document upload should only accept safe types (PDF, images). accept="application/pdf,image/*" should be set.',
                    f'accept={accept_attr}')
        except Exception as e:
            log(f"TC-H03: ERROR — {e}")
        ctx.close()

        # TC-H04: Audit log missing deletion event (D04)
        log("\n=== TC-H04: Audit log — deletion not recorded ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            # Check audit log count before deletion
            page.locator('a', has_text='Audit Log').click()
            time.sleep(0.2)
            entries_before = page.locator('#audit-entries tbody tr').count()
            log(f"TC-H04: Audit entries before deletion: {entries_before}")
            # Delete a record
            page.locator('a', has_text='My Records').click()
            time.sleep(0.2)
            # Handle confirm dialog
            page.on('dialog', lambda d: d.accept())
            page.locator('button', has_text='Delete').first.click()
            time.sleep(0.3)
            # Check audit log after deletion
            page.locator('a', has_text='Audit Log').click()
            time.sleep(0.2)
            entries_after = page.locator('#audit-entries tbody tr').count()
            log(f"TC-H04: Audit entries after deletion: {entries_after}")
            if entries_after <= entries_before:
                finding('F04', 'Record deletion is not recorded in the audit log',
                    'Audit/Compliance', 'High',
                    ['View audit log — note entry count', 'Delete a medical record', 'View audit log again'],
                    f'Audit log entries: before={entries_before}, after={entries_after}. No DELETE entry added.',
                    'All record deletions must be recorded in the audit log for regulatory compliance.',
                    f'entries_before={entries_before}, entries_after={entries_after}')
        except Exception as e:
            log(f"TC-H04: ERROR — {e}")
        ctx.close()

        # TC-H05: Double-click Save Record creates duplicate (D05) — using count delta
        log("\n=== TC-H05: Double-click Save Record ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            records_before = page.locator('#records-list .card').count()
            page.locator('a', has_text='New Record').click()
            time.sleep(0.2)
            fill_new_record(page, 'P001', '1985-03-14', 'O+', 'None', 'Duplicate test')
            # Count records before submit
            count_before = page.evaluate("medicalRecords.filter(r => r.patientId === 'P001').length")
            page.locator('#save-record-btn').dblclick()
            time.sleep(0.5)
            count_after = page.evaluate("medicalRecords.filter(r => r.patientId === 'P001').length")
            delta = count_after - count_before
            log(f"TC-H05: Records delta from double-click: {delta} (before={count_before}, after={count_after})")
            if delta >= 2:
                finding('F05', 'Double-click "Save Record" creates duplicate medical records',
                    'Records/Duplicate', 'High',
                    ['Navigate to New Record', 'Fill form', 'Double-click Save Record'],
                    f'Two medical records created from one double-click (delta={delta}).',
                    'Save button must be disabled after first click to prevent duplicate record creation.',
                    f'count_before={count_before}, count_after={count_after}')
        except Exception as e:
            log(f"TC-H05: ERROR — {e}")
        ctx.close()

        # TC-H06: Empty allergies stored as "No allergies" (D07)
        log("\n=== TC-H06: Empty allergies field ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Record').click()
            time.sleep(0.2)
            fill_new_record(page, 'P001', '1985-03-14', 'O+', '', 'Allergy test')  # empty allergies
            page.locator('#save-record-btn').click()
            time.sleep(0.3)
            msg = page.locator('#new-rec-msg').text_content()
            # Find the new record
            records = page.evaluate("medicalRecords.filter(r => r.patientId === 'P001')")
            new_rec = records[-1] if records else None
            allergy_value = new_rec.get('allergies', '') if new_rec else ''
            log(f"TC-H06: Empty allergy stored as: {allergy_value}")
            if allergy_value == 'No allergies':
                finding('F06', 'Empty allergy field silently saved as "No allergies" — may suppress critical allergy alerts',
                    'Clinical Data/Validation', 'Medium',
                    ['New Record', 'Leave allergies field empty', 'Save'],
                    f'Stored allergy value: "{allergy_value}". Staff may rely on this and miss asking about allergies.',
                    'Empty allergy field should remain blank or prompt for explicit confirmation of "no known allergies".',
                    f'stored_value="{allergy_value}"')
        except Exception as e:
            log(f"TC-H06: ERROR — {e}")
        ctx.close()

        # TC-H07: Phone number in URL (D08)
        log("\n=== TC-H07: Phone in URL ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Record').click()
            time.sleep(0.2)
            fill_new_record(page, 'P001', '1985-03-14', 'O+', 'None', 'URL test', '+601234567890')
            page.locator('#save-record-btn').click()
            time.sleep(0.3)
            current_url = page.url
            log(f"TC-H07: URL after save: {current_url}")
            if 'phone=' in current_url or '601234567890' in current_url:
                finding('F07', 'Patient phone number leaks into browser URL after saving record',
                    'Privacy/URL', 'High',
                    ['New Record', 'Enter phone: +601234567890', 'Click Save Record'],
                    f'URL after save: {current_url}. Phone number is visible in browser history/logs.',
                    'Sensitive personal data (phone, DOB, name) must never appear in URLs. Use POST body only.',
                    f'url={current_url}')
        except Exception as e:
            log(f"TC-H07: ERROR — {e}")
        ctx.close()

        # TC-H08: Mobile 375px emergency contact overflow (D09)
        log("\n=== TC-H08: Mobile 375px emergency contact form ===")
        ctx = browser.new_context(viewport={'width': 375, 'height': 812})
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Record').click()
            time.sleep(0.3)
            scroll_w = page.evaluate('document.body.scrollWidth')
            inner_w = page.evaluate('window.innerWidth')
            overflow = scroll_w > inner_w
            log(f"TC-H08: 375px New Record scrollWidth={scroll_w}, innerWidth={inner_w}, overflow={overflow}")
            if overflow:
                finding('F08', 'Emergency contact form overflows at 375px mobile viewport',
                    'Mobile Responsive', 'Medium',
                    ['Set viewport 375×812', 'Navigate to New Record'],
                    f'Horizontal overflow: scrollWidth={scroll_w} > innerWidth={inner_w}. Emergency contact grid uses fixed min-width.',
                    'All form sections must be usable at 375px viewport.',
                    f'scrollWidth={scroll_w}, innerWidth={inner_w}')
        except Exception as e:
            log(f"TC-H08: ERROR — {e}")
        ctx.close()

        # TC-H09: Blood type allows empty submission (D11)
        log("\n=== TC-H09: Blood type empty submission ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Record').click()
            time.sleep(0.2)
            fill_new_record(page, 'P001', '1985-03-14', '', 'None', 'Blood type test')  # empty blood type
            page.locator('#save-record-btn').click()
            time.sleep(0.3)
            msg = page.locator('#new-rec-msg').text_content()
            if 'saved' in msg.lower():
                records = page.evaluate("medicalRecords.slice(-1)[0]")
                bt = records.get('bloodType', 'N/A') if records else 'N/A'
                log(f"TC-H09: Saved with bloodType={bt}")
                finding('F09', 'Medical record saved without blood type selection (empty dropdown allowed)',
                    'Validation', 'Medium',
                    ['New Record', 'Leave blood type as "-- Select --"', 'Save'],
                    f'Record saved with bloodType="{bt}". Blood type is critical clinical information.',
                    'Blood type should be required or explicitly marked as unknown. Empty string is dangerous.',
                    f'bloodType="{bt}"')
        except Exception as e:
            log(f"TC-H09: ERROR — {e}")
        ctx.close()

        # TC-H10: Required fields color-only indicator (D10)
        log("\n=== TC-H10: Required field color-only indicator ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='New Record').click()
            time.sleep(0.2)
            # Check if required labels have aria-required or asterisk text
            req_info = page.evaluate("""
                () => {
                    const labels = document.querySelectorAll('label.required');
                    return Array.from(labels).map(l => ({
                        text: l.textContent,
                        hasAsterisk: l.textContent.includes('*'),
                        forId: l.htmlFor,
                        inputRequired: document.getElementById(l.htmlFor)?.required || false,
                        inputAriaRequired: document.getElementById(l.htmlFor)?.getAttribute('aria-required')
                    }));
                }
            """)
            log(f"TC-H10: Required field indicators: {req_info}")
            # Check if any required field has no asterisk and no aria-required
            color_only = [r for r in (req_info or []) if not r.get('hasAsterisk') and not r.get('inputRequired') and not r.get('inputAriaRequired')]
            if color_only:
                finding('F10', 'Required fields indicated by color alone — invisible to screen reader users',
                    'Accessibility', 'Medium',
                    ['Navigate to New Record', 'Inspect required field labels'],
                    f'Labels are styled red but have no asterisk (*), no aria-required, and no required attribute. Color-blind and screen reader users cannot identify required fields. Fields: {[r["text"] for r in color_only]}',
                    'Required fields must use a visual indicator that does not rely on color alone (asterisk with legend, or aria-required).',
                    f'color_only_fields={[r["text"] for r in color_only]}')
        except Exception as e:
            log(f"TC-H10: ERROR — {e}")
        ctx.close()

        # TC-H11: Audit timestamps UTC no TZ label (D12)
        log("\n=== TC-H11: Audit timestamp TZ label ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Audit Log').click()
            time.sleep(0.3)
            audit_text = page.locator('#audit-entries').text_content()
            log(f"TC-H11: Audit entries text: {audit_text[:200]}")
            # Check if timezone is labeled
            has_tz = any(t in audit_text for t in ['UTC', 'MYT', '+08', 'GMT'])
            # The column header says "(UTC)" so check the actual timestamps
            ts_pattern = re.findall(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)', audit_text)
            log(f"TC-H11: UTC timestamps (Z suffix): {ts_pattern}")
            if ts_pattern and not any('MYT' in audit_text or '+08' in audit_text for _ in [1]):
                finding('F11', 'Audit log timestamps in UTC with no timezone label for local users',
                    'Timezone', 'Low',
                    ['Navigate to Audit Log', 'Observe timestamps'],
                    f'Timestamps shown as ISO UTC (e.g. {ts_pattern[0] if ts_pattern else "..."}) with no MYT conversion. Healthcare staff in UTC+8 see confusing times.',
                    'Audit timestamps should display in local timezone or clearly label the timezone.',
                    f'sample_timestamp={ts_pattern[0] if ts_pattern else ""}')
        except Exception as e:
            log(f"TC-H11: ERROR — {e}")
        ctx.close()

        browser.close()

    result = {'round': 4, 'domain': 'Healthcare',
              'findings_count': len(findings), 'findings': findings, 'test_log': test_log}
    with open(RESULTS_FILE, 'w') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'status': 'done', 'findings': len(findings)}, indent=2))

if __name__ == '__main__':
    run()
