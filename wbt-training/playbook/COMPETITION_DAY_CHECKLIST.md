# Competition Day Checklist

## Night Before (13 Nov 2026)
- [ ] Platform login works: worldbesttester.com/participant/dashboard
- [ ] Teammate (Rui Yi Hong) login confirmed
- [ ] StreamYard link saved: streamyard.com/watch/cRrd9TwnMrDF
- [ ] Playbook printed or pinned in browser tab
- [ ] Evidence folder created and writable
- [ ] MYT clock visible (macOS: add MYT to menu bar clock)
- [ ] Screenshot shortcut tested (Cmd+Shift+4)
- [ ] Chrome DevTools network tab: know how to export HAR

## Morning of 14 Nov 2026
- [ ] Wake up by 08:30 MYT
- [ ] Join StreamYard at **09:30 MYT**
- [ ] Confirm with teammate: roles split (Explorer = Yan Tong, Reporter = Rui Yi)
- [ ] Chrome: extensions disabled (no password manager autofill interference)
- [ ] DevTools: Performance tab ready, Network tab ready
- [ ] Text editor open for bug report drafts
- [ ] `final/LIVE_LEDGER.md` open for coverage, time, evidence and AI-use logs
- [ ] Timer app set to 180 minutes (starts at 10:00)

## At 10:00 MYT — Competition Start

### T+00–10: Recon (DO NOT SKIP)
1. Read the product description fully
2. Map: pages, roles, objects, actions
3. Rank top 5 risks
4. Write 3–5 test charters
5. Lock the plan — do not change scope mid-competition

### T+10–25: Design
1. 10 test conditions from risk map
2. 5 test cases for P0 areas (numbered TC-001…)
3. NFR checklist: which apply?

### T+25–100: Core Execution
- Happy path first (know the golden path before breaking it)
- P0 risks → P1 risks
- Document every surprising behavior (even if not a defect yet)
- Track tests, confirmed defects, and minutes spent per feature area
- Eight-minute micro-charters; three-minute proof gate per anomaly
- Two-minute score/coverage control check every 20 minutes
- Save screenshots continuously

### T+100–120: Depth + NFR
- Mobile 375px (Chrome DevTools device emulation)
- Keyboard navigation
- Performance: any freeze > 3 s?
- Role boundary: try forbidden action as lower-privilege user

### T+120–140: Reproduce + Dedup
- Reproduce every candidate defect
- Merge any duplicates
- Kill any false positives

### T+140–175: Four-Slide Summary
- Fill FINAL_SUMMARY_TEMPLATE.md
- Recommendation: GO / CONDITIONAL-GO / NO-GO

### T+175–180: Submission Audit
- Every report: 15 fields complete?
- Severity: not inflated?
- Evidence: real, attached?
- English: clear and professional?

## Two-Person Split Suggestion
| Role | Yan Tong Chye | Rui Yi Hong |
|------|--------------|-------------|
| T+00–25 | Product map + risk rank | Charters + test cases |
| T+25–100 | Exploratory (happy path + state) | Exploratory (permissions + data) |
| T+100–120 | NFR (mobile + perf) | Maintain feature/time ledger |
| T+120–140 | Reproduce candidates | Dedup + evidence audit |
| T+140–175 | Validate reports | Build four-slide summary |
| T+175–180 | Final audit + submit | Final audit + submit |
