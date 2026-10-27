---
name: false-positive-validator
description: "Kill false-positive bug bounty leads before reporting. Invoke after any hypothesized finding, HTTP 200 on another ID, scanner hit, or before writing a report."
---

# False-positive validator

A lead becomes a finding only after every check below passes. Rhynorater-style: the validator exists to reduce junk, not to wordsmith.

## Instant rejects

- HTTP status alone (200, 204, 403, 500).
- Accessing an object the caller owns.
- Public/intended data (public profile, public hosted page, published app directory).
- Out of scope host, path, or excluded class in the live brief.
- Known-issue / previously reported root cause on the program’s duplicate list.
- IDOR claimed from sequential guessing of stranger IDs.
- Rate-limit or DoS without a security-invariant failure the program pays for.
- Code-only suspicion with no reachable request.
- Response that lists fields the other tenant is documented to see (example: Klaviyo unpublished-app “basic identifying fields”).

## Must be true

1. **Reachable** on an in-scope host with a self-owned actor.
2. **Invariant** stated in one sentence (who must not do what to whose object).
3. **Delta** is a single changed actor, id, verb, field or order versus a recorded baseline.
4. **Effect** is data the other principal must not see, or a durable state/ledger change, verified by a follow-up read or UI reload.
5. **Impact** is realistic for those fixtures (not “then I become global admin” unless shown).

## Ambiguous responses

- 403/404 with a body: confirm the body is not the other tenant’s object.
- 200 with empty/`null` fields: treat as redaction until a sensitive field or side effect appears.
- GraphQL `errors` plus partial `data`: the partial `data` is the finding surface.
- Same SHA-256 body for A and B: only a finding if the request targeted B’s private object while authenticated as A (or reverse).

## Verdict labels

`confirmed` | `likely` | `inconclusive` | `disproved` | `out-of-scope` | `duplicate-suspect`

If confirmed, hand to `$bb-proof-reporter`. Otherwise write the verdict and the missing proof into the target README.

## Engine gate

Plausibility is not confirmation. Run:

```bash
python3 tools/bbctl.py evidence gate --platform <p> --target <t> --hypothesis H-001
python3 tools/bbctl.py finding confirm --platform <p> --target <t> --hypothesis H-001 --demonstrated-impact "..."
```

The gate requires invariant, in-scope reachability, baseline, one delta, expected vs actual, negative control, persisted effect or sensitive field, reproduction, and no matching false-positive condition. Missing items cap the status at `likely` or below.
