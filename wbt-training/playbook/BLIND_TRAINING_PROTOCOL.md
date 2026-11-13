# Blind Training Protocol

Use this protocol for every new scored training round. A fresh chat or agent is
not sufficient isolation when it can read the manifest from the same directory.

## 1. Build two immutable packages

- **Black-box package**: product brief, start instructions, and runnable app.
- **Sealed-answer package**: manifest, judging rubric, and any builder notes.
- Record SHA-256 for both packages before the tester starts.
- Do not place the sealed package in the tester's workspace or context.

## 2. Give the tester only the black-box package

- Permit only the tools allowed by the exercise.
- Do not disclose missed-defect names, IDs, counts, or categories.
- Record any accidental disclosure as contamination before scoring.

## 3. Freeze the submission

Before opening the sealed package, save the exact findings and record:

- file SHA-256;
- finding count and severities;
- confirmed non-findings;
- contamination disclosures.

The tester may not add, remove, or rewrite findings after this point.

## 4. Judge after the freeze

- Map by behavior/root cause, not matching vocabulary.
- Calculate raw recall, weighted recall, false positives, duplicates, and
  severity calibration from the published rubric.
- Distinguish **benchmark-unmapped** from **product-invalid**. A reproducible
  specification violation outside the seed manifest belongs in a separate
  observation ledger; do not silently teach the event-day tester to ignore it.
- Publish both the score and the mapping table.

## 5. Transfer only general lessons

Safe transfer:

- reproducible test techniques;
- evidence and control-test discipline;
- report structure and severity calibration;
- time management and coverage tracking.

Do not transfer:

- manifest IDs or seeded answers;
- rules such as “file only if manifest-mapped”;
- source-derived implementation details as black-box evidence;
- claims that a handler, CSS rule, or HTTP status proves a defect without
  observed impact.

## 6. Event-day boundary

The competition has no sealed manifest. Use the product brief as the primary
oracle, supported where appropriate by applicable standards, internal
consistency, and demonstrated data corruption or user harm. Put plausible but
not yet proven concerns in observations, not formal defect reports.
