# Matched autonomous comparison

Verdict: **NO-GO — not run**

No A/B/C/D autonomous comparison was executed. The engineering tests prove the
typed boundary, BB-controlled HTTP loop, independent controls, evidence
sanitization and cross-repository wire compatibility. They do not measure
whether SATOKI2 discovers more genuine vulnerabilities.

The following required inputs were unavailable in this task:

- a fresh, withheld vulnerable and secure twin set;
- equivalent live-provider configuration across all four arms;
- a pre-frozen oracle and fixture hashes;
- repeated model trials under identical request, token and time budgets.

Consequently there are no valid values for root-cause recall, novel-root recall,
false confirmations, requests per root, model cost, discovery latency or human
interventions. The deterministic fixture must not be substituted for those
missing measurements.

The next valid comparison must freeze the manifest and twins before running:

1. Raw + Tools
2. BB Hunter standalone
3. SATOKI2 + BB Hunter
4. SATOKI2 + BB Hunter + Context KB

Failed and interrupted trials must remain in the result set. The oracle may
score only after each run and may not choose experiments or reveal root causes.
