"""Paths, JSON store, identifiers, and shared constants. Stdlib only."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools"
KNOWLEDGE = ROOT / "knowledge"
_WORKSPACE_ROOT: ContextVar[Path | None] = ContextVar("bbintel_workspace_root", default=None)
PLATFORMS = ("bugcrowd", "yeswehack", "hackerone", "lab")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{1,62}")
RECORD_ID = re.compile(r"[A-Z][A-Z0-9-]{1,79}")

HYPOTHESIS_STATUSES = (
    "untested",
    "hypothesis",
    "challenged",
    "testing",
    "likely",
    "confirmed",
    "disproved",
    "inconclusive",
    "out-of-scope",
    "duplicate-suspect",
    "revised",
)
CHAIN_STATUSES = ("hypothetical", "partially_validated", "reproduced")
KNOWLEDGE_STATUSES = (
    "unverified",
    "playbook-derived",
    "source-extracted",
    "lab-validated",
    "experimentally-validated",
    "failed",
    "superseded",
)
SESSION_PHASES = (
    "program_selection",
    "scope_resolution",
    "recon",
    "target_modeling",
    "hypothesis_generation",
    "testing",
    "adversarial_validation",
    "impact_analysis",
    "reporting",
    "knowledge_feedback",
)
EFFORT_LEVELS = ("low", "moderate", "high", "very_high", "maximum")
CONFIRMATION_REQUIREMENTS = (
    "invariant_stated",
    "in_scope",
    "reachable_self_owned",
    "baseline_recorded",
    "single_delta",
    "expected_vs_actual",
    "negative_control",
    "nonpublic_control",
    "semantic_intent_review",
    "persisted_effect_or_sensitive_field",
    "not_status_only",
    "not_matching_fp",
    "reproduced",
)


def workspace_root() -> Path:
    """Return the active state root for this execution context."""
    return _WORKSPACE_ROOT.get() or ROOT


def knowledge_dir() -> Path:
    """Return the knowledge directory for the active workspace."""
    return workspace_root() / "knowledge"


@contextmanager
def use_workspace(root: Path):
    """Redirect mutable workspace state for one bounded execution context."""
    resolved = Path(root).resolve()
    token = _WORKSPACE_ROOT.set(resolved)
    try:
        yield resolved
    finally:
        _WORKSPACE_ROOT.reset(token)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def require_slug(value: str, label: str = "slug") -> str:
    if not SLUG.fullmatch(value):
        raise ValueError(f"Invalid {label}")
    return value


def require_record_id(value: str, prefix: str = "") -> str:
    if not isinstance(value, str) or not RECORD_ID.fullmatch(value) or (prefix and not value.startswith(prefix + "-")):
        raise ValueError("Invalid record ID")
    return value


def require_platform(platform: str) -> str:
    if platform not in PLATFORMS:
        raise ValueError("platform must be one of " + ", ".join(PLATFORMS))
    return platform


def target_dir(platform: str, target: str) -> Path:
    return workspace_root() / "platforms" / require_platform(platform) / require_slug(target, "target")


def research_dir(platform: str, target: str) -> Path:
    return target_dir(platform, target) / "research"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        if default is None:
            raise FileNotFoundError(str(path))
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".partial", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with open(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        tmp_path.replace(path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def next_id(existing: list[str], prefix: str) -> str:
    numbers = []
    pattern = re.compile(r"^" + re.escape(prefix) + r"-(\d+)$")
    for item in existing:
        match = pattern.match(item)
        if match:
            numbers.append(int(match.group(1)))
    return f"{prefix}-{max(numbers, default=0) + 1:03d}"


def tokenize(text: str) -> set[str]:
    return {part for part in re.split(r"[^a-z0-9]+", text.lower()) if len(part) >= 3}


def overlap_score(query: str, document: str) -> float:
    q, d = tokenize(query), tokenize(document)
    if not q or not d:
        return 0.0
    return len(q & d) / len(q)


def ensure_research_layout(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    for name in ("hypotheses", "evidence", "sessions", "chains", "findings", "reviews"):
        (directory / name).mkdir(exist_ok=True)
    return directory


def load_target_config(platform: str, target: str) -> dict[str, Any]:
    path = target_dir(platform, target) / "target.json"
    if not path.is_file():
        raise FileNotFoundError("Missing target.json for " + platform + "/" + target)
    return read_json(path)
