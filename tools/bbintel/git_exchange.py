"""Minimal Git transport for the canonical Research Partners exchange branch.

Git credentials stay in the operator's existing credential helper.  This module
never accepts, stores, or logs tokens and never writes to ``main``.
"""
from __future__ import annotations

import json
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

from . import core
from .collaboration import (KINDS, digest, validate, validate_ack,
                            validate_evidence, validate_review)


class GitExchangeError(RuntimeError):
    """Base class for classified exchange delivery failures."""


class RoleViolation(GitExchangeError):
    pass


class DeliveryConflict(GitExchangeError):
    pass


class SensitiveContent(GitExchangeError):
    pass


class EvidenceIntegrityError(GitExchangeError):
    pass


class DeliveryFailure(GitExchangeError):
    def __init__(self, classification: str, message: str):
        super().__init__(message)
        self.classification = classification


ROLE_KINDS = {
    "xixi": {"RC"},
    "bb-hunter": {"FB", "RQ"},
    "reviewer": set(),
}

_SENSITIVE_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)authorization\s*:\s*(?:bearer|basic)\s+\S+"),
    re.compile(r"(?i)cookie\s*:\s*\S+=\S+"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"(?i)https://[^\s/?#]+:[^\s@]+@"),
    re.compile(r"(?i)[?&](?:access_token|api[_-]?key|password|secret|token)=[^&#\s]+"),
)


def reject_sensitive_content(value: object) -> None:
    serialized = json.dumps(value, sort_keys=True, ensure_ascii=False)
    if any(pattern.search(serialized) for pattern in _SENSITIVE_PATTERNS):
        raise SensitiveContent("Collaboration record contains credential-like material")


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def _git(*args: str, cwd: Path | None = None) -> str:
    try:
        result = subprocess.run(
            ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
        )
    except FileNotFoundError as exc:
        raise DeliveryFailure("git_unavailable", "Git executable is unavailable") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "Git command failed").strip()
        raise DeliveryFailure("git_command_failed", detail[-1200:]) from exc
    return result.stdout.strip()


