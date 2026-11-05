"""Sanitized, read-only Security Research Command Center export."""
from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from . import core
from .collaboration import digest, validate, validate_ack, validate_evidence, validate_review


SCHEMA_NAME = "bb-hunter.security-research-analytics.v1"
METRICS_SCHEMA_NAME = "bb-hunter.security-research-metrics.v1"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _timestamp(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.strip().replace("Z", "+00:00")
    try:
        datetime.fromisoformat(normalized)
    except ValueError:
        return None
    return value.strip()


def _source(root: Path, path: Path, ident: str) -> dict:
    return {"id": ident, "path": path.relative_to(root).as_posix(), "sha256": _sha(path)}


def _record(*, root: Path, path: Path, ident: str, record_type: str, timestamp: str,
            producer: str, refs: list[str], verification: str,
            identity_kind: str | None = None, **attributes: Any) -> dict:
    allowed = {
        "platform", "target", "status", "kind", "version", "model", "decision_source",
        "action", "outcome", "consumer", "approved", "requests", "input_tokens",
        "output_tokens", "runtime_seconds", "integrity_valid", "vendor_accepted",
        "validated_roots", "missed_roots", "false_confirmations", "decisive_experiments",
        "invalid_experiments", "provider_failures", "runtime_interruptions",
        "cleanup_complete", "benchmark", "fixture",
    }
    safe = {key: attributes.get(key) for key in allowed if key in attributes}
    identity = f"{identity_kind}:{ident}" if identity_kind else ident
    return {
        "record_id": f"{record_type}:{identity}", "record_type": record_type,
        "timestamp": timestamp, "source": _source(root, path, ident),
        "provenance": {"producer": producer, "refs": sorted(set(refs))},
        "verification_status": verification, "attributes": safe,
    }


def _finding_verification(row: dict) -> str:
    status = str(row.get("status") or "").casefold()
    validation = str(row.get("validation_status") or "").casefold()
    if status == "confirmed":
        return "canonical_confirmed"
    if "independently" in validation or status in {"validated_candidate", "validated"}:
        return "independently_validated"
    if status in {"disproved", "rejected"}:
        return "disproved"
    return "unverified"


def build_export(root: Path) -> dict[str, Any]:
    root = root.resolve()
    records: list[dict] = []
    omissions: list[dict] = []

    def omit(path: Path, reason: str) -> None:
        omissions.append({"source_id": path.relative_to(root).as_posix(), "reason": reason})

    # CTF outcomes: only structured, timestamped, explicitly verified records.
    for path in sorted((root / "ctf").rglob("*.json")) if (root / "ctf").is_dir() else []:
        try:
            row = core.read_json(path)
        except (ValueError, OSError):
            omit(path, "invalid_record")
            continue
        status = str(row.get("status") or row.get("outcome") or "").casefold()
        if status not in {"verified", "passed", "solved"}:
            continue
        timestamp = _timestamp(row.get("verified_utc") or row.get("utc") or row.get("created_utc"))
        if not timestamp:
            omit(path, "missing_timestamp")
            continue
        ident = str(row.get("id") or path.stem)
        records.append(_record(root=root, path=path, ident=ident, record_type="ctf_outcome",
                               timestamp=timestamp, producer="bb-hunter", refs=[],
                               verification="independently_validated", status=status, kind="ctf"))

    # Finding lifecycle: intentionally excludes titles, claims, evidence bodies and exploit detail.
    for path in sorted((root / "platforms").glob("*/*/research/hypotheses/*.json")):
        row = core.read_json(path)
        timestamp = _timestamp(row.get("updated_utc") or row.get("created_utc") or row.get("utc"))
        if not timestamp:
            omit(path, "missing_timestamp")
            continue
        ident = f"{row.get('platform', path.parts[-5])}/{row.get('target', path.parts[-4])}/{row.get('id', path.stem)}"
        records.append(_record(
            root=root, path=path, ident=ident, record_type="finding_lifecycle",
            timestamp=timestamp, producer="bb-hunter", refs=[],
            verification=_finding_verification(row), platform=row.get("platform"),
            target=row.get("target"), status=row.get("status"), kind="hypothesis",
            vendor_accepted=None,
        ))
    for path in sorted((root / "platforms").glob("*/*/research/findings/*.json")):
        row = core.read_json(path)
        timestamp = _timestamp(row.get("utc") or row.get("updated_utc") or row.get("created_utc"))
        if not timestamp:
            omit(path, "missing_timestamp")
            continue
        ident = f"{row.get('platform', path.parts[-5])}/{row.get('target', path.parts[-4])}/{row.get('id', path.stem)}"
        refs = [str(row["hypothesis_id"])] if row.get("hypothesis_id") else []
        records.append(_record(
            root=root, path=path, ident=ident, record_type="finding_lifecycle",
            timestamp=timestamp, producer="bb-hunter", refs=refs,
            verification="canonical_confirmed" if row.get("status") == "confirmed" else "unverified",
            platform=row.get("platform"), target=row.get("target"), status=row.get("status"),
            kind="finding", vendor_accepted=None,
        ))

    collaboration = root / "collaboration"
    kind_dirs = {"RC": "inbox/candidates", "FB": "outbox/feedback", "RQ": "outbox/requests"}
    for kind, directory in kind_dirs.items():
        for path in sorted((collaboration / directory).glob("*.json")):
            try:
                row = validate(core.read_json(path))
            except ValueError:
                omit(path, "invalid_record")
                continue
            timestamp = _timestamp(row.get("created_utc"))
            if not timestamp:
                omit(path, "missing_timestamp")
                continue
            reviewed = False
            if kind == "RC":
                review_path = collaboration / "reviews" / f"{row['id']}.v{row['version']}.json"
                if review_path.is_file():
                    review = validate_review(core.read_json(review_path))
                    reviewed = review.get("approved") is True and review.get("sha256") == digest(row)
            verification = ("reviewed" if reviewed else
                            "independently_validated" if kind == "FB" and row.get("outcome") == "VALIDATED"
                            else "inconclusive" if kind == "FB" else "unverified")
            records.append(_record(
                root=root, path=path, ident=f"{row['id']}@{row['version']}",
                record_type="research_partner", timestamp=timestamp,
                identity_kind=kind,
                producer="xixi" if kind == "RC" else "bb-hunter",
                refs=[f"{ref['id']}@{ref['version']}" for ref in row.get("links", []) + row.get("rc_refs", [])],
                verification=verification, kind=kind, version=row["version"],
                outcome=row.get("outcome"), status="reviewed" if reviewed else None,
            ))

    for path in sorted((collaboration / "reviews").glob("*.json")):
        try:
            row = validate_review(core.read_json(path))
        except ValueError:
            omit(path, "invalid_record")
            continue
        timestamp = _timestamp(row.get("utc"))
        if not timestamp:
            omit(path, "missing_timestamp")
            continue
        records.append(_record(
            root=root, path=path, ident=f"{row['id']}@{row['version']}",
            record_type="research_partner", timestamp=timestamp,
            identity_kind="REVIEW",
            producer="independent-reviewer", refs=[f"{row['id']}@{row['version']}"],
            verification="reviewed" if row["approved"] else "unverified",
            kind="REVIEW", version=row["version"], approved=row["approved"],
            integrity_valid=True,
        ))

    for path in sorted((collaboration / "acknowledgments/xixi").glob("*.json")):
        try:
            row = validate_ack(core.read_json(path))
            source_kind = row["id"].split("-", 1)[0]
            source = collaboration / kind_dirs[source_kind] / f"{row['id']}.v{row['version']}.json"
            bound = source.is_file() and digest(validate(core.read_json(source))) == row["sha256"]
        except (ValueError, KeyError):
            omit(path, "invalid_record")
            continue
        timestamp = _timestamp(row.get("consumed_utc"))
        if not timestamp:
            omit(path, "missing_timestamp")
            continue
        records.append(_record(
            root=root, path=path, ident=f"ACK:{row['id']}@{row['version']}",
            record_type="research_partner", timestamp=timestamp, producer="xixi",
            identity_kind="ACK",
            refs=[f"{row['id']}@{row['version']}"],
            verification="acknowledged" if bound else "unverified", kind="ACK",
            version=row["version"], consumer=row["consumer"], integrity_valid=bound,
        ))

    adoption_rows = []
    for path in sorted((collaboration / "evidence").glob("*.json")):
        try:
            row = validate_evidence(core.read_json(path))
        except ValueError:
            omit(path, "invalid_record")
            continue
        timestamp = _timestamp(row.get("created_utc"))
        if not timestamp:
            omit(path, "missing_timestamp")
            continue
        model = row.get("model") or {}
        tokens = model.get("tokens") or {}
        records.append(_record(
            root=root, path=path, ident=f"{row['id']}@{row['version']}:integrity",
            record_type="evidence_integrity", timestamp=timestamp, producer="bb-hunter",
            refs=[], verification="integrity_verified", kind="EVIDENCE",
            version=row["version"], integrity_valid=True,
        ))
        if model:
            records.append(_record(
                root=root, path=path, ident=f"{row['id']}@{row['version']}:model",
                record_type="model_run", timestamp=timestamp, producer="bb-hunter", refs=[],
                verification="integrity_verified", model=model.get("identifier"),
                requests=row["summary"].get("http_requests"),
                input_tokens=tokens.get("input_tokens"), output_tokens=tokens.get("output_tokens"),
                runtime_seconds=None, status=row["summary"].get("partnership_outcome"),
            ))
        collaboration_row = row.get("collaboration")
        if collaboration_row:
            adoption_rows.append(collaboration_row)
            records.append(_record(
                root=root, path=path,
                ident=f"{row['id']}@{row['version']}:{collaboration_row['decision_id']}",
                record_type="model_adoption", timestamp=timestamp, producer="bb-hunter",
                refs=[f"{collaboration_row['rc']['id']}@{collaboration_row['rc']['version']}"],
                verification="integrity_verified", model=model.get("identifier"),
                decision_source=collaboration_row.get("decision_source"),
                action=collaboration_row.get("action"), status=collaboration_row.get("terminal_status"),
                integrity_valid=True,
            ))

    # Advisory reviews are exported only when structured and timestamped.
    for path in sorted((root / "platforms").glob("*/*/research/reviews/*deepseek*.json")):
        row = core.read_json(path)
        timestamp = _timestamp(row.get("created_utc") or row.get("reviewed_utc") or row.get("utc"))
        if not timestamp:
            omit(path, "missing_timestamp")
            continue
        ident = str(row.get("id") or path.stem)
        records.append(_record(
            root=root, path=path, ident=ident, record_type="deepseek_review",
            timestamp=timestamp, producer="deepseek", refs=[], verification="advisory",
            platform=row.get("platform"), target=row.get("target"), status=row.get("status"),
            model=row.get("model") or "DeepSeek",
        ))

    benchmark_path = root / "artifacts/research-partner-value-phase4.summary.json"
    benchmark = core.read_json(benchmark_path, {}) if benchmark_path.is_file() else {}
    benchmark_metrics = benchmark.get("metrics") or {}
    benchmark_timestamp = _timestamp(benchmark.get("generated_utc"))
    if benchmark_timestamp:
        for arm in benchmark.get("arms") or []:
            arm_name = str(arm.get("arm") or "")
            records.append(_record(
                root=root, path=benchmark_path, ident=f"phase4:{arm_name}:model",
                record_type="model_run", timestamp=benchmark_timestamp, producer="bb-hunter",
                refs=[], verification="integrity_verified",
                model=(benchmark.get("provenance") or {}).get("model"),
                requests=arm.get("requests"), input_tokens=arm.get("input_tokens"),
                output_tokens=arm.get("output_tokens"), runtime_seconds=arm.get("runtime_seconds"),
                status="interrupted" if arm.get("runtime_interruptions") else "completed",
            ))
            if arm.get("rc_version") is not None:
                action = "USE" if arm.get("adopted") is True else "SKIP"
                adoption_rows.append({"action": action})
                records.append(_record(
                    root=root, path=benchmark_path, ident=f"phase4:{arm_name}:adoption",
                    record_type="model_adoption", timestamp=benchmark_timestamp,
                    producer="bb-hunter", refs=[f"RC-XIXI-20261105-IDENTITY-STATE-01@{arm['rc_version']}"],
                    verification="integrity_verified", model=(benchmark.get("provenance") or {}).get("model"),
                    decision_source="model", action=action,
                    status="USED" if action == "USE" else "SKIPPED", integrity_valid=True,
                ))
    phase5_path = root / "artifacts/research-intelligence-phase5.summary.json"
    phase5 = core.read_json(phase5_path, {}) if phase5_path.is_file() else {}
    phase5_timestamp = _timestamp(phase5.get("generated_utc"))
    if phase5_timestamp:
        for arm in phase5.get("arms") or []:
            records.append(_record(
                root=root, path=phase5_path, ident=f"phase5:{arm['arm']}:aggregate",
                record_type="model_run", timestamp=phase5_timestamp, producer="bb-hunter",
                refs=[], verification="integrity_verified", model=phase5.get("model"),
                benchmark="research-intelligence-phase5.2", fixture="four-withheld-localhost",
                requests=arm.get("requests"), input_tokens=arm.get("input_tokens"),
                output_tokens=arm.get("output_tokens"), runtime_seconds=arm.get("runtime_seconds"),
                status="completed", validated_roots=arm.get("validated_roots"),
                missed_roots=arm.get("missed_roots"), false_confirmations=arm.get("false_confirmations"),
                decisive_experiments=arm.get("decisive_experiments"),
                invalid_experiments=arm.get("invalid_experiments"),
                provider_failures=arm.get("provider_failures"),
                runtime_interruptions=arm.get("runtime_interruptions"),
                cleanup_complete=arm.get("cleanup_complete"),
            ))
    record_types = ("ctf_outcome", "finding_lifecycle", "research_partner", "model_adoption",
                    "model_review", "deepseek_review", "model_run", "evidence_integrity",
                    "vendor_acceptance")
    counts = Counter({name: 0 for name in record_types})
    counts.update(row["record_type"] for row in records)
    vendor_rows = [row for row in records if row["record_type"] == "vendor_acceptance"]
    metrics = {
        "adoption_rate": (sum(row.get("action") == "USE" for row in adoption_rows) / len(adoption_rows)
                          if adoption_rows else None),
        "useful_experiment_rate": benchmark_metrics.get("useful_experiment_rate"),
        "independent_validation_rate": benchmark_metrics.get("independent_validation_rate"),
        "false_confirmation_rate": benchmark_metrics.get("false_confirmation_rate"),
        "actual_vendor_acceptance_rate": (
            sum(row["attributes"].get("vendor_accepted") is True for row in vendor_rows) / len(vendor_rows)
            if vendor_rows else None
        ),
        "record_counts": dict(sorted(counts.items())),
    }
    metrics_contract = _metric_contract(records, benchmark, metrics)
    result = {
        "schema": SCHEMA_NAME, "generated_utc": core.utc_now(),
        "source_commit": _git_commit(root),
        "records": sorted(records, key=lambda row: (row["timestamp"], row["record_id"])),
        "metrics": metrics, "metric_contract": metrics_contract, "omissions": omissions,
    }
    validate_export(result, root / "contracts/security-research-analytics.v1.schema.json")
    return result


def _metric_contract(records: list[dict], benchmark: dict, legacy: dict) -> dict:
    """Source-bound operands while retaining v1 scalar metrics for compatibility."""
    adoptions = [row for row in records if row["record_type"] == "model_adoption"]
    frozen = [row for row in adoptions
              if row["source"]["path"] == "artifacts/research-partner-value-phase4.summary.json"]
    arms = list(benchmark.get("arms") or [])
    benchmark_records = [row["record_id"] for row in records
                         if row["source"]["path"] == "artifacts/research-partner-value-phase4.summary.json"]
    timestamps = sorted(row["timestamp"] for row in records)
    period = {"from": timestamps[0] if timestamps else None,
              "to": timestamps[-1] if timestamps else None}
    benchmark_time = _timestamp(benchmark.get("generated_utc"))

    def metric(key: str, *, value: float | int | None, numerator: int | None,
               denominator: int | None, cohort: str, definition: str,
               refs: list[str], unavailable: str | None = None,
               unit: str = "rate",
               observation_period: dict | None = None) -> dict:
        return {"key": key, "unit": unit, "value": value, "numerator": numerator,
                "denominator": denominator, "cohort": cohort,
                "observation_period": observation_period or period,
                "definition": definition, "source_record_references": sorted(set(refs)),
                "unavailable_reason": unavailable}

    benchmark_period = {"from": benchmark_time, "to": benchmark_time}
    root_total = len(arms)
    validated = sum(int(row.get("independently_validated_roots") or 0) for row in arms)
    missed = sum(int(row.get("missed_roots") or 0) for row in arms)
    false = sum(int(row.get("false_confirmations") or 0) for row in arms)
    interruptions = sum(int(row.get("runtime_interruptions") or 0) for row in arms)
    provider_failures = sum(int(row.get("provider_failures") or 0) for row in arms)
    total_tokens = sum(int(row.get("input_tokens") or 0) + int(row.get("output_tokens") or 0)
                       for row in arms)
    return {
        "schema": METRICS_SCHEMA_NAME,
        "compatibility": {
            "legacy_scalar_metrics_retained": True,
            "record_identity": "record_id adds a stable kind discriminator; source.id is unchanged",
        },
        "metrics": [
            metric("rc_adoption_all", value=legacy["adoption_rate"],
                   numerator=sum(row["attributes"].get("action") == "USE" for row in adoptions),
                   denominator=len(adoptions), cohort="all exported model adoption decisions",
                   definition="USE decisions divided by all source-linked adoption decisions.",
                   refs=[row["record_id"] for row in adoptions]),
            metric("rc_adoption_frozen_phase4", value=(sum(row["attributes"].get("action") == "USE" for row in frozen) / len(frozen) if frozen else None),
                   numerator=sum(row["attributes"].get("action") == "USE" for row in frozen),
                   denominator=len(frozen), cohort="Phase 4 RC arms B and C",
                   definition="USE decisions divided by frozen arms that received RC context.",
                   refs=[row["record_id"] for row in frozen], observation_period=benchmark_period),
            metric("useful_experiment_candidates", value=None, numerator=None, denominator=None,
                   cohort="Phase 4 frozen arms", definition="Predeclared useful experiment candidates divided by an explicitly exported eligible experiment cohort.",
                   refs=benchmark_records, unavailable="legacy Phase 4 summary reports a rate but does not export its operands", observation_period=benchmark_period),
            metric("independently_validated_root_causes", value=validated, numerator=validated, denominator=root_total,
                   cohort="Phase 4 frozen arm-root opportunities", definition="Independently reproduced root causes over ground-truth root opportunities.",
                   refs=benchmark_records, unit="count", observation_period=benchmark_period),
            metric("false_confirmations", value=false, numerator=false, denominator=root_total,
                   cohort="Phase 4 frozen arms", definition="Claims scored confirmed without a ground-truth root.", refs=benchmark_records, unit="count", observation_period=benchmark_period),
            metric("missed_root_causes", value=missed, numerator=missed, denominator=root_total,
                   cohort="Phase 4 frozen arm-root opportunities", definition="Ground-truth roots not independently validated by the arm.", refs=benchmark_records, unit="count", observation_period=benchmark_period),
            metric("vendor_acceptance", value=None, numerator=None, denominator=None,
                   cohort="explicit vendor outcome records", definition="Vendor-accepted outcomes over authoritative vendor outcomes.", refs=[], unavailable="no vendor outcome records"),
            metric("token_efficiency", value=None, numerator=total_tokens, denominator=validated,
                   cohort="Phase 4 frozen arms", definition="Input plus output tokens per independently validated root cause.", refs=benchmark_records,
                   unavailable="no independently validated root cause; division by zero is not reported", unit="tokens_per_root", observation_period=benchmark_period),
            metric("runtime_interruption", value=(interruptions / len(arms) if arms else None), numerator=interruptions, denominator=len(arms),
                   cohort="Phase 4 frozen arms", definition="Arms with runtime interruptions divided by executed arms.", refs=benchmark_records, observation_period=benchmark_period),
            metric("provider_failure", value=(provider_failures / len(arms) if arms else None), numerator=provider_failures, denominator=len(arms),
                   cohort="Phase 4 frozen arms", definition="Recorded provider failures divided by executed arms.", refs=benchmark_records, observation_period=benchmark_period),
        ],
    }


def _git_commit(root: Path) -> str | None:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def validate_export(payload: dict, schema_path: Path) -> None:
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError as exc:
        raise RuntimeError("Install requirements-collaboration.txt") from exc
    schema = core.read_json(schema_path)
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(payload),
                    key=lambda error: str(error.path))
    if errors:
        raise ValueError("; ".join(f"{list(error.path)}: {error.message}" for error in errors[:10]))
    record_ids = [row["record_id"] for row in payload["records"]]
    if len(record_ids) != len(set(record_ids)):
        raise ValueError("Analytics record_id values must be globally unique")


def write_export(root: Path, output: Path) -> dict:
    payload = build_export(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return payload
