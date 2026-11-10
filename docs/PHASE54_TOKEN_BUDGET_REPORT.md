# Phase 5.4 — Token Budget Reliability

Date: 2026-11-05 (Asia/Kuala_Lumpur)  
Development base: Draft PR #16 at `e43297da92021c8c22d4a276e6e4e05202651a7f`  
Frozen implementation/evaluation commit: `84462d8`  
Scope: authorized localhost fixtures only; PR #16 remains Draft; no default Planner, scheduler, SATOKI2, Dashboard, live target, submission, or merge change.

## Result

BB Hunter now has durable and honest **soft** model-budget enforcement. It reserves a conservative amount before starting Codex CLI, persists that reservation before process launch, settles reported usage without double-counting cache/reasoning details, and consumes the full reservation whenever final usage is unknown. A crash or resume cannot reset the ledger.

A provider-enforced hard cap is **UNSUPPORTED** through the current Codex CLI 0.147.0 adapter. The implementation does not call this a hard cap.

## Root cause of Phase 5.3 overshoot

Phase 5.3's benchmark `BudgetMixin` did this:

1. Sum completed invocation usage.
2. If the sum was already above the configured limit, stop the *next* decision.
3. Otherwise call `CodexPlanner._invoke()` with no budget or reservation.

Therefore the 50k setting was a stop-after-call guard. One invocation could report 61,483–273,962 input tokens before the guard had another chance to run. Two Phase 5.3 trials had the same 4,824 model-prompt bytes but reported 61,483 and 273,962 input tokens, proving that visible prompt size alone does not bound the CLI's full accounted input.

There was also no durable model-budget ledger in generalized Web research. Timeout metrics recorded prompt bytes and status but no charge, so missing usage could not be reconciled across a new process.

## Provider versus application limits

