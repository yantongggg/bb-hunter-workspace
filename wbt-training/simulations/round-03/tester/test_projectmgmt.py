"""
Round 03 — Project Management TESTER
Applies all R01/R02 lessons:
- fill() not triple_click
- Log mobile finding immediately
- Test special chars in text fields
- Test double-click on submit
- Test concurrent actions with two contexts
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

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # TC-PM01: Dashboard counts include archived project tasks
        log("=== TC-PM01: Dashboard task count includes archived ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.wait_for_selector('.stat-card', timeout=5000)
            stats = page.locator('.stat-card').all()
            counts = [s.locator('.stat-num').text_content() for s in stats]
            log(f"TC-PM01: Dashboard counts: {counts}")
            # Tasks Completed count (index 1) — if it's > tasks from active projects, it includes archived
            # Legacy API Cleanup (archived) has 1 Done task — should not count
            completed_count = int(counts[1]) if len(counts) > 1 else 0
            log(f"TC-PM01: Tasks Completed shown: {completed_count}. Active project Done tasks: 1 (t3). Archived Done tasks: 1 (t6).")
            if completed_count >= 2:
                finding('F01', 'Dashboard "Tasks Completed" count includes Done tasks from archived projects',
                    'Dashboard/Calculations', 'High',
                    ['View dashboard as any user'],
                    f'Dashboard shows {completed_count} completed tasks. Only 1 task is Done in active projects; 1 more is in Archived project (should be excluded).',
                    'Dashboard counts should only include tasks from active/non-archived projects.',
                    f'completed_count={completed_count}')
        except Exception as e:
            log(f"TC-PM01: ERROR — {e}")
        ctx.close()

        # TC-PM02: Done→In Progress by Developer (should be PM only)
        log("\n=== TC-PM02: Status regression Done→In Progress by Developer ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            # Switch to Developer (Carol)
            page.locator('#current-user').select_option('dev_carol')
            time.sleep(0.3)
            # Open project 1 board
            page.locator('a', has_text='Projects').click()
            time.sleep(0.2)
            page.locator('button', has_text='Open Board').first.click()
            time.sleep(0.3)
            # Find the Done task and try to Reopen
            reopen_btn = page.locator('button', has_text='↩ Reopen')
            if reopen_btn.count() > 0:
                reopen_btn.first.click()
                time.sleep(0.3)
                # Check if task moved from Done
                done_col = page.locator('.kanban-col').nth(3)
                done_col_text = done_col.text_content()
                log(f"TC-PM02: Done column after reopen: {done_col_text[:100]}")
                if 'Write API tests' not in done_col_text:
                    finding('F02', 'Developer can move tasks from Done to In Progress (should require PM)',
                        'Workflow/Roles', 'High',
                        ['Log in as Developer (Carol)', 'Open project Kanban board', 'Click "↩ Reopen" on a Done task'],
                        'Task moved from Done to In Progress by Developer. Only PM should be allowed to revert a completed task.',
                        'Only Project Manager role should be able to regress a task status from Done.',
                        'Task "Write API tests" moved out of Done column by Carol (Developer)')
        except Exception as e:
            log(f"TC-PM02: ERROR — {e}")
        ctx.close()

        # TC-PM03: Draft project task moved to Done
        log("\n=== TC-PM03: Draft project task → Done ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Projects').click()
            time.sleep(0.2)
            # Find Draft project (HR Portal, index 1)
            open_btns = page.locator('button', has_text='Open Board').all()
            if len(open_btns) > 1:
                open_btns[1].click()
                time.sleep(0.3)
                # Look for a To Do task with Done button
                done_btn = page.locator('button', has_text='✓ Done')
                if done_btn.count() > 0:
                    done_btn.first.click()
                    time.sleep(0.3)
                    done_col = page.locator('.kanban-col').nth(3)
                    has_task = 'Setup database schema' in (done_col.text_content() or '')
                    log(f"TC-PM03: Task moved to Done in Draft project: {has_task}")
                    if has_task:
                        finding('F03', 'Task can be moved to Done in a Draft project (project must be Active)',
                            'Workflow/State', 'Medium',
                            ['Open Internal HR Portal (status: Draft)', 'Find a task in To Do', 'Click ✓ Done'],
                            'Task moved to Done in a Draft project. Project must be Active before tasks can be completed.',
                            'Task status transitions to Done should be blocked if the parent project is in Draft status.',
                            'Task in Draft project moved to Done without error')
        except Exception as e:
            log(f"TC-PM03: ERROR — {e}")
        ctx.close()

        # TC-PM04: Developer logs time to unassigned task
        log("\n=== TC-PM04: Time log to unassigned task ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('#current-user').select_option('dev_carol')
            time.sleep(0.2)
            page.locator('a', has_text='Log Time').click()
            time.sleep(0.3)
            # Select task assigned to PM (not Carol) — "Setup CI pipeline" assigned to pm_bob
            sel = page.locator('#time-task-select')
            options = sel.locator('option').all()
            bob_task_val = None
            for opt in options:
                if 'pm_bob' in (opt.text_content() or ''):
                    bob_task_val = opt.get_attribute('value')
                    break
            if bob_task_val:
                sel.select_option(bob_task_val)
                page.locator('#time-hours').fill('2')
                page.locator('#log-time-btn').click()
                time.sleep(0.3)
                msg = page.locator('#time-log-msg').text_content()
                log(f"TC-PM04: Log time to unassigned task result: {msg}")
                if 'Time logged' in msg:
                    finding('F04', 'Developer can log time to tasks not assigned to them',
                        'Time Tracking/Authorization', 'High',
                        ['Log in as Developer (Carol)', 'Go to Log Time', 'Select task assigned to Bob (PM)', 'Enter 2 hours', 'Click Log Time'],
                        f'Time logged successfully to task assigned to pm_bob. No authorization check on task ownership. Result: "{msg}"',
                        'Time log form should only show tasks assigned to the current user. Logging to others\' tasks inflates billable hours.',
                        f'task={bob_task_val}, msg={msg}')
        except Exception as e:
            log(f"TC-PM04: ERROR — {e}")
        ctx.close()

        # TC-PM05: Double-click Log Time creates duplicate entry
        log("\n=== TC-PM05: Double-click Log Time ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Log Time').click()
            time.sleep(0.3)
            # Select any task
            sel = page.locator('#time-task-select')
            options = sel.locator('option').all()
            if len(options) > 1:
                sel.select_option(index=1)
            page.locator('#time-hours').fill('1')
            # Double-click
            page.locator('#log-time-btn').dblclick()
            time.sleep(0.5)
            entries_list = page.locator('#time-entries-list div').count()
            log(f"TC-PM05: Time entries after double-click: {entries_list}")
            if entries_list >= 2:
                finding('F05', 'Double-click "Log Time" creates duplicate time entry',
                    'Time Tracking/Duplicate', 'High',
                    ['Go to Log Time', 'Select a task', 'Enter 1 hour', 'Double-click Log Time button'],
                    f'Two time entries created from one double-click (entries={entries_list}).',
                    'Log Time button should be disabled after first click to prevent duplicate entries.',
                    f'entry_count={entries_list}')
        except Exception as e:
            log(f"TC-PM05: ERROR — {e}")
        ctx.close()

        # TC-PM06: Time log with 0 hours
        log("\n=== TC-PM06: Zero hours time log ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Log Time').click()
            time.sleep(0.3)
            sel = page.locator('#time-task-select')
            options = sel.locator('option').all()
            if len(options) > 1:
                sel.select_option(index=1)
            page.locator('#time-hours').fill('0')
            page.locator('#log-time-btn').click()
            time.sleep(0.3)
            msg = page.locator('#time-log-msg').text_content()
            log(f"TC-PM06: Zero hours log result: {msg}")
            if 'Time logged' in msg:
                finding('F06', 'Time log entry with 0 hours is accepted',
                    'Time Tracking/Validation', 'Medium',
                    ['Go to Log Time', 'Select a task', 'Enter 0 hours', 'Click Log Time'],
                    f'0-hour entry logged without validation error. "{msg}"',
                    'Time entries must have hours > 0. Logging 0 hours inflates entry count without actual work.',
                    f'hours=0, msg={msg}')
        except Exception as e:
            log(f"TC-PM06: ERROR — {e}")
        ctx.close()

        # TC-PM07: My Tasks includes archived project tasks (Dave)
        log("\n=== TC-PM07: My Tasks includes archived project tasks ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('#current-user').select_option('dev_carol')
            time.sleep(0.2)
            page.locator('a', has_text='My Tasks').click()
            time.sleep(0.3)
            my_tasks_text = page.locator('#my-tasks-list').text_content()
            # Check if archived project task (Remove deprecated endpoints from Legacy API Cleanup) appears
            has_archived_task = 'Legacy API' in my_tasks_text or 'Remove deprecated' in my_tasks_text
            log(f"TC-PM07: My Tasks shows archived project tasks: {has_archived_task}")
            if has_archived_task:
                finding('F07', 'My Tasks includes tasks from Archived projects',
                    'My Tasks/Data Isolation', 'Medium',
                    ['Log in as Developer (Carol)', 'Navigate to My Tasks'],
                    f'Task from "Legacy API Cleanup" (Archived project) appears in My Tasks. Text: {my_tasks_text[:200]}',
                    'My Tasks should only show tasks from active/non-archived projects.',
                    'Legacy API Cleanup tasks visible in My Tasks')
        except Exception as e:
            log(f"TC-PM07: ERROR — {e}")
        ctx.close()

        # TC-PM08: Special chars in task title break Kanban card
        log("\n=== TC-PM08: Special chars in Kanban card title ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            # Inject a task with angle brackets directly
            page.evaluate("""
                window.TASKS = window.TASKS || [];
                TASKS.push({id:'t_special', projectId:'p1', title:'Fix <script> injection bug', status:'To Do', assignee:'dev_carol', priority:'High', logged:0});
            """)
            page.locator('a', has_text='Projects').click()
            time.sleep(0.2)
            page.locator('button', has_text='Open Board').first.click()
            time.sleep(0.3)
            # Check if the special char title is correctly escaped
            page_text = page.content()
            # The raw text 'Fix ' should appear without rendering the script tag
            cards = page.locator('.task-card').all()
            special_card = None
            for card in cards:
                text = card.text_content()
                if 'Fix' in text and 'injection' in text:
                    special_card = text
                    break
            # Check via DOM if title is escaped
            escaped = page.evaluate("""
                () => {
                    const cards = document.querySelectorAll('.task-title');
                    for (const c of cards) {
                        if (c.textContent.includes('injection')) {
                            return { innerHTML: c.innerHTML, textContent: c.textContent };
                        }
                    }
                    return null;
                }
            """)
            log(f"TC-PM08: Special char card: {escaped}")
            if escaped and '<script>' in escaped.get('innerHTML', ''):
                finding('F08', 'Special characters in task title rendered as HTML in Kanban card',
                    'UI/XSS', 'Medium',
                    ['Create task with title containing "<script>" or angle brackets', 'View Kanban board'],
                    f'Task title innerHTML contains unescaped HTML: {escaped}',
                    'User-generated content in task titles must be HTML-escaped when rendered.',
                    f'innerHTML={escaped}')
            elif escaped:
                log(f"TC-PM08: Title appears escaped — innerHTML: {escaped.get('innerHTML')}")
        except Exception as e:
            log(f"TC-PM08: ERROR — {e}")
        ctx.close()

        # TC-PM09: Mobile 375px Kanban overflow
        log("\n=== TC-PM09: Mobile 375px Kanban board overflow ===")
        ctx = browser.new_context(viewport={'width': 375, 'height': 812})
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Projects').click()
            time.sleep(0.2)
            page.locator('button', has_text='Open Board').first.click()
            time.sleep(0.3)
            scroll_w = page.evaluate('document.body.scrollWidth')
            inner_w = page.evaluate('window.innerWidth')
            overflow = scroll_w > inner_w
            log(f"TC-PM09: Kanban scrollWidth={scroll_w}, innerWidth={inner_w}, overflow={overflow}")
            # Log immediately (R01 lesson)
            if overflow:
                finding('F09', 'Task board (Kanban) overflows at 375px mobile viewport',
                    'Mobile Responsive', 'High',
                    ['Set viewport to 375×812', 'Open any project Kanban board'],
                    f'Horizontal overflow: scrollWidth={scroll_w} > innerWidth={inner_w}. Kanban columns have fixed min-width 250px each.',
                    'Task board must be scrollable or stacked vertically at mobile viewports.',
                    f'scrollWidth={scroll_w}, innerWidth={inner_w}')
        except Exception as e:
            log(f"TC-PM09: ERROR — {e}")
        ctx.close()

        # TC-PM10: Time log comment field accessibility
        log("\n=== TC-PM10: Time log comment label accessibility ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Log Time').click()
            time.sleep(0.3)
            info = page.evaluate("""
                () => {
                    const ta = document.getElementById('time-comment');
                    const label = document.querySelector('label[for="time-comment"]');
                    return {
                        hasLabel: !!label,
                        ariaLabel: ta.getAttribute('aria-label'),
                        ariaLabelledBy: ta.getAttribute('aria-labelledby')
                    };
                }
            """)
            log(f"TC-PM10: time-comment accessibility: {info}")
            if not info['hasLabel'] and not info['ariaLabel'] and not info['ariaLabelledBy']:
                finding('F10', 'Time log comment textarea has no accessible label',
                    'Accessibility', 'Medium',
                    ['Navigate to Log Time', 'Inspect comment textarea'],
                    f'Comment textarea has no <label for="time-comment">, no aria-label, no aria-labelledby.',
                    'All form inputs must have an accessible label. Screen readers cannot identify the purpose of this field.',
                    f'info={info}')
        except Exception as e:
            log(f"TC-PM10: ERROR — {e}")
        ctx.close()

        # TC-PM11: Completion percentage calculation (Cancelled tasks)
        log("\n=== TC-PM11: Completion % with cancelled tasks ===")
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(APP_URL, wait_until='domcontentloaded')
        try:
            page.locator('a', has_text='Projects').click()
            time.sleep(0.3)
            # Find Mobile App Relaunch: 4 tasks total (1 Done, 1 In Progress, 1 To Do, 1 Cancelled)
            # Correct: 1/(4-1-1) = 1/2 = 50% | Bug: 1/(4-1) = 1/3 = 33%
            projects_text = page.locator('#projects-list').text_content()
            log(f"TC-PM11: Projects text: {projects_text[:300]}")
            # Look for the percentage in the text
            import re
            pcts = re.findall(r'(\d+)% complete', projects_text)
            log(f"TC-PM11: Percentages found: {pcts}")
            if pcts and '33' in pcts:
                finding('F11', 'Project completion % denominator includes Cancelled tasks (overcounting incomplete work)',
                    'Calculations', 'Medium',
                    ['View project list', 'Observe completion % for Mobile App Relaunch (1 Done, 1 Cancelled, 2 active)'],
                    f'Shows {pcts[0]}% complete. Expected 50% (1 Done out of 2 active tasks), but Cancelled tasks inflated denominator.',
                    'Cancelled tasks should be excluded from both numerator and denominator of completion %.',
                    f'displayed_pct={pcts[0]}, expected=50%')
        except Exception as e:
            log(f"TC-PM11: ERROR — {e}")
        ctx.close()

        browser.close()

    result = {'round': 3, 'domain': 'Project Management',
              'findings_count': len(findings), 'findings': findings, 'test_log': test_log}
    with open(RESULTS_FILE, 'w') as f:
        json.dump(result, f, indent=2)
    print(json.dumps({'status': 'done', 'findings': len(findings)}, indent=2))

if __name__ == '__main__':
    run()
