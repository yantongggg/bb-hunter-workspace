# AI Verification Rules

Rules for using AI assistance during the competition without getting penalized.

## What AI CAN do (verified, citable)

- Suggest test ideas based on product description
- Help write professional English in bug reports
- Help structure the test summary
- Review severity classifications against a decision tree
- Suggest NFR checks to run
- Review a bug report for completeness against the 15-field template
- Help with Playwright scripts for automation
- Explain a business rule you are unsure about

## What AI CANNOT substitute for

- Actually performing the test (you must observe the behavior)
- Providing a screenshot or response body (must be real evidence)
- Deciding severity (AI can suggest; you must validate against oracle)
- Filing a report without reproduction (AI output is a hypothesis, not evidence)

## Evidence Gate — Non-Negotiable

Before filing any report:
1. **Reproduce it yourself** — at least once, ideally twice
2. **Explain the oracle** — why is this wrong? (spec/business rule/standard)
3. **Record actual observed output** — exact text, screenshot, or response body
4. **Confirm scope** — is this a real defect or a design choice?

## AI Claims That Must Be Deleted

- "This likely has XSS because..." (needs actual proof)
- "This probably stores passwords in plaintext..." (needs evidence)
- "Competition rules require X..." (unless verified in official docs)
- "Planning hash gets frozen at first execution" (invented rule — not real)

## Good AI Use (earns the bonus 5 points)

- "I asked my AI copilot to suggest high-risk areas based on the product description"
- "AI flagged a potential business rule violation; I verified it by [reproducing steps]"
- "AI drafted the report; I verified every field against observed behavior"
- "AI generated a Playwright script to test the mobile viewport; evidence attached"
