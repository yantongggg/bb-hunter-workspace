# Bug bounty target selection

Use this before creating a new target. The live program brief is authoritative for testing; this rubric only ranks opportunities.

## Hard gates

- Ongoing **paid bug bounty**, not a VDP, audit competition, or employer/internal system.
- Explicit in-scope API or application surface, with a feasible way to obtain self-owned fixtures. Verify current free/trial access and API entitlements from the vendor before scoring testability; a signup link alone is insufficient.
- Rules permit the intended low-rate, manual experiments. Record the official brief with `bbctl scope` before active target requests.
- No unlisted domain, customer account, real-money transfer, or production disruption is needed to prove the first invariant.

## Ranking

Score each 0–3 from evidence in the current official brief and public docs. Record unknown as unknown, not zero.

| Signal | 3 points | 1 point |
| --- | --- | --- |
| Freshness | Launched or materially expanded within 90 days | More than a year old with no recent expansion |
| Competition | Few rewarded/known issues and few researchers | Many rewarded/known issues or crowded hall of fame |
| API depth | Documented multi-resource API with identities and state changes | Mostly static or anonymous read-only endpoints |
| Testability | Two self-owned accounts and fixtures without paid/KYC gates | Significant onboarding or paid gate |
| Impact | Sensitive identity, money, authorization, or tenant boundaries | Mostly public content or low-impact configuration |

Compare at least two candidates. Prefer the highest **testable** opportunity, not the largest headline bounty. A low issue count is a competition signal, not proof that a program is easy. Write the rejected candidate and reason to avoid repeating selection work.

After selection: official scope → architecture and source provenance → top three concrete invariants → one-delta experiments → false-positive review → timestamped run → next pivot. If a path fails, change the actor, object, operation, state, or target based on the observation.