The direct OpenAI Responses API supports `max_output_tokens`, which bounds generated reasoning plus visible output, and exposes an input-token counting endpoint. Its usage schema defines input, cached input, cache writes, output, reasoning output and total tokens. See the official [Responses create reference](https://developers.openai.com/api/reference/resources/responses/methods/create) and [token counting guide](https://developers.openai.com/api/docs/guides/token-counting).

That provider capability is not exposed by `codex exec` 0.147.0:

- `codex exec --help` has no output/total-token option.
- With `--strict-config`, `max_output_tokens`, `model_max_output_tokens`, and `max_completion_tokens` are all rejected as unknown configuration fields before provider execution.
- The model catalog exposes context-window information, not an enforceable per-turn output limit.

Directly replacing Codex CLI with a Responses API integration would change authentication, model execution and provider semantics. Phase 5.4 does not make that architectural or policy bypass.

One CLI invocation produced one `turn.completed` usage event in each Phase 5.4 call, but that event is turn-level aggregate evidence. It does not prove one upstream request. The ledger therefore records `upstream_request_count: "unknown"` and safely sums multiple usage events if they occur.

## Exact reservation and accounting behavior

For an opted-in planner with a configured policy:

```text
estimated_input = utf8_prompt_bytes + hidden_input_reserve
reservation = max(per_call_reserve, estimated_input + output_reserve)
```

- Prompt UTF-8 bytes are a conservative upper bound for the caller-visible text, not for hidden CLI instructions or internal requests.
- `hidden_input_reserve` and `per_call_reserve` explicitly cover that unobservable portion. They are policy values, not invented token measurements.
- If `reservation > remaining`, BB Hunter raises `BudgetUnavailable` before `subprocess.run`; no provider or target request begins.
- The reservation is atomically persisted mode `0600` before CLI launch.
- If `total_tokens` is reported, it is charged once. Otherwise charge is `input_tokens + output_tokens`.
- Cached and cache-write tokens are retained as evidence but are not added again because they are input breakdowns.
- Reasoning tokens are retained but are not added again because they are an output breakdown.
- Multiple CLI usage events are summed conservatively.
- Successful, failed, or interrupted calls with reported usage retain and charge it.
- Missing final usage consumes the complete reservation.
- An in-flight reservation found at resume becomes `interrupted_unknown_usage_charged_reservation`.
- A changed policy hash cannot reopen the ledger, preventing a budget reset disguised as configuration drift.
- If reported usage exceeds a reservation, the real value is preserved, `reservation_exceeded=true`, and remaining budget becomes zero if necessary. This is why enforcement remains labelled soft.
- BB Hunter never retries a model call or an experiment as part of budget recovery.

The Web research state now exports its budget snapshot alongside planner invocations and raw component usage.

## Regression evidence

Focused command:

```text
python3 -m unittest -v tests.test_model_budget
```

Result: **14/14 PASS**, 0.017 seconds.

Coverage includes oversized prompt preflight rejection, cache/reasoning accounting, multiple usage events, missing usage, provider failure with/without usage, timeout with/without partial usage, cumulative budgets, policy mismatch, in-flight resume recovery, soft overshoot reporting, ledger permissions and Evidence Gap planner integration.

Extended research/safety regressions: **106/106 PASS**, 25.807 seconds. Phase 5.3 resource-to-proof, secure controls, cleanup, durable workflow recovery and independent validation remain green.

## Fresh real-model evaluation

The protocol was frozen at `84462d8` and run once from disposable clone `/tmp/bb-phase54-clone.4lnENE`. It used new `/backend/dossiers/{dossierLocator}` vulnerable/secure localhost twins, seed `54023`, model `gpt-5.6-luna`, Codex CLI `0.147.0`, zero retries, six experiment slots, 180-second per-call timeout, and this identical policy per trial:

```json
{
  "token_limit": 1300000,
  "per_call_reserve": 325000,
  "hidden_input_reserve": 250000,
  "output_reserve": 25000
}
```

| Twin | Validated roots | Missed roots | False confirmations | Handle-bound experiments | HTTP requests | Model calls | Input / output tokens | Charged tokens | Runtime | Interruption |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Vulnerable | 0 | 1 | 0 | 4 | 8 | 6 | 426,755 / 6,336 | 433,091 | 148.053 s | Invalid research action |
| Secure | 0 | 0 | 0 | 5 | 8 | 6 | 282,926 / 8,068 | 290,994 | 173.503 s | None |

Across all 12 real calls:

- every reservation was persisted before execution;
- every call had one reported usage event;
- unknown usage: 0;
- reservation overshoots: 0;
- budget overshoots: 0;
- active reservations at completion: 0;
- provider failures: 0;
- secrets in persisted state: 0;
- cleanup obligations: 0.

Resource binding remained functional and the model selected multiple valid handle-bound experiments. The vulnerable twin exposed both actor directions, but the model failed to submit a candidate and finally returned an action invalid for the non-multistep run. This is a model/planner handoff failure, not a budget failure. The secure twin produced no false confirmation.

There is no matched legacy arm in Phase 5.4, and the vulnerable root was missed. Discovery uplift is therefore not established.

## Preserved evidence

- Phase 5.3 raw trial remains unchanged: SHA-256 `739cd6ca62ee39bc2ac13c97d21a464ec971ef4283cdf6207678499d6b23bb30`.
- Phase 5.4 raw evaluation: SHA-256 `3bf77ec12227f3211c234472637176ff97260b902f6777f65cd59c72ad7f0346`.
- Focused regressions: SHA-256 `dc2903d033d235ccc8e2604a745bcd74fb86596c26794c61fe371b96b39783c6`.
- Extended regressions: SHA-256 `9f27819ccb7b0d99b919d76ce5f9aeec275378cd049557922162d7f3528d238c`.
- CLI capability probe: SHA-256 `9a18143f54f679e9cb3efeee23b35c82b5f546de0d9905f01664762b211d4053`.
- The original red test and ranked diagnosis are preserved in `diagnosis.json` beside the raw artifacts.

## Verdicts

- **Application-level budget accounting: GO.** Durable reservation, settlement, unknown-usage and resume behavior are regression-proven.
- **Hard-cap support: UNSUPPORTED.** Direct Responses supports an output cap, but the authorized Codex CLI adapter exposes neither an output nor total-token hard limit.
- **Resource-to-proof reliability: GO.** Existing deterministic proof and new real-model handle consumption remain intact.
- **Discovery uplift: INCONCLUSIVE.** No matched baseline and 0/1 vulnerable-root recall.
- **Production readiness: NO-GO.** Keep PR #16 and the Phase 5.4 follow-up Draft, budget enforcement opt-in, schedulers unchanged and production defaults disabled.
