"""Evidence-bound closure coverage for research surfaces.

The ledger records negative space without allowing a research claim to become
machine-observed evidence. One surface/risk pair has one current state and an
append-only transition history.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from .core import read_json, utc_now, write_json


CLOSURES = (
    "validated_candidate",
    "ruled_out",
    "open_proof_gap",
    "no_issue_observed",
    "not_applicable",
)
ASSERTION_SOURCES = ("MACHINE_OBSERVED", "RESEARCHER_CLAIM")
_BOUND_FIELDS = ("actor", "resource", "operation", "interface", "version", "permissions",
                 "attacker_path")


def _validate_ruled_out(evidence: dict[str, Any]) -> None:
    expected = evidence.get("expected_binding") or {}
    control = evidence.get("control") or {}
    binding = control.get("binding") or {}
    precise = (
        str(control.get("claim_type") or "").upper() in {"OBSERVED", "DOCUMENTED"}
        and bool(control.get("source_id"))
        and bool(control.get("location"))
        and bool(control.get("action"))
        and control.get("before_sink") is True
        and control.get("covers_attacker_path") is True
        and all(expected.get(field) and expected.get(field) == binding.get(field)
                for field in _BOUND_FIELDS)
    )
    if not precise:
        raise ValueError("ruled_out requires a named control on the precise attacker path")


class CoverageLedger:
    """Persist and reconcile one closure record per surface/risk pair."""

    def __init__(self, path: Path, *, verified_evidence_refs: set[str] | None = None):
        self.path = Path(path)
        self.verified_evidence_refs = frozenset(str(ref) for ref in
                                                (verified_evidence_refs or set()))
        self.document = read_json(self.path, default={
            "schema": "bbintel.closure_coverage.v1", "entries": [],
        })

    @staticmethod
    def _key(surface: str, risk_area: str) -> str:
        canonical = f"{surface.strip().lower()}\n{risk_area.strip().lower()}"
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    def record(self, *, surface: str, risk_area: str, closure: str,
               assertion_source: str, evidence: dict[str, Any]) -> dict[str, Any]:
        if not surface.strip() or not risk_area.strip():
            raise ValueError("surface and risk_area are required")
        if closure not in CLOSURES:
            raise ValueError("invalid closure")
        if assertion_source not in ASSERTION_SOURCES:
            raise ValueError("invalid assertion_source")
        if closure == "not_applicable":
            refs = [str(ref) for ref in evidence.get("applicability_refs") or []]
            claim_type = str(evidence.get("claim_type") or "").upper()
            if (claim_type not in {"OBSERVED", "DOCUMENTED"} or not refs or
                    any(ref not in self.verified_evidence_refs for ref in refs)):
                closure = "open_proof_gap"
                evidence = {
                    "missing": ["verified not-applicable evidence"],
                    "requested_closure": "not_applicable",
                    "unverified_evidence": evidence,
                }
        if closure in {"validated_candidate", "no_issue_observed"} and \
                assertion_source != "MACHINE_OBSERVED":
            raise ValueError(f"{closure} requires MACHINE_OBSERVED provenance")
        if closure == "validated_candidate" and not evidence.get("independent_validation_ref"):
            raise ValueError("validated_candidate requires independent_validation_ref")
        if closure == "no_issue_observed" and not evidence.get("experiment_refs"):
            raise ValueError("no_issue_observed requires experiment_refs")
        if closure == "validated_candidate" and \
                str(evidence["independent_validation_ref"]) not in self.verified_evidence_refs:
            closure = "open_proof_gap"
            evidence = {
                "missing": ["verified independent validation reference"],
                "requested_closure": "validated_candidate",
                "unverified_evidence": evidence,
            }
        if closure == "no_issue_observed" and any(
                str(ref) not in self.verified_evidence_refs
                for ref in evidence.get("experiment_refs") or []):
            closure = "open_proof_gap"
            evidence = {
                "missing": ["verified experiment references"],
                "requested_closure": "no_issue_observed",
                "unverified_evidence": evidence,
            }
        if closure == "open_proof_gap" and not evidence.get("missing"):
            raise ValueError("open_proof_gap requires missing evidence")
        if closure == "ruled_out":
            _validate_ruled_out(evidence)
            source_id = str((evidence.get("control") or {}).get("source_id") or "")
            if source_id not in self.verified_evidence_refs:
                closure = "open_proof_gap"
                evidence = {
                    "missing": ["verified decisive control reference"],
                    "requested_closure": "ruled_out",
                    "unverified_evidence": evidence,
                }
        key = self._key(surface, risk_area)
        existing = next((row for row in self.document["entries"]
                         if row["entry_id"] == key), None)
        now = utc_now()
        current = {
            "entry_id": key,
            "surface": surface.strip(),
            "risk_area": risk_area.strip(),
            "closure": closure,
            "assertion_source": assertion_source,
            "evidence": evidence,
            "updated_utc": now,
        }
        if existing is None:
            current["created_utc"] = now
            current["history"] = []
            self.document["entries"].append(current)
            result = current
        else:
            if (existing.get("closure") == closure and
                    existing.get("assertion_source") == assertion_source and
                    existing.get("evidence") == evidence):
                return dict(existing)
            history = list(existing.get("history") or [])
            history.append({key: value for key, value in existing.items()
                            if key not in {"entry_id", "surface", "risk_area", "history"}})
            existing.update(current)
            existing["history"] = history
            result = existing
        write_json(self.path, self.document)
        return dict(result)

    def artifact(self, *, run_status: str | None = None) -> dict[str, Any]:
        if run_status is not None:
            self.document["run_status"] = run_status
            write_json(self.path, self.document)
        counts = {closure: 0 for closure in CLOSURES}
        provenance = {source: 0 for source in ASSERTION_SOURCES}
        for row in self.document["entries"]:
            counts[row["closure"]] += 1
            provenance[row["assertion_source"]] += 1
        gaps = [row for row in self.document["entries"]
                if row["closure"] == "open_proof_gap"]
        status = str(self.document.get("run_status") or "completed")
        interrupted = status in {"paused", "interrupted", "blocked", "cleanup_incomplete",
                                 "failed", "running"}
        artifact = {
            **self.document,
            "summary": {key: value for key, value in counts.items() if value},
            "provenance": {key: value for key, value in provenance.items() if value},
            "gaps": gaps,
            "run_status": status,
            "complete": bool(self.document["entries"]) and not gaps and not interrupted,
        }
        write_json(self.path, artifact)
        self.document = artifact
        return artifact


def reconcile_research_coverage(path: Path, state: dict[str, Any], catalog: Any) -> dict[str, Any]:
    """Derive honest closure coverage from the runtime's persisted observations."""
    decisions = [row for row in state.get("decisions") or []
                 if row.get("action") == "experiment" and row.get("experiment")]
    independently_validated_ids = {
        str(row.get("candidate_id")) for row in state.get("validations") or []
        if row.get("candidate_id") and row.get("independently_validated") is True
    }
    verified_refs = {
        str(row.get("id")) for row in decisions if row.get("id")
    } | independently_validated_ids
    ledger = CoverageLedger(path, verified_evidence_refs=verified_refs)
    by_operation: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for decision in decisions:
        experiment = decision.get("experiment") or {}
        operation = (str(experiment.get("endpoint") or ""),
                     str(experiment.get("method") or "GET").upper())
        by_operation.setdefault(operation, []).append(decision)
    candidates = {str(row.get("decision_id") or ""): row
                  for row in state.get("candidates") or []}
    validations = {str(row.get("candidate_id") or ""): row
                   for row in state.get("validations") or []}

    for endpoint in catalog.endpoints():
        methods = list(endpoint.get("methods") or ["GET"])
        for method in methods:
            method = str(method).upper()
            attempts = by_operation.get((str(endpoint["id"]), method), [])
            surface = f"{method} {endpoint['path_template']}"
            validated = None
            source_decision = None
            for decision in attempts:
                candidate = candidates.get(str(decision.get("id") or ""))
                validation = validations.get(str((candidate or {}).get("id") or ""))
                if validation and validation.get("independently_validated") is True:
                    validated = candidate
                    source_decision = decision
                    break
            if validated is not None:
                ledger.record(
                    surface=surface, risk_area="authorization and business invariants",
                    closure="validated_candidate", assertion_source="MACHINE_OBSERVED",
                    evidence={
                        "independent_validation_ref": validated["id"],
                        "experiment_refs": [source_decision["id"]],
                        "source_refs": endpoint.get("sources") or [],
                    },
                )
                continue
            experiment_refs = [str(row.get("id")) for row in attempts]
            missing = (["independent security-effect reproduction or a precisely bound control"]
                       if attempts else ["runtime experiment"])
            ledger.record(
                surface=surface, risk_area="authorization and business invariants",
                closure="open_proof_gap", assertion_source="MACHINE_OBSERVED",
                evidence={
                    "missing": missing,
                    "experiment_refs": experiment_refs,
                    "source_refs": endpoint.get("sources") or [],
                },
            )
    return ledger.artifact(run_status=str(state.get("phase") or "unknown"))
