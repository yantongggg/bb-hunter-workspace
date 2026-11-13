# Testing Cup validation-boundary candidate

This directory freezes implementation candidate
`e5a9625489a8b35f43998512577da1e9d053999d` after the Critical Remediation
Round for PR #21.

Historical records are immutable:

- `7635f3edf213ee70b17e1fa988265c60e765f7fd` remains the original four-Critical
  Claude NO-GO baseline.
- `729b6b2fbd5cecca3fa7837a4af643c8012b4e6f` remains an intermediate Claude
  NO-GO candidate. Claude independently confirmed the original four issues were
  fixed and then identified receipt-identity and catalog-binding concerns.

This candidate adds explicit catalog hash enforcement, handles malformed
Critical Finding shapes fail-closed, and prevents locally authored JSON or Git
metadata from producing automatic GO without an enforceable external reviewer
identity boundary.

The candidate is not merge-approved. Claude must independently review and
retest this exact SHA. DeepSeek remains BLOCKED if its authorized credential is
unavailable. No local record may substitute for either external decision.
