# Testing Cup candidate 7635f3edf213

This directory is a new candidate-bound validation surface. It does not replace
or rewrite the historical `validation/mtc2026/manifest.json` and its NO-GO
records for `e2e2f910c95d29cab4a5f76aa97e518374578a02`.

The implementation candidate combines PR #19 and the PR #21 remediation on
current `main`. Raw localhost responses and any private execution material stay
outside Git. Only sanitized metrics and cryptographic references are retained
here.

