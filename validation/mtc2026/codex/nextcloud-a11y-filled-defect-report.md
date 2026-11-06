# BUG-A11Y-001 — Read-only folder description is exposed as an unnamed textbox

**Status:** REPRODUCED  
**Severity / priority:** Medium / P2 — assistive-technology users receive
misleading unnamed form-control semantics for informational content.  
**Frequency:** 2/2 tested viewports

## Environment and role

Nextcloud 35.0.2.2 in an authorised fresh local Docker fixture; Google Chrome
156.0.8078.80; authenticated administrator; reproduced at 1440×900 and 375×812
on `/apps/files/files`.

## Preconditions

The Files page displays its embedded read-only folder description. No private
or third-party data is required.

## Minimal reproduction steps

1. Log in and open **Files → All files**.
2. Navigate the accessibility tree to the embedded folder description.
3. Inspect the `.tiptap` element and its accessible name/state.

## Expected result

Read-only informational content uses appropriate document/region semantics. If
textbox semantics are intentional, the control exposes a meaningful accessible
name and read-only state.

## Actual result

The visible element is `<div contenteditable="false" role="textbox"
class="tiptap ProseMirror">`. It has no `aria-label`, `aria-labelledby`,
`aria-describedby` or `aria-readonly`. Chromium exposes an unnamed `textbox`;
Axe independently reports `aria-input-field-name` for the same node.

## Impact

Screen-reader users can encounter an unnamed editable-control role even though
the content is informational and non-editable, making page structure and
interaction expectations harder to understand.

## Controls and reproduction

- Desktop 1440×900: unnamed textbox reproduced in the accessibility snapshot.
- Mobile 375×812: the same unnamed textbox semantics reproduced.
- Adjacent mobile search candidate: rejected because the accessibility tree
  correctly exposed a button named “Apps, files, messages, and more.”
- DOM control: `contenteditable="false"`; no accessible name/read-only ARIA state.

## Evidence and limitations

- External local evidence: `a11y-retest-results.json`,
  `drill-results-20261105T2353Z.json`, and the Files-page screenshot.
- A real supported screen reader was not available; the report is based on DOM,
  Chromium accessibility-tree and Axe evidence and states that limitation.

## Recommendation

Expose display-only content as document content or a labelled region. If
textbox semantics are required, provide a meaningful accessible name and
`aria-readonly="true"`, then retest with a supported screen reader.
