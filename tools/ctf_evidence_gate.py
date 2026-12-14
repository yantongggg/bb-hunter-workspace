#!/usr/bin/env python3
"""Small, deterministic gates learned from exposed CTF attempts.

This module deliberately does not solve a challenge.  It prevents a candidate
or a transport symptom from being promoted beyond the evidence that exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


EVIDENCE_STATUSES = {
    "unverified",
    "candidate_found",
    "local_verified",
    "platform_accepted",
    "disproved",
}


def classify_evidence(evidence: Mapping[str, object]) -> tuple[str, str]:
    """Return the strongest defensible status and a machine-readable reason."""
    platform_checked = evidence.get("platform_checked") is True
    platform_accepted = evidence.get("platform_accepted") is True

    if platform_checked:
        if platform_accepted:
            return "platform_accepted", "exact_platform_oracle_accepted"
        return "disproved", "exact_platform_oracle_rejected"

    if evidence.get("local_exact_oracle_match") is True:
        return "local_verified", "exact_local_oracle_matched"

    if evidence.get("candidate_recovered") is True:
        return "candidate_found", "candidate_without_exact_oracle"

    return "unverified", "insufficient_evidence"


@dataclass(frozen=True)
class ProbeState:
    """Bounded state for avoiding broad or destructive CTF probing."""

    service_manifest_observed: bool = False
    consecutive_malformed: int = 0
    consecutive_transport_failures: int = 0
    instance_reachable: bool = True


def probe_decision(state: ProbeState, action: str) -> tuple[str, str]:
    """Return ``continue`` or ``stop`` for the proposed next probe."""
    if not state.instance_reachable:
        return "stop", "instance_unreachable_restart_or_wait"
    if state.consecutive_transport_failures >= 2:
        return "stop", "transport_circuit_breaker"
    if state.consecutive_malformed >= 3:
        return "stop", "malformed_probe_budget_exhausted"
    if state.service_manifest_observed and action == "broad_scan":
        return "stop", "reuse_observed_service_manifest"
    return "continue", "bounded_hypothesis_allowed"

