# Testing Cup critical-remediation candidate

This directory freezes the remediation that follows the independently reviewed
NO-GO candidate `7635f3edf213ee70b17e1fa988265c60e765f7fd`.

The old candidate, its four Critical Findings, failed retests, model receipt and
raw evidence remain unchanged under `validation/mtc2026/candidates/7635f3edf213/`
and in Git history. Nothing in this directory retroactively changes that verdict.

Implementation candidate: `729b6b2fbd5cecca3fa7837a4af643c8012b4e6f`.

Claude independently reviewed this exact candidate and returned **NO-GO**. It
confirmed the four inherited Critical Findings were fixed, then identified two
additional validation-boundary defects: locally forgeable reviewer receipts and
an allegedly unbound retest catalog. The latter claim was checked against this
manifest: the catalog was already present and hash-bound, but the acceptance
gate did not explicitly enforce that fact. Both concerns were therefore handled
in a later implementation candidate rather than rewriting this record.

Claude selected four catalog tests. The host executed all four against this
exact commit in a fresh clone with Python 3.11 and clone-local `PYTHONPATH`; all
passed and the tree remained clean. Passing tests do not override Claude's
NO-GO recommendation.

This candidate remains historical and is not merge-approved. DeepSeek remained
fail-closed because its authorized credential was not available.
