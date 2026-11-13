"""Mac-local automation for independent DeepSeek adversarial reviews."""
from __future__ import annotations

import json
import os
import plistlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .core import read_json, utc_now, write_json
from .deepseek_reviewer import (
    DeepSeekReviewError,
    default_hypothesis_review_path,
    hypothesis_review_bundle,
    load_review_bundle,
    matching_hypothesis_review,
    save_review,
    validate_synthetic_receipt,
)


DEFAULT_ELIGIBLE_STATUSES = frozenset({"validated_candidate", "likely", "confirmed"})
DEFAULT_REVIEW_PLATFORMS = frozenset({"bugcrowd", "hackerone", "yeswehack"})
DEFAULT_MAX_REVIEW_AGE_HOURS = 7 * 24
LAUNCH_AGENT_LABEL = "com.bb-hunter.deepseek-reviewer"


@dataclass(frozen=True)
class ReviewCandidate:
    platform: str
    target: str
    hypothesis_id: str
    path: Path


def _has_review_triggering_evidence(hypothesis: dict[str, Any]) -> bool:
    claims = [
        *(hypothesis.get("claim_provenance") or []),
        *(hypothesis.get("supporting_evidence") or []),
    ]
    if any(isinstance(row, dict) and
           str(row.get("claim_type") or "").upper() in {"OBSERVED", "DOCUMENTED"} and
           row.get("source_id") for row in claims):
        return True
    return any(isinstance(row, dict) and row.get("run") and row.get("case_id")
               for row in hypothesis.get("observations") or [])


def sweep_candidates(
    workspace: Path, eligible_statuses: frozenset[str] = DEFAULT_ELIGIBLE_STATUSES
) -> list[ReviewCandidate]:
    """Return canonical hypotheses that are mature enough for adversarial review."""
    candidates: list[ReviewCandidate] = []
    for path in sorted(workspace.glob("platforms/*/*/research/hypotheses/*.json")):
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if body.get("status") not in eligible_statuses:
            continue
        if not _has_review_triggering_evidence(body):
            continue
        relative = path.relative_to(workspace)
        if relative.parts[1] not in DEFAULT_REVIEW_PLATFORMS:
            continue
        candidates.append(
            ReviewCandidate(relative.parts[1], relative.parts[2], path.stem, path)
        )
    return candidates


def run_sweep(
    workspace: Path,
    *,
    state_path: Path,
    client: Any,
    notify: Callable[[str], None],
    synthetic_receipt: Path | None = None,
    max_review_age_hours: float = DEFAULT_MAX_REVIEW_AGE_HOURS,
    force: bool = False,
) -> dict[str, Any]:
    """Run one bounded automation cycle and persist observable worker health."""
    # Retained for config compatibility only. Review age is not new evidence: an
    # exact input/model/contract match remains current until the bundle changes
    # or an operator explicitly requests --force.
    _ = max_review_age_hours
    previous = read_json(state_path, default={})
    try:
        balance = client.balance()
    except DeepSeekReviewError as exc:
        state = {
            "schema": "bbintel.deepseek_automation_state.v1",
            "status": "blocked",
            "last_run_utc": utc_now(),
            "reviewed": 0,
            "reason": str(exc)[:240],
        }
        write_json(state_path, state)
        if previous.get("status") != "blocked":
            notify("BB Hunter cannot access DeepSeek; unlock Keychain or inspect the automation log.")
        return state
    if not balance["is_available"]:
        state = {
            "schema": "bbintel.deepseek_automation_state.v1",
            "status": "balance-exhausted",
            "last_run_utc": utc_now(),
            "reviewed": 0,
        }
        write_json(state_path, state)
        if previous.get("status") != "balance-exhausted":
            notify("DeepSeek API balance is exhausted; BB Hunter automatic reviews are paused.")
        return state
    if synthetic_receipt is None:
        state = {
            "schema": "bbintel.deepseek_automation_state.v1",
            "status": "blocked",
            "last_run_utc": utc_now(),
            "reviewed": 0,
            "reason": "synthetic-review-receipt-missing",
        }
        write_json(state_path, state)
        return state
    validate_synthetic_receipt(synthetic_receipt, expected_model=client.model)
    reviewed = 0
    current = 0
    errors: list[dict[str, str]] = []
    candidates = sweep_candidates(workspace)
    progress = {
        "schema": "bbintel.deepseek_automation_state.v1",
        "status": "running",
        "last_run_utc": utc_now(),
        "model": client.model,
        "total": len(candidates),
        "processed": 0,
        "reviewed": 0,
        "current": 0,
        "errors": [],
    }
    write_json(state_path, progress)
    for index, candidate in enumerate(candidates, start=1):
        progress.update({
            "processed": index - 1,
            "active_candidate": f"{candidate.platform}/{candidate.target}/{candidate.hypothesis_id}",
            "reviewed": reviewed,
            "current": current,
            "errors": errors[:20],
        })
        write_json(state_path, progress)
        try:
            bundle = hypothesis_review_bundle(
                candidate.platform, candidate.target, candidate.hypothesis_id
            )
            existing = None if force else matching_hypothesis_review(
                candidate.platform,
                candidate.target,
                candidate.hypothesis_id,
                bundle,
                expected_model=client.model,
                max_age_hours=None,
            )
            if existing:
                current += 1
                continue
            review = client.review(bundle)
            save_review(
                default_hypothesis_review_path(
                    candidate.platform, candidate.target, candidate.hypothesis_id
                ),
                review,
            )
            reviewed += 1
        except (DeepSeekReviewError, FileNotFoundError, FileExistsError, ValueError) as exc:
            message = str(exc)[:240]
            if "HTTP 402" in message:
                state = {
                    "schema": "bbintel.deepseek_automation_state.v1",
                    "status": "balance-exhausted",
                    "last_run_utc": utc_now(),
                    "reviewed": reviewed,
                    "current": current,
                }
                write_json(state_path, state)
                if previous.get("status") != "balance-exhausted":
                    notify("DeepSeek API balance is exhausted; BB Hunter automatic reviews are paused.")
                return state
            errors.append({"candidate": candidate.hypothesis_id, "error": message})
        progress.update({
            "processed": index,
            "reviewed": reviewed,
            "current": current,
            "errors": errors[:20],
        })
        write_json(state_path, progress)
    status = "degraded" if errors else ("reviewed" if reviewed else "idle")
    state = {
        "schema": "bbintel.deepseek_automation_state.v1",
        "status": status,
        "last_run_utc": utc_now(),
        "model": client.model,
        "reviewed": reviewed,
        "current": current,
        "errors": errors[:20],
    }
    write_json(state_path, state)
    if status == "degraded" and previous.get("status") != "degraded":
        notify("BB Hunter DeepSeek automation needs attention; inspect the automation log.")
    elif previous.get("status") == "balance-exhausted":
        notify("DeepSeek API balance is available again; BB Hunter automatic reviews resumed.")
    return state


