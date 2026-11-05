"""Durable, explicit soft-budget accounting for model-backed planners.

The Codex CLI does not expose the provider Responses API `max_output_tokens`
parameter. Reservations therefore prevent calls that cannot safely fit a
declared application budget, but they are not represented as provider hard
caps. Unknown final usage consumes the full reservation.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


class BudgetUnavailable(RuntimeError):
    """Raised before provider execution when no conservative reservation fits."""


@dataclass(frozen=True)
class ModelBudgetPolicy:
    token_limit: int
    per_call_reserve: int
    hidden_input_reserve: int = 0
    output_reserve: int = 25_000

    def __post_init__(self) -> None:
        for name, value in asdict(self).items():
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if self.token_limit <= 0 or self.per_call_reserve <= 0:
            raise ValueError("token_limit and per_call_reserve must be positive")

    @property
    def fingerprint(self) -> str:
        raw = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode()).hexdigest()


def chargeable_tokens(usage: dict[str, Any]) -> int | None:
    """Count total usage once; cache/reasoning details are component subsets."""
    total = usage.get("total_tokens")
    if isinstance(total, (int, float)) and not isinstance(total, bool) and total >= 0:
        return int(total)

    def exact_or_nested(name: str) -> int | None:
        values = [value for key, value in usage.items()
                  if (key == name or key.endswith("." + name)) and
                  isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0]
        return int(sum(values)) if values else None

    input_tokens = exact_or_nested("input_tokens")
    output_tokens = exact_or_nested("output_tokens")
    if input_tokens is None or output_tokens is None:
        return None
    return input_tokens + output_tokens


class ModelBudgetLedger:
    SCHEMA = "bbintel.model_budget.v1"

    def __init__(self, path: Path, policy: ModelBudgetPolicy) -> None:
        self.path = Path(path)
        self.policy = policy
        if self.path.is_file():
            self.state = json.loads(self.path.read_text())
            self._validate()
            self._recover_inflight()
        else:
            self.state = {
                "schema": self.SCHEMA, "policy": asdict(policy),
                "policy_sha256": policy.fingerprint,
                "enforcement": "soft_fail_closed_reservation",
                "provider_native_output_limit": False,
                "hard_cap_supported": False,
                "consumed_tokens": 0, "invocations_started": 0,
                "invocations_completed": 0, "blocked_invocations": 0,
                "unknown_usage_invocations": 0,
                "active": {}, "records": [],
            }
            self._save()

    def _validate(self) -> None:
        if (not isinstance(self.state, dict) or self.state.get("schema") != self.SCHEMA or
                self.state.get("policy_sha256") != self.policy.fingerprint or
                self.state.get("policy") != asdict(self.policy)):
            raise ValueError("Model budget ledger policy mismatch; refusing budget reset")
        if not isinstance(self.state.get("active"), dict) or not isinstance(
                self.state.get("records"), list):
            raise ValueError("Invalid model budget ledger")

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(self.state, indent=2, sort_keys=True) + "\n")
        os.chmod(temporary, 0o600)
        os.replace(temporary, self.path)

    def _recover_inflight(self) -> None:
        if not self.state["active"]:
            return
        for reservation_id, row in sorted(self.state["active"].items()):
            amount = int(row["reserved_tokens"])
            self.state["consumed_tokens"] += amount
            self.state["unknown_usage_invocations"] += 1
            self.state["records"].append({
                **row, "reservation_id": reservation_id,
                "status": "interrupted_unknown_usage_charged_reservation",
                "charged_tokens": amount, "usage_status": "unknown_charged_reservation",
            })
        self.state["active"] = {}
        self._save()

    def reserve(self, *, prompt_bytes: int) -> dict[str, Any]:
        if not isinstance(prompt_bytes, int) or prompt_bytes < 0:
            raise ValueError("prompt_bytes must be a non-negative integer")
        estimated_input = prompt_bytes + self.policy.hidden_input_reserve
        amount = max(self.policy.per_call_reserve,
                     estimated_input + self.policy.output_reserve)
        remaining = self.remaining_tokens
        if amount > remaining:
            self.state["blocked_invocations"] += 1
            self._save()
            raise BudgetUnavailable(
                f"soft model budget cannot reserve {amount} tokens from {remaining} remaining")
        sequence = int(self.state["invocations_started"]) + 1
        reservation_id = f"MB-{sequence:06d}"
        row = {
            "sequence": sequence, "prompt_bytes": prompt_bytes,
            "estimated_input_tokens_upper_bound": estimated_input,
            "output_reserve": self.policy.output_reserve,
            "reserved_tokens": amount,
        }
        self.state["active"][reservation_id] = row
        self.state["invocations_started"] = sequence
        self._save()
        return {"reservation_id": reservation_id, **row}

    def settle(self, reservation_id: str, *, usage_events: list[dict[str, Any]],
               status: str) -> dict[str, Any]:
        row = self.state["active"].pop(reservation_id, None)
        if row is None:
            raise ValueError("Unknown model budget reservation")
        charges = [chargeable_tokens(event) for event in usage_events]
        known = bool(charges) and all(value is not None for value in charges)
        charged = sum(int(value) for value in charges if value is not None) if known else int(
            row["reserved_tokens"])
        if not known:
            self.state["unknown_usage_invocations"] += 1
        reported_usage: dict[str, int | float] = {}
        for event in usage_events:
            for key, value in event.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    reported_usage[key] = reported_usage.get(key, 0) + value
        self.state["consumed_tokens"] += charged
        self.state["invocations_completed"] += 1
        record = {
            **row, "reservation_id": reservation_id, "status": status,
            "usage_event_count": len(usage_events),
            "reported_usage": reported_usage,
            "upstream_request_count": "unknown",
            "usage_status": "reported" if known else "unknown_charged_reservation",
            "charged_tokens": charged,
            "reservation_exceeded": charged > int(row["reserved_tokens"]),
            "budget_exceeded_after_settlement": self.state["consumed_tokens"] > self.policy.token_limit,
        }
        self.state["records"].append(record)
        self._save()
        return record

    @property
    def remaining_tokens(self) -> int:
        held = sum(int(row["reserved_tokens"]) for row in self.state["active"].values())
        return max(0, self.policy.token_limit - int(self.state["consumed_tokens"]) - held)

    def snapshot(self) -> dict[str, Any]:
        return {
            key: self.state[key] for key in (
                "schema", "policy", "policy_sha256", "enforcement",
                "provider_native_output_limit", "hard_cap_supported",
                "consumed_tokens", "invocations_started", "invocations_completed",
                "blocked_invocations", "unknown_usage_invocations",
            )
        } | {
            "remaining_tokens": self.remaining_tokens,
            "active_reservations": len(self.state["active"]),
            "records": list(self.state["records"]),
        }
