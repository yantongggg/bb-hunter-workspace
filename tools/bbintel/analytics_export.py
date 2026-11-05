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
            producer: str, refs: list[str], verification: str, **attributes: Any) -> dict:
    allowed = {
        "platform", "target", "status", "kind", "version", "model", "decision_source",
        "action", "outcome", "consumer", "approved", "requests", "input_tokens",
        "output_tokens", "runtime_seconds", "integrity_valid", "vendor_accepted",
    }
    safe = {key: attributes.get(key) for key in allowed if key in attributes}
    return {
        "record_id": f"{record_type}:{ident}", "record_type": record_type,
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
    result = {
        "schema": SCHEMA_NAME, "generated_utc": core.utc_now(),
        "source_commit": _git_commit(root),
        "records": sorted(records, key=lambda row: (row["timestamp"], row["record_id"])),
        "metrics": metrics, "omissions": omissions,
    }
    validate_export(result, root / "contracts/security-research-analytics.v1.schema.json")
    return result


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


def write_export(root: Path, output: Path) -> dict:
    payload = build_export(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return payload
