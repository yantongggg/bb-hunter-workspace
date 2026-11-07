#!/usr/bin/env python3
"""Bounded independent BB Hunter lane for the shared CTF workspace.

This is a deterministic first implementation of the project CTF Solver skill.
It preserves a private run and result contract, and does not use the bug-bounty
Finding path for CTF candidates.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import io
import json
import pathlib
import re
import sys
import time
import zipfile
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bbintel.binary_research import inspect_elf

REQUEST_SCHEMA = "satoki2.ctf-lane-request.v1"
RESULT_SCHEMA = "satoki2.ctf-lane-result.v1"
FLAG = re.compile(rb"(?i)(?:flag|ctf)\{[\x20-\x7e]{1,200}\}")
MAX_BYTES = 64 * 1024 * 1024
MAX_MEMBER = 16 * 1024 * 1024
MAX_MEMBERS = 128
MAX_RATIO = 100
MAX_TOTAL = 128 * 1024 * 1024


def _write(path: pathlib.Path, value: object) -> None:
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
    path.chmod(0o600)


def _classify(data: bytes) -> str:
    signatures = ((b"\x7fELF", "elf"), (b"MZ", "pe"),
                  (b"PK\x03\x04", "zip"), (b"\x89PNG\r\n\x1a\n", "png"),
                  (b"%PDF-", "pdf"), (b"\xd4\xc3\xb2\xa1", "pcap"),
                  (b"\x0a\x0d\x0d\x0a", "pcapng"))
    return next((name for magic, name in signatures if data.startswith(magic)), "unknown")


def _decode(source: bytes, label: str, depth: int = 0,
            budget: dict[str, int] | None = None) -> list[tuple[str, bytes]]:
    budget = {"bytes": 0, "members": 0} if budget is None else budget
    if depth > 3 or len(source) > MAX_BYTES:
        return []
    budget["bytes"] += len(source)
    budget["members"] += 1
    if budget["bytes"] > MAX_TOTAL or budget["members"] > MAX_MEMBERS:
        raise ValueError("artifact_budget_limit")
    children = [(label, source)]
    if source.startswith(b"PK\x03\x04"):
        tail = source[-65557:]
        marker = tail.rfind(b"PK\x05\x06")
        if marker < 0 or len(tail) - marker < 22:
            raise ValueError("invalid_zip")
        record = tail[marker:]
        if (len(record) != 22 + int.from_bytes(record[20:22], "little") or
                int.from_bytes(record[10:12], "little") > MAX_MEMBERS - budget["members"] or
                int.from_bytes(record[12:16], "little") > 2 * 1024 * 1024):
            raise ValueError("archive_member_limit")
        try:
            with zipfile.ZipFile(io.BytesIO(source)) as archive:
                members = archive.infolist()
                if len(members) > MAX_MEMBERS:
                    raise ValueError("archive_member_limit")
                for info in members:
                    pure = pathlib.PurePosixPath(info.filename.replace("\\", "/"))
                    if pure.is_absolute() or ".." in pure.parts or info.is_dir():
                        if info.is_dir():
                            continue
                        raise ValueError("unsafe_archive_path")
                    if (info.file_size > MAX_MEMBER or info.file_size and
                            info.file_size / max(1, info.compress_size) > MAX_RATIO):
                        raise ValueError("archive_extraction_limit")
                    with archive.open(info) as stream:
                        data = stream.read(MAX_MEMBER + 1)
                    if len(data) != info.file_size:
                        raise ValueError("archive_member_size_mismatch")
                    children.extend(_decode(data, label + "!/" + pure.as_posix(), depth + 1, budget))
        except zipfile.BadZipFile as exc:
            raise ValueError("invalid_zip") from exc
    compact = re.sub(rb"\s", b"", source)
    if (8 <= len(compact) <= MAX_MEMBER and len(compact) % 4 == 0 and
            re.fullmatch(rb"[A-Za-z0-9+/]+={0,2}", compact)):
        try:
            decoded = base64.b64decode(compact, validate=True)
        except binascii.Error:
            decoded = b""
        if decoded:
            children.extend(_decode(decoded, label + ":base64", depth + 1, budget))
    return children


def solve(request: dict, output: pathlib.Path) -> dict:
    started = time.monotonic()
    references = request.get("attachment_references") or []
    source = pathlib.Path(references[0] if references else request["statement_reference"]).resolve(strict=True)
    data = source.read_bytes()
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("source_size_limit")
    digest = hashlib.sha256(data).hexdigest()
    if not request.get("source_artifact_hashes") or digest != request["source_artifact_hashes"][0]:
        raise ValueError("source_artifact_hash_mismatch")
    kind = _classify(data)
    evidence = {"classification": kind, "source_sha256": digest, "derivations": []}
    candidates = []
    for label, child in _decode(data, "operator_supplied"):
        child_hash = hashlib.sha256(child).hexdigest()
        evidence["derivations"].append({"label": label, "sha256": child_hash, "size": len(child)})
        for match in FLAG.finditer(child):
            value = match.group(0)
            candidate_hash = hashlib.sha256(value).hexdigest()
            destination = output / ("candidate-" + candidate_hash)
            destination.write_bytes(value + b"\n")
            destination.chmod(0o600)
            candidates.append({"candidate_sha256": candidate_hash, "source_sha256": child_hash,
                               "exact_derivation": label + ":exact_pattern",
                               "private_reference": str(destination)})
    if kind == "elf":
        evidence["elf"] = inspect_elf(source)
    evidence_path = output / "evidence.json"
    _write(evidence_path, evidence)
    candidate_path = output / "candidates.json"
    _write(candidate_path, {"candidates": candidates})
    writeup = output / "writeup.md"
    writeup.write_text("# Private BB Hunter CTF lane\n\n"
                       f"Observed `{kind}` at `{digest}`.\n\n"
                       f"Candidate count: {len(candidates)}. Platform acceptance was not attempted.\n")
    writeup.chmod(0o600)
    hypotheses = [{"claim": "candidate recovered by " + item["exact_derivation"],
                   "supporting_evidence": [item["source_sha256"]],
                   "status": "verified_derivation"} for item in candidates]
    if not hypotheses:
        hypotheses = [{"claim": "artifact classified as " + kind,
                       "supporting_evidence": [str(evidence_path)], "status": "observed"}]
    return {"schema": RESULT_SCHEMA,
            "recorded_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "challenge_id": request["challenge_id"],
            "run_id": request["run_id"], "lane": "bb-hunter", "source_artifact_hash": digest,
            "solver_version": "bb-hunter-ctf-lane/1.0", "model_identifier": None,
            "hypotheses": hypotheses, "candidate_script_reference": None,
            "verification_status": "candidate_found" if candidates else "unverified",
            "remote_flag_observed": False, "platform_accepted": False, "tokens": 0,
            "runtime_seconds": round(time.monotonic() - started, 4),
            "failure_classification": None if candidates else "specialist_unavailable",
            "private_writeup_reference": str(writeup),
            "evidence_references": [str(evidence_path), str(candidate_path)]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    request = json.loads(pathlib.Path(args.request).read_text())
    if request.get("schema") != REQUEST_SCHEMA or request.get("lane") != "bb-hunter":
        parser.error("invalid BB Hunter lane request")
    output = pathlib.Path(args.output).resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    result = solve(request, output)
    _write(output / "result.json", result)
    return 0 if result["verification_status"] in {"candidate_found", "local_verified"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