class GitExchangeTransport:
    """Publish immutable records and verify their exact remote bytes."""

    def __init__(self, *, remote: str, branch: str, role: str):
        if not remote.strip():
            raise ValueError("Exchange remote is required")
        if branch in {"main", "master"} or not branch.strip():
            raise ValueError("Exchange transport refuses the development/default branch")
        if role not in ROLE_KINDS:
            raise RoleViolation(f"Unknown exchange role: {role}")
        self.remote = remote
        self.branch = branch
        self.role = role

    @staticmethod
    def record_path(record: dict) -> Path:
        validate(record)
        return Path("collaboration") / KINDS[record["kind"]] / (
            f"{record['id']}.v{record['version']}.json"
        )

    def _authorize(self, record: dict) -> None:
        if record["kind"] not in ROLE_KINDS[self.role]:
            raise RoleViolation(
                f"Role {self.role} cannot publish {record['kind']} records"
            )
        if self.role == "xixi" and record.get("author") != "xixi":
            raise RoleViolation("xixi may publish only records attributed to xixi")

    def _clone(self, destination: Path) -> None:
        _git("clone", "--quiet", "--single-branch", "--branch", self.branch,
             self.remote, str(destination))
        _git("config", "user.name", f"Research Partners ({self.role})", cwd=destination)
        _git("config", "user.email", f"{self.role}@research-partners.invalid", cwd=destination)

    def _push_with_retry(self, checkout: Path, attempts: int = 12) -> None:
        """Retry additive races by rebasing; never force-push or overwrite."""
        last_error = None
        for _ in range(attempts):
            try:
                _git("push", "origin", f"HEAD:{self.branch}", cwd=checkout)
                return
            except DeliveryFailure as exc:
                last_error = exc
            _git("fetch", "--quiet", "origin", self.branch, cwd=checkout)
            try:
                _git("rebase", f"origin/{self.branch}", cwd=checkout)
            except DeliveryFailure as exc:
                try:
                    _git("rebase", "--abort", cwd=checkout)
                except DeliveryFailure:
                    pass
                raise DeliveryConflict("Concurrent exchange update conflicts with this immutable path") from exc
        raise DeliveryFailure(
            "concurrent_update_exhausted",
            "Exchange branch changed repeatedly; retry later without force-pushing",
        ) from last_error

    def publish_record(self, record: dict, *, evidence_exchange=None) -> dict:
        self._authorize(record)
        validate(record)
        reject_sensitive_content(record)
        if self.role == "bb-hunter":
            if evidence_exchange is None:
                raise EvidenceIntegrityError("BB Hunter output requires its local evidence exchange")
            try:
                local = evidence_exchange.get(record["id"], record["version"])
                if digest(local) != digest(record):
                    raise ValueError("Local exchange record differs")
                from .partnership import verify_feedback, verify_provenance
                if record["kind"] == "FB":
                    verify_feedback(evidence_exchange, record)
                else:
                    verify_provenance(evidence_exchange, record)
            except (FileNotFoundError, ValueError) as exc:
                raise EvidenceIntegrityError("Outgoing record failed local evidence verification") from exc
        path = self.record_path(record)
        expected = digest(record)
        with tempfile.TemporaryDirectory(prefix="bb-rp-publish-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            destination = checkout / path
            if destination.exists():
                existing = json.loads(destination.read_text())
                if digest(existing) != expected:
                    raise DeliveryConflict("ID + version already exists with different content")
                status = "already_delivered"
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(
                    json.dumps(record, indent=2, ensure_ascii=False) + "\n"
                )
                _git("add", path.as_posix(), cwd=checkout)
                _git("commit", "-m", f"exchange: publish {record['id']} v{record['version']}", cwd=checkout)
                self._push_with_retry(checkout)
                status = "delivered"
            _git("fetch", "--quiet", "origin", self.branch, cwd=checkout)
            raw = _git("show", f"origin/{self.branch}:{path.as_posix()}", cwd=checkout)
            read_back = validate(json.loads(raw))
            if digest(read_back) != expected:
                raise DeliveryFailure("read_back_mismatch", "Remote record differs after push")
            commit = _git("rev-parse", f"origin/{self.branch}", cwd=checkout)
        return {
            "status": status,
            "branch": self.branch,
            "commit": commit,
            "path": path.as_posix(),
            "sha256": expected,
            "record": {"id": record["id"], "version": record["version"]},
            "read_back_verified": True,
        }

    def publish_evidence(self, bundle: dict) -> dict:
        if self.role != "bb-hunter":
            raise RoleViolation("Only BB Hunter may publish sanitized evidence bundles")
        validate_evidence(bundle)
        reject_sensitive_content(bundle)
        path = Path("collaboration/evidence") / f"{bundle['id']}.v{bundle['version']}.json"
        payload = _json_bytes(bundle)
        expected = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory(prefix="bb-rp-evidence-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            destination = checkout / path
            if destination.exists():
                if hashlib.sha256(destination.read_bytes()).hexdigest() != expected:
                    raise DeliveryConflict("Evidence ID + version exists with different content")
                status = "already_delivered"
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(payload)
                _git("add", path.as_posix(), cwd=checkout)
                _git("commit", "-m", f"exchange: publish {bundle['id']} v{bundle['version']}", cwd=checkout)
                self._push_with_retry(checkout)
                status = "delivered"
            _git("fetch", "--quiet", "origin", self.branch, cwd=checkout)
            raw = _git("show", f"origin/{self.branch}:{path.as_posix()}", cwd=checkout)
            read_back = validate_evidence(json.loads(raw))
            if hashlib.sha256(_json_bytes(read_back)).hexdigest() != expected:
                raise DeliveryFailure("read_back_mismatch", "Remote evidence differs after push")
            commit = _git("rev-parse", f"origin/{self.branch}", cwd=checkout)
        return {"status": status, "branch": self.branch, "commit": commit,
                "path": path.as_posix(), "sha256": expected,
                "evidence": {"id": bundle["id"], "version": bundle["version"]},
                "read_back_verified": True}

    def read_record(self, ident: str, version: int) -> dict:
        kind = ident.split("-", 1)[0]
        if kind not in KINDS:
            raise ValueError("Unknown collaboration record ID")
        path = Path("collaboration") / KINDS[kind] / f"{ident}.v{version}.json"
        with tempfile.TemporaryDirectory(prefix="bb-rp-read-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            raw = _git("show", f"HEAD:{path.as_posix()}", cwd=checkout)
        record = validate(json.loads(raw))
        if record["id"] != ident or record["version"] != version:
            raise DeliveryFailure("read_back_mismatch", "Remote path identity mismatch")
        return record

    def publish_review(self, ident: str, version: int, *, approve: bool,
                       reviewer: str, reason: str) -> dict:
        if self.role != "reviewer":
            raise RoleViolation("Only the independent reviewer role may publish reviews")
        if not reviewer.strip() or not reason.strip() or reviewer.strip().lower() == "xixi":
            raise RoleViolation("Review identity must be independent from xixi")
        candidate_path = Path("collaboration/inbox/candidates") / f"{ident}.v{version}.json"
        review_path = Path("collaboration/reviews") / f"{ident}.v{version}.json"
        with tempfile.TemporaryDirectory(prefix="bb-rp-review-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            source = checkout / candidate_path
            if not source.is_file():
                raise DeliveryFailure("candidate_missing", "Candidate is not present on the exchange branch")
            candidate = validate(json.loads(source.read_text()))
            if candidate["id"] != ident or candidate["version"] != version:
                raise DeliveryFailure("candidate_mismatch", "Candidate path identity mismatch")
            if reviewer.strip().casefold() == str(candidate.get("author", "")).strip().casefold():
                raise RoleViolation("Candidate author cannot review its own candidate")
            row = {
                "schema": "research-partners-review.v1",
                "kind": "REVIEW",
                "id": ident,
                "version": version,
                "sha256": digest(candidate),
                "approved": bool(approve),
                "reviewer": reviewer.strip(),
                "reason": reason.strip(),
                "utc": core.utc_now(),
            }
            validate_review(row)
            reject_sensitive_content(row)
            destination = checkout / review_path
            if destination.exists():
                if digest(json.loads(destination.read_text())) != digest(row):
                    raise DeliveryConflict("Review already exists; publish a new candidate version")
                status = "already_delivered"
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(json.dumps(row, indent=2, ensure_ascii=False) + "\n")
                _git("add", review_path.as_posix(), cwd=checkout)
                _git("commit", "-m", f"exchange: review {ident} v{version}", cwd=checkout)
                self._push_with_retry(checkout)
                status = "delivered"
            _git("fetch", "--quiet", "origin", self.branch, cwd=checkout)
            read_back = validate_review(json.loads(_git(
                "show", f"origin/{self.branch}:{review_path.as_posix()}", cwd=checkout
            )))
            if digest(read_back) != digest(row):
                raise DeliveryFailure("read_back_mismatch", "Remote review differs after push")
            commit = _git("rev-parse", f"origin/{self.branch}", cwd=checkout)
        return {
            "status": status,
            "branch": self.branch,
            "commit": commit,
            "path": review_path.as_posix(),
            "record_sha256": row["sha256"],
            "read_back_verified": True,
        }

    def read_review(self, ident: str, version: int) -> dict:
        path = Path("collaboration/reviews") / f"{ident}.v{version}.json"
        with tempfile.TemporaryDirectory(prefix="bb-rp-review-read-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            raw = _git("show", f"HEAD:{path.as_posix()}", cwd=checkout)
        row = validate_review(json.loads(raw))
        if row["id"] != ident or row["version"] != version:
            raise DeliveryFailure("read_back_mismatch", "Remote review path identity mismatch")
        return row

    @classmethod
    def _import_remote_record(cls, checkout: Path, exchange, row: dict,
                              active: set | None = None,
                              done: set | None = None) -> None:
        """Import an immutable record and the evidence needed to verify its provenance."""
        active = set() if active is None else active
        done = set() if done is None else done
        key = (row["id"], row["version"])
        if key in done:
            return
        if key in active:
            raise EvidenceIntegrityError("Cyclic remote collaboration provenance")
        active.add(key)
        validate(row)
        reject_sensitive_content(row)
        if row["kind"] == "FB":
            cls._verify_remote_feedback(checkout, row)
            relative = Path(row["run"]["artifact"])
            source = (checkout / relative).resolve()
            destination = (exchange.root / relative).resolve()
            evidence_root = (exchange.base / "evidence").resolve()
            if not destination.is_relative_to(evidence_root):
                raise EvidenceIntegrityError("Feedback evidence destination escapes local exchange")
            payload = source.read_bytes()
            if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() != hashlib.sha256(payload).hexdigest():
                raise EvidenceIntegrityError("Local evidence ID + version collision")
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not destination.exists():
                destination.write_bytes(payload)
        for link in row.get("links", []) + row.get("rc_refs", []):
            kind = link["id"].split("-", 1)[0]
            path = checkout / "collaboration" / KINDS[kind] / (
                f"{link['id']}.v{link['version']}.json"
            )
            if not path.is_file() or path.is_symlink():
                raise EvidenceIntegrityError("Linked remote record is unavailable")
            linked = validate(json.loads(path.read_text()))
            cls._import_remote_record(checkout, exchange, linked, active, done)
        exchange.put(row)
        active.remove(key)
        done.add(key)

    def sync_candidates(self, exchange) -> dict:
        """Import only approved, hash-bound RCs into BB Hunter's local exchange."""
        if self.role != "bb-hunter":
            raise RoleViolation("Only BB Hunter may sync candidates into research state")
        accepted = []
        rejected = []
        with tempfile.TemporaryDirectory(prefix="bb-rp-sync-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            inbox = checkout / "collaboration/inbox/candidates"
            paths = sorted(inbox.glob("*.json")) if inbox.is_dir() else []
            for path in paths:
                reference = {"path": path.relative_to(checkout).as_posix()}
                try:
                    if path.is_symlink():
                        raise ValueError("Candidate symlinks are not accepted")
                    record = validate(json.loads(path.read_text()))
                    reject_sensitive_content(record)
                    expected_path = checkout / self.record_path(record)
                    if path.resolve() != expected_path.resolve():
                        raise ValueError("Candidate is stored at a non-canonical path")
                except (ValueError, json.JSONDecodeError, SensitiveContent) as exc:
                    rejected.append({**reference, "classification": "invalid_candidate",
                                     "reason": type(exc).__name__})
                    continue
                review_path = checkout / "collaboration/reviews" / (
                    f"{record['id']}.v{record['version']}.json"
                )
                if not review_path.is_file() or review_path.is_symlink():
                    rejected.append({"id": record["id"], "version": record["version"],
                                     "classification": "review_missing"})
                    continue
                try:
                    review = validate_review(json.loads(review_path.read_text()))
                except (ValueError, json.JSONDecodeError):
                    rejected.append({"id": record["id"], "version": record["version"],
                                     "classification": "review_invalid"})
                    continue
                if review["id"] != record["id"] or review["version"] != record["version"]:
                    classification = "review_identity_mismatch"
                elif review["sha256"] != digest(record):
                    classification = "review_hash_mismatch"
                elif review["reviewer"].strip().casefold() == record["author"].strip().casefold():
                    classification = "self_review"
                elif review["approved"] is not True:
                    classification = "review_rejected"
                else:
                    classification = ""
                if classification:
                    rejected.append({"id": record["id"], "version": record["version"],
                                     "classification": classification})
                    continue
                try:
                    self._verify_remote_provenance(checkout, record)
                    imported = set()
                    for link in record.get("links", []) + record.get("rc_refs", []):
                        kind = link["id"].split("-", 1)[0]
                        path = checkout / "collaboration" / KINDS[kind] / (
                            f"{link['id']}.v{link['version']}.json"
                        )
                        linked = validate(json.loads(path.read_text()))
                        self._import_remote_record(checkout, exchange, linked, done=imported)
                    exchange.put(record)
                except (EvidenceIntegrityError, ValueError, json.JSONDecodeError) as exc:
                    rejected.append({"id": record["id"], "version": record["version"],
                                     "classification": "provenance_invalid",
                                     "reason": type(exc).__name__})
                    continue
                with exchange.locked():
                    core.write_json(
                        exchange.base / "reviews" / f"{record['id']}.v{record['version']}.json",
                        review,
                    )
                accepted.append({"id": record["id"], "version": record["version"]})
            commit = _git("rev-parse", "HEAD", cwd=checkout)
        return {"accepted": accepted, "rejected": rejected, "branch": self.branch,
                "commit": commit}

    def fetch_outbox(self) -> dict:
        if self.role != "xixi":
            raise RoleViolation("Only xixi may consume the collaboration outbox")
        rows = []
        rejected = []
        with tempfile.TemporaryDirectory(prefix="bb-rp-outbox-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            for kind in ("FB", "RQ"):
                base = checkout / "collaboration" / KINDS[kind]
                for path in sorted(base.glob("*.json")) if base.is_dir() else []:
                    if path.is_symlink():
                        raise DeliveryFailure("invalid_outbox", "Outbox symlinks are not accepted")
                    row = validate(json.loads(path.read_text()))
                    reject_sensitive_content(row)
                    if row["kind"] != kind or path.resolve() != (checkout / self.record_path(row)).resolve():
                        raise DeliveryFailure("invalid_outbox", "Outbox record uses a non-canonical path")
                    try:
                        self._verify_remote_provenance(checkout, row)
                    except EvidenceIntegrityError:
                        rejected.append({"id": row["id"], "version": row["version"],
                                         "classification": "evidence_unavailable"})
                        continue
                    rows.append(row)
            commit = _git("rev-parse", "HEAD", cwd=checkout)
        return {"records": sorted(rows, key=lambda row: (row["kind"], row["id"], row["version"])),
                "rejected": rejected, "branch": self.branch, "commit": commit}

    @staticmethod
    def _verify_remote_feedback(checkout: Path, row: dict) -> None:
        relative = Path(row["run"]["artifact"])
        artifact = (checkout / relative).resolve()
        evidence_root = (checkout / "collaboration/evidence").resolve()
        if (not artifact.is_file() or artifact.is_symlink() or
                not artifact.is_relative_to(evidence_root)):
            raise EvidenceIntegrityError("Feedback evidence is unavailable on the exchange branch")
        bundle = validate_evidence(json.loads(artifact.read_text()))
        reject_sensitive_content(bundle)
        if hashlib.sha256(artifact.read_bytes()).hexdigest() != row["run"]["sha256"]:
            raise EvidenceIntegrityError("Feedback evidence hash differs on the exchange branch")

    @classmethod
    def _verify_remote_provenance(cls, checkout: Path, row: dict,
                                  active: set | None = None) -> None:
        active = set() if active is None else active
        key = (row["id"], row["version"])
        if key in active:
            raise EvidenceIntegrityError("Cyclic remote collaboration provenance")
        active.add(key)
        if row["kind"] == "FB":
            cls._verify_remote_feedback(checkout, row)
        for link in row.get("links", []) + row.get("rc_refs", []):
            kind = link["id"].split("-", 1)[0]
            if kind not in KINDS:
                raise EvidenceIntegrityError("Unknown linked record kind")
            path = checkout / "collaboration" / KINDS[kind] / f"{link['id']}.v{link['version']}.json"
            if not path.is_file() or path.is_symlink():
                raise EvidenceIntegrityError("Linked remote record is unavailable")
            linked = validate(json.loads(path.read_text()))
            cls._verify_remote_provenance(checkout, linked, active)
        active.remove(key)

    def acknowledge(self, ident: str, version: int) -> dict:
        if self.role != "xixi":
            raise RoleViolation("Only xixi may acknowledge consumed outbox records")
        kind = ident.split("-", 1)[0]
        if kind not in {"FB", "RQ"}:
            raise ValueError("Only FB or RQ records can be acknowledged")
        record_path = Path("collaboration") / KINDS[kind] / f"{ident}.v{version}.json"
        ack_path = Path("collaboration/acknowledgments/xixi") / f"{ident}.v{version}.json"
        with tempfile.TemporaryDirectory(prefix="bb-rp-ack-") as tmp:
            checkout = Path(tmp) / "repo"
            self._clone(checkout)
            source = checkout / record_path
            if not source.is_file():
                raise DeliveryFailure("outbox_missing", "Outbox record is absent")
            record = validate(json.loads(source.read_text()))
            if record["id"] != ident or record["version"] != version:
                raise DeliveryFailure("outbox_mismatch", "Outbox record path identity mismatch")
            reject_sensitive_content(record)
            self._verify_remote_provenance(checkout, record)
            expected = digest(record)
            destination = checkout / ack_path
            if destination.exists():
                row = validate_ack(json.loads(destination.read_text()))
                if row["sha256"] != expected:
                    raise DeliveryConflict("Acknowledgment is bound to different record content")
                status = "already_delivered"
            else:
                row = validate_ack({
                    "schema": "research-partners-ack.v1",
                    "kind": "ACK",
                    "consumer": "xixi",
                    "id": ident,
                    "version": version,
                    "sha256": expected,
                    "consumed_utc": core.utc_now(),
                })
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(json.dumps(row, indent=2, ensure_ascii=False) + "\n")
                _git("add", ack_path.as_posix(), cwd=checkout)
                _git("commit", "-m", f"exchange: acknowledge {ident} v{version}", cwd=checkout)
                self._push_with_retry(checkout)
                status = "delivered"
            _git("fetch", "--quiet", "origin", self.branch, cwd=checkout)
            read_back = validate_ack(json.loads(_git(
                "show", f"origin/{self.branch}:{ack_path.as_posix()}", cwd=checkout
            )))
            if digest(read_back) != digest(row):
                raise DeliveryFailure("read_back_mismatch", "Remote acknowledgment differs after push")
            commit = _git("rev-parse", f"origin/{self.branch}", cwd=checkout)
        return {"status": status, "branch": self.branch, "commit": commit,
                "path": ack_path.as_posix(), "read_back_verified": True,
                "acknowledged": {"id": ident, "version": version}}
