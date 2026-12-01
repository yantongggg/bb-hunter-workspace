# Bullish Exchange research

**Status:** architecture mapped from official brief and public OpenAPI. SimNext web access is unavailable from the current location; no account, API test, or finding.

## Source and trust boundary

The [current official OpenAPI](https://github.com/bullish-exchange/api-docs/blob/master/src/trading-api/current/bullish-trading-api.yml) documents the SimNext API server alongside production and other servers; only `api.simnext.bullish-test.com` is in this program's explicit scope. It lists bearer-authenticated trading accounts, orders, AMM instructions, MMP settings, trades, custody, withdrawal, derivatives, and OTC operations. The spec is a map, not proof that each feature is enabled for researcher accounts.

The core ownership boundary is user → trading account → order/trade/instruction. Several read endpoints take `tradingAccountId` or an object ID. A two-account control is required; a 200 status, empty list, or error alone proves nothing. Test on owned synthetic SimNext resources only.

## Ranked hypotheses (untested)

| Actor and prerequisite | Baseline → one modification | Expected invariant | Evidence needed |
| --- | --- | --- | --- |
| A and B are separate self-owned SimNext accounts, each with one trading account | A reads own `/v1/accounts/trading-accounts/{id}`; change only the path ID to B's owned ID | A cannot read B's account details | Same-account positive control, cross-account response, B's own readback |
| Same fixture with one A-owned sandbox order | A reads own `/v2/orders/{orderId}?tradingAccountId=A`; change only `tradingAccountId` to B's owned ID, then reverse actor/object | Query account ID must not change order ownership or expose B order | Owner readback plus non-owner result; no real trade |
| Same fixture with synthetic OTC/order data if feature is enabled | A lists own `/v2/otc-trades` or `/v2/orders`; change only `tradingAccountId` to B's owned ID | A receives no B private objects | Distinct markers and both actors' baselines |

These are route-level candidates, not findings. Before tests, verify signup, API key entitlement, synthetic balance and any KYC/2FA requirement in the actual sandbox. Do not test withdrawals or real-money actions merely to cover a route. If account creation or API entitlement is gated, pivot to another target instead of inferring an issue.

## Next state

1. Revisit only if SimNext is available from the researcher's normal authorized location; the 2026-12-01 site returned a geographic availability notice. Do not bypass the restriction.
2. Obtain two self-owned SimNext accounts through the approved Ninja mailbox flow.
3. Confirm current official brief and API availability with one minimal request per control.
4. Record an actor × object × operation matrix and run only the highest-value one-delta case.