def macos_notify(message: str) -> None:
    """Send a native user notification without including review evidence."""
    script = 'display notification ' + json.dumps(message) + ' with title "BB Hunter"'
    subprocess.run(["/usr/bin/osascript", "-e", script], check=False, capture_output=True)


def automation_paths(home: Path) -> dict[str, Path]:
    support = home / "Library" / "Application Support" / "BB Hunter" / "deepseek"
    return {
        "support": support,
        "config": support / "automation.json",
        "receipt": support / "synthetic-review.json",
        "state": support / "automation-state.json",
        "stdout": support / "automation.log",
        "stderr": support / "automation-error.log",
        "plist": home / "Library" / "LaunchAgents" / f"{LAUNCH_AGENT_LABEL}.plist",
    }


def install_automation(
    *,
    workspace: Path,
    synthetic_receipt: Path,
    approve_external_transfer: bool,
    home: Path | None = None,
    interval_seconds: int = 300,
    model: str = "deepseek-v4-pro",
    load: bool = True,
) -> dict[str, Any]:
    """Install a per-user macOS LaunchAgent with no credential material."""
    if not approve_external_transfer:
        raise ValueError("Automatic sanitized external transfer requires explicit approval")
    if interval_seconds < 60 or interval_seconds > 86400:
        raise ValueError("interval_seconds must be between 60 and 86400")
    validate_synthetic_receipt(synthetic_receipt, expected_model=model)
    workspace = workspace.resolve()
    if not (workspace / "tools" / "bbctl.py").is_file():
        raise FileNotFoundError("Canonical BB Hunter tools/bbctl.py not found")
    home = (home or Path.home()).resolve()
    paths = automation_paths(home)
    paths["support"].mkdir(parents=True, exist_ok=True, mode=0o700)
    paths["plist"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(synthetic_receipt, paths["receipt"])
    os.chmod(paths["receipt"], 0o600)
    config = {
        "schema": "bbintel.deepseek_automation.v1",
        "workspace": str(workspace),
        "synthetic_receipt": str(paths["receipt"]),
        "state_path": str(paths["state"]),
        "model": model,
        "max_review_age_hours": DEFAULT_MAX_REVIEW_AGE_HOURS,
        "external_transfer_approved": True,
    }
    write_json(paths["config"], config)
    os.chmod(paths["config"], 0o600)
    plist = {
        "Label": LAUNCH_AGENT_LABEL,
        "ProgramArguments": [
            "/usr/bin/python3",
            str(workspace / "tools" / "bbctl.py"),
            "deepseek",
            "automation-run",
            "--config",
            str(paths["config"]),
        ],
        "WorkingDirectory": str(workspace),
        "RunAtLoad": True,
        "StartInterval": interval_seconds,
        "ProcessType": "Background",
        "LimitLoadToSessionType": "Aqua",
        "StandardOutPath": str(paths["stdout"]),
        "StandardErrorPath": str(paths["stderr"]),
    }
    with paths["plist"].open("wb") as handle:
        plistlib.dump(plist, handle, sort_keys=True)
    os.chmod(paths["plist"], 0o600)
    if load:
        domain = f"gui/{os.getuid()}"
        subprocess.run(
            ["/bin/launchctl", "bootout", f"{domain}/{LAUNCH_AGENT_LABEL}"],
            check=False,
            capture_output=True,
        )
        completed = subprocess.run(
            ["/bin/launchctl", "bootstrap", domain, str(paths["plist"])],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            raise RuntimeError("macOS launchd did not load the DeepSeek reviewer automation")
    return {
        "installed": True,
        "label": LAUNCH_AGENT_LABEL,
        "model": model,
        "interval_seconds": interval_seconds,
        "config": str(paths["config"]),
        "launch_agent": str(paths["plist"]),
        "state": str(paths["state"]),
        "loaded": load,
    }


def bootstrap_automation(
    *,
    workspace: Path,
    client: Any,
    approve_external_transfer: bool,
    home: Path | None = None,
    interval_seconds: int = 300,
    load: bool = True,
) -> dict[str, Any]:
    """Run balance, connectivity, and synthetic gates before installing launchd."""
    if not approve_external_transfer:
        raise ValueError("Automatic sanitized external transfer requires explicit approval")
    balance = client.balance()
    if not balance.get("is_available"):
        raise DeepSeekReviewError("DeepSeek API balance is exhausted")
    ping = client.ping()
    bundle = load_review_bundle(
        workspace / "tests" / "fixtures" / "deepseek_synthetic_evidence.json"
    )
    review = client.review(bundle)
    with tempfile.TemporaryDirectory(prefix="bb-deepseek-bootstrap-") as directory:
        receipt = Path(directory) / "synthetic-review.json"
        save_review(receipt, review)
        installed = install_automation(
            workspace=workspace,
            synthetic_receipt=receipt,
            approve_external_transfer=True,
            home=home,
            interval_seconds=interval_seconds,
            model=client.model,
            load=load,
        )
    return {
        **installed,
        "synthetic_gate_passed": True,
        "connectivity": {
            "connected": ping.get("connected") is True,
            "model": ping.get("model") or ping.get("requested_model") or client.model,
        },
    }


def run_from_config(config_path: Path) -> dict[str, Any]:
    """Entry point used by launchd for one idempotent review cycle."""
    from .deepseek_reviewer import DeepSeekClient, keychain_api_key

    config = read_json(config_path)
    if config.get("schema") != "bbintel.deepseek_automation.v1":
        raise ValueError("Invalid DeepSeek automation config")
    if config.get("external_transfer_approved") is not True:
        raise ValueError("Automatic sanitized external transfer is not approved")
    workspace = Path(config["workspace"]).resolve()
    client = DeepSeekClient(
        model=config.get("model", "deepseek-v4-pro"),
        timeout=300.0,
        api_key_provider=lambda: keychain_api_key(interactive=False),
    )
    return run_sweep(
        workspace,
        state_path=Path(config["state_path"]),
        client=client,
        notify=macos_notify,
        synthetic_receipt=Path(config["synthetic_receipt"]),
        max_review_age_hours=float(
            config.get("max_review_age_hours", DEFAULT_MAX_REVIEW_AGE_HOURS)
        ),
    )


def automation_status(home: Path | None = None) -> dict[str, Any]:
    home = (home or Path.home()).resolve()
    paths = automation_paths(home)
    domain = f"gui/{os.getuid()}"
    loaded = subprocess.run(
        ["/bin/launchctl", "print", f"{domain}/{LAUNCH_AGENT_LABEL}"],
        check=False,
        capture_output=True,
    ).returncode == 0
    return {
        "installed": paths["plist"].is_file(),
        "loaded": loaded,
        "label": LAUNCH_AGENT_LABEL,
        "state": read_json(paths["state"], default={}),
        "log": str(paths["stdout"]),
        "error_log": str(paths["stderr"]),
    }


def uninstall_automation(home: Path | None = None) -> dict[str, Any]:
    """Unload the worker and remove only its LaunchAgent; preserve receipts and logs."""
    home = (home or Path.home()).resolve()
    paths = automation_paths(home)
    domain = f"gui/{os.getuid()}"
    subprocess.run(
        ["/bin/launchctl", "bootout", f"{domain}/{LAUNCH_AGENT_LABEL}"],
        check=False,
        capture_output=True,
    )
    removed = False
    if paths["plist"].is_file():
        paths["plist"].unlink()
        removed = True
    return {
        "installed": False,
        "loaded": False,
        "launch_agent_removed": removed,
        "preserved_support_directory": str(paths["support"]),
    }
