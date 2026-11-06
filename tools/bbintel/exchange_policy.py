"""Additive path policy for commits on the Research Partners exchange branch.

This catches accidental or maliciously shaped commits.  Commit author fields are
not authentication; GitHub rulesets and credential separation remain required.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .collaboration import digest, validate, validate_ack, validate_evidence, validate_review
from .git_exchange import reject_sensitive_content


class PolicyViolation(ValueError):
    pass


ROLE_PATHS = {
    "xixi": ("collaboration/inbox/candidates/", "collaboration/acknowledgments/xixi/"),
    "bb-hunter": ("collaboration/outbox/feedback/", "collaboration/outbox/requests/",
                  "collaboration/evidence/"),
    "reviewer": ("collaboration/reviews/",),
}


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=repo, check=True,
                            capture_output=True, text=True)
    return result.stdout.strip()


def _json_at(repo: Path, commit: str, path: str) -> dict:
    try:
        return json.loads(_git(repo, "show", f"{commit}:{path}"))
    except (subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        raise PolicyViolation(f"Invalid JSON at {path}") from exc


def _role(repo: Path, commit: str) -> str:
    email = _git(repo, "show", "-s", "--format=%ae", commit).strip().casefold()
    suffix = "@research-partners.invalid"
    role = email[:-len(suffix)] if email.endswith(suffix) else ""
    if role not in ROLE_PATHS:
        raise PolicyViolation("Exchange commit lacks an allowed transport role")
    return role


def _validate_path(repo: Path, commit: str, role: str, path: str) -> None:
    if not path.startswith(ROLE_PATHS[role]):
        raise PolicyViolation(f"Role {role} cannot add {path}")
    row = _json_at(repo, commit, path)
    reject_sensitive_content(row)
    name = Path(path).name
    if path.startswith("collaboration/inbox/candidates/"):
        validate(row)
        if row["kind"] != "RC" or name != f"{row['id']}.v{row['version']}.json":
            raise PolicyViolation("Candidate path does not match record identity")
        if row["author"] != role:
            raise PolicyViolation("Candidate author must match the publishing transport role")
    elif path.startswith("collaboration/outbox/"):
        validate(row)
        expected = "feedback" if row["kind"] == "FB" else "requests" if row["kind"] == "RQ" else ""
        if not expected or not path.startswith(f"collaboration/outbox/{expected}/"):
            raise PolicyViolation("Outbox kind is stored in the wrong directory")
        if name != f"{row['id']}.v{row['version']}.json":
            raise PolicyViolation("Outbox path does not match record identity")
    elif path.startswith("collaboration/evidence/"):
        validate_evidence(row)
        if name != f"{row['id']}.v{row['version']}.json":
            raise PolicyViolation("Evidence path does not match record identity")
    elif path.startswith("collaboration/reviews/"):
        validate_review(row)
        candidate_path = f"collaboration/inbox/candidates/{row['id']}.v{row['version']}.json"
        candidate = validate(_json_at(repo, commit, candidate_path))
        if row["reviewer"].strip().casefold() == candidate["author"].strip().casefold():
            raise PolicyViolation("Candidate author cannot review its own candidate")
        if row["sha256"] != digest(candidate):
            raise PolicyViolation("Review hash does not bind the candidate content")
        if name != f"{row['id']}.v{row['version']}.json":
            raise PolicyViolation("Review path does not match record identity")
    else:
        validate_ack(row)
        kind = row["id"].split("-", 1)[0]
        directory = "feedback" if kind == "FB" else "requests"
        record_path = f"collaboration/outbox/{directory}/{row['id']}.v{row['version']}.json"
        record = validate(_json_at(repo, commit, record_path))
        if row["sha256"] != digest(record):
            raise PolicyViolation("Acknowledgment hash does not bind the outbox record")
        if name != f"{row['id']}.v{row['version']}.json":
            raise PolicyViolation("Acknowledgment path does not match record identity")


def validate_range(repo: Path, base: str, head: str) -> dict:
    repo = Path(repo).resolve()
    commits = _git(repo, "rev-list", "--reverse", f"{base}..{head}").splitlines()
    records = 0
    for commit in commits:
        role = _role(repo, commit)
        changes = _git(repo, "diff-tree", "--no-commit-id", "--name-status", "-r",
                       f"{commit}^", commit)
        if not changes:
            raise PolicyViolation("Empty exchange commit")
        for line in changes.splitlines():
            status, path = line.split("\t", 1)
            if status != "A":
                raise PolicyViolation("Exchange history is append-only; modifications and deletions are forbidden")
            _validate_path(repo, commit, role, path)
            records += 1
    return {"base": base, "head": head, "commits": len(commits), "records": records,
            "policy": "additive-role-bound-v1"}
