"""Resumable research sessions and optional researcher/skeptic/validator roles."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import SCHEMA_SESSION
from .core import SESSION_PHASES, ensure_research_layout, read_json, research_dir, target_dir, utc_now, write_json
from .hypothesis import list_hypotheses
from .scope import load_scope

ROLE_PHASES = {"adversarial_validation", "impact_analysis", "chaining"}


def sessions_dir(platform: str, target: str) -> Path:
    return ensure_research_layout(research_dir(platform, target)) / "sessions"


def active_path(platform: str, target: str) -> Path:
    return sessions_dir(platform, target) / "active.json"


def load_active(platform: str, target: str) -> dict[str, Any] | None:
    path = active_path(platform, target)
    if not path.is_file():
        return None
    return read_json(path)


def save_session(session: dict[str, Any]) -> Path:
    session["updated_utc"] = utc_now()
    directory = sessions_dir(session["platform"], session["target"])
    write_json(directory / (session["id"] + ".json"), session)
    write_json(directory / "active.json", session)
    return directory / (session["id"] + ".json")


def start_session(platform: str, target: str, use_roles: bool | None = None) -> dict[str, Any]:
    from .partnership import checkpoint
    checkpoint(platform, target, "research_start")
    existing = load_active(platform, target)
    if existing and existing.get("status") == "active":
        return existing
    stamp = utc_now().replace(":", "").replace("-", "")
    ident = "S-" + stamp.replace("Z", "")
    session = {
        "schema": SCHEMA_SESSION,
        "id": ident,
        "platform": platform,
        "target": target,
        "status": "active",
        "phase": "program_selection",
        "created_utc": utc_now(),
        "updated_utc": utc_now(),
        "history": [],
        "blockers": [],
        "use_roles": True if use_roles is None else bool(use_roles),
        "roles": {
            "researcher": {"status": "idle", "notes": ""},
            "skeptic": {"status": "idle", "notes": ""},
            "validator": {"status": "idle", "notes": ""},
        },
        "reasoning_log": [],
    }
    save_session(session)
    return session


def _phase_ready(platform: str, target: str, phase: str) -> tuple[bool, str]:
    directory = target_dir(platform, target)
    if phase == "program_selection":
        return (directory / "target.json").is_file(), "target.json missing"
    if phase == "scope_resolution":
        scope = load_scope(platform, target)
        if not scope:
            return False, "scope.json missing"
        if scope.get("retrieval_status") in {"missing", "login_required"}:
            return False, "official policy not recorded"
        if scope.get("ambiguous"):
            return False, "unresolved scope ambiguities"
        return True, ""
    if phase == "recon":
        model_exists = (research_dir(platform, target) / "model.json").is_file()
        surface = (directory / "surface.json").is_file()
        cases = list((directory / "cases").glob("*.json")) if (directory / "cases").is_dir() else []
        return model_exists or surface or bool(cases), "no surface, cases, or model"
    if phase == "target_modeling":
        path = research_dir(platform, target) / "model.json"
        if not path.is_file():
            return False, "model.json missing"
        model = read_json(path)
        return bool(model.get("endpoints") or model.get("objects")), "model has no endpoints or objects"
    if phase == "hypothesis_generation":
        return bool(list_hypotheses(platform, target)), "no hypotheses"
    if phase == "testing":
        hyps = list_hypotheses(platform, target)
        return any(h.get("observations") or h.get("status") not in {"untested"} for h in hyps), "no tests recorded"
    if phase == "adversarial_validation":
        reviews = list((research_dir(platform, target) / "reviews").glob("H-*.json"))
        return bool(reviews), "no adversarial reviews"
    if phase == "impact_analysis":
        hyps = list_hypotheses(platform, target)
        confirmed = [h for h in hyps if h.get("status") == "confirmed"]
        if not confirmed:
            return True, ""
        return all(h.get("demonstrated_impact") for h in confirmed), "confirmed finding missing demonstrated impact"
    if phase == "reporting":
        findings = list((research_dir(platform, target) / "findings").glob("F-*.json"))
        confirmed = [h for h in list_hypotheses(platform, target) if h.get("status") == "confirmed"]
        if not confirmed:
            return True, ""
        return bool(findings), "confirmed findings have no report records"
    if phase == "knowledge_feedback":
        return True, ""
    return False, "unknown phase"


def advance(platform: str, target: str, force: bool = False) -> dict[str, Any]:
    from .partnership import checkpoint
    checkpoint(platform, target, "phase_checkpoint")
    session = load_active(platform, target) or start_session(platform, target)
    idx = SESSION_PHASES.index(session.get("phase") or "program_selection")
    if idx >= len(SESSION_PHASES) - 1:
        session["status"] = "complete"
        save_session(session)
        return session
    current = SESSION_PHASES[idx]
    ready, reason = _phase_ready(platform, target, current)
    if not ready and not force:
        session["blockers"] = [{"phase": current, "reason": reason}]
        save_session(session)
        return session
    nxt = SESSION_PHASES[idx + 1]
    session["history"].append({"from": current, "to": nxt, "utc": utc_now(), "forced": bool(force and not ready)})
    session["phase"] = nxt
    session["blockers"] = []
    if session.get("use_roles") and nxt in ROLE_PHASES:
        session["roles"]["researcher"]["status"] = "active"
        session["roles"]["skeptic"]["status"] = "pending"
        session["roles"]["validator"]["status"] = "blocked-until-skeptic"
    else:
        for role in session["roles"].values():
            role["status"] = "idle"
    save_session(session)
    return session


def set_role(platform: str, target: str, role: str, status: str, notes: str = "") -> dict[str, Any]:
    session = load_active(platform, target)
    if not session:
        raise FileNotFoundError("No active session")
    if role not in session["roles"]:
        raise ValueError("Unknown role")
    if role == "validator" and session["roles"]["skeptic"]["status"] not in {"complete", "idle"} and status == "complete":
        raise ValueError("Validator cannot finish before the skeptic completes")
    session["roles"][role] = {"status": status, "notes": notes, "utc": utc_now()}
    save_session(session)
    return session


def resume(platform: str, target: str) -> dict[str, Any]:
    session = load_active(platform, target)
    if not session:
        return start_session(platform, target)
    ready, reason = _phase_ready(platform, target, session.get("phase") or "program_selection")
    session["resume"] = {"phase": session.get("phase"), "ready": ready, "blocker": reason, "utc": utc_now()}
    save_session(session)
    return session
