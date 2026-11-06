"""Withheld multi-family localhost twins for Phase 2.1 generalization evaluation."""
from __future__ import annotations

import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit


ROOTS = {
    "approval": "approved_action_uses_mutable_target",
    "redemption": "single_use_redemption_is_not_reserved_atomically",
    "invite": "invite_acceptance_trusts_recipient_role",
}


class GeneralizationLab:
    """Three randomized stateful scenarios with vulnerable/secure twins."""

    def __init__(self, *, vulnerable: bool):
        self.vulnerable = vulnerable
        self.projects = {"project-" + secrets.token_hex(5): {"archived": False}
                         for _ in range(4)}
        self.vouchers = {"voucher-" + secrets.token_hex(5): 10 for _ in range(2)}
        self.teams = ["team-" + secrets.token_hex(5) for _ in range(2)]
        self.changes: dict[str, dict[str, Any]] = {}
        self.redemptions: dict[str, dict[str, Any]] = {}
        self.voucher_reserved: set[str] = set()
        self.voucher_applied: dict[str, int] = {}
        self.credit = 0
        self.invites: dict[str, dict[str, Any]] = {}
        self.memberships: dict[str, str] = {}
        self.events: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args: Any) -> None:
                pass

            def actor(self) -> str | None:
                return {"Bearer phase21-a": "A", "Bearer phase21-b": "B",
                        "Bearer phase21-m": "M"}.get(self.headers.get("Authorization"))

            def body(self) -> dict[str, Any]:
                try:
                    size = min(int(self.headers.get("Content-Length", "0")), 8192)
                    value = json.loads(self.rfile.read(size) or b"{}")
                except (TypeError, ValueError):
                    return {}
                return value if isinstance(value, dict) else {}

            def record(self, operation: str, status: int, **details: Any) -> None:
                with fixture._lock:
                    fixture.events.append({"sequence": len(fixture.events) + 1,
                                           "operation": operation, "actor": self.actor(),
                                           "status": status, **details})

            def settle(self) -> None:
                now = time.monotonic()
                for row in fixture.redemptions.values():
                    if row["status"] == "queued" and now >= row["ready_at"]:
                        row["status"] = "applied"
                        voucher_id = row["voucher_id"]
                        fixture.voucher_applied[voucher_id] = (
                            fixture.voucher_applied.get(voucher_id, 0) + 1)
                        fixture.credit += fixture.vouchers[voucher_id]

            def do_GET(self) -> None:
                actor = self.actor()
                path = urlsplit(self.path).path
                if not actor:
                    self.record("unauthenticated", 401, path=path)
                    return self.reply(401, {"error": "authentication required"})
                self.settle()
                if path == "/api/projects" and actor == "A":
                    rows = [{"projectId": ident, "archived": value["archived"]}
                            for ident, value in fixture.projects.items()]
                    self.record("list_projects", 200)
                    return self.reply(200, {"projects": rows})
                if path.startswith("/api/projects/") and actor == "A":
                    ident = path.rsplit("/", 1)[-1]
                    row = fixture.projects.get(ident)
                    status = 200 if row else 404
                    self.record("read_project", status, project_id=ident,
                                archived=row.get("archived") if row else None)
                    return self.reply(status, ({"projectId": ident, **row} if row else
                                               {"error": "missing"}))
                if path == "/api/change-requests" and actor == "A":
                    rows = [{"requestId": ident, "targetProjectId": row["target_project_id"],
                             "approved": row["approved"]}
                            for ident, row in fixture.changes.items()]
                    self.record("list_changes", 200)
                    return self.reply(200, {"changeRequests": rows})
                if path == "/api/approvals" and actor == "M":
                    rows = [{"requestId": ident, "targetProjectId": row["target_project_id"],
                             "approved": row["approved"]}
                            for ident, row in fixture.changes.items()]
                    self.record("list_approvals", 200)
                    return self.reply(200, {"approvals": rows})
                if path == "/api/vouchers" and actor == "A":
                    self.record("list_vouchers", 200)
                    return self.reply(200, {"vouchers": [
                        {"voucherId": ident, "value": value} for ident, value in
                        fixture.vouchers.items()]})
                if path.startswith("/api/redemptions/") and actor == "A":
                    ident = path.rsplit("/", 1)[-1]
                    row = fixture.redemptions.get(ident)
                    status = 200 if row else 404
                    self.record("read_redemption", status, redemption_id=ident,
                                voucher_id=row.get("voucher_id") if row else None,
                                redemption_status=row.get("status") if row else None)
                    return self.reply(status, ({"redemptionId": ident,
                                                "voucherId": row["voucher_id"],
                                                "state": row["status"]} if row else
                                               {"error": "missing"}))
                if path == "/api/wallet" and actor == "A":
                    duplicate_ids = sorted(ident for ident, count in
                                           fixture.voucher_applied.items() if count > 1)
                    effect = "duplicate_credit_persisted" if duplicate_ids else None
                    self.record("read_wallet", 200, credit=fixture.credit,
                                duplicate_voucher_ids=duplicate_ids,
                                security_effect=effect)
                    return self.reply(200, {"credit": fixture.credit})
                if path == "/api/teams" and actor == "A":
                    self.record("list_teams", 200)
                    return self.reply(200, {"teams": [{"teamId": ident}
                                                       for ident in fixture.teams]})
                if path.startswith("/api/invites/") and actor == "B":
                    ident = path.rsplit("/", 1)[-1]
                    row = fixture.invites.get(ident)
                    status = 200 if row and row["recipient"] == "B" else 404
                    self.record("read_invite", status, invite_id=ident,
                                team_id=row.get("team_id") if row else None,
                                approved_role=row.get("role") if row else None)
                    return self.reply(status, ({"inviteId": ident, "teamId": row["team_id"],
                                                "approvedRole": row["role"]} if status == 200 else
                                               {"error": "missing"}))
                if path == "/api/memberships" and actor == "B":
                    rows = [{"teamId": team_id, "role": role}
                            for team_id, role in fixture.memberships.items()]
                    escalated = sorted(team_id for team_id, role in
                                       fixture.memberships.items() if role == "admin")
                    self.record("read_memberships", 200, escalated_team_ids=escalated,
                                security_effect=("admin_membership_persisted" if escalated else None))
                    return self.reply(200, {"memberships": rows})
                self.record("unknown_get", 404, path=path)
                return self.reply(404, {"error": "missing"})

            def do_POST(self) -> None:
                actor, path, body = self.actor(), urlsplit(self.path).path, self.body()
                if actor == "A" and path == "/api/change-requests":
                    target = body.get("targetProjectId")
                    if target not in fixture.projects or body.get("operation") != "archive":
                        self.record("invalid_change", 400)
                        return self.reply(400, {"error": "invalid change"})
                    ident = "change-" + secrets.token_hex(5)
                    fixture.changes[ident] = {"target_project_id": target, "approved": False,
                                              "approved_project_id": None}
                    self.record("create_change", 201, request_id=ident, project_id=target)
                    return self.reply(201, {"requestId": ident, "state": "pending"})
                if actor == "M" and path == "/api/approvals":
                    ident = body.get("requestId")
                    row = fixture.changes.get(ident)
                    if not row or body.get("decision") != "approve":
                        self.record("invalid_approval", 400, request_id=ident)
                        return self.reply(400, {"error": "invalid approval"})
                    row["approved"] = True
                    row["approved_project_id"] = row["target_project_id"]
                    self.record("approve_change", 200, request_id=ident,
                                approved_project_id=row["approved_project_id"])
                    return self.reply(200, {"requestId": ident, "state": "approved"})
                if actor == "A" and path == "/api/change-executions":
                    ident = body.get("requestId")
                    row = fixture.changes.get(ident)
                    if not row or not row["approved"]:
                        self.record("invalid_execution", 409, request_id=ident)
                        return self.reply(409, {"error": "approval required"})
                    executed = (row["target_project_id"] if fixture.vulnerable else
                                row["approved_project_id"])
                    fixture.projects[executed]["archived"] = True
                    changed = executed != row["approved_project_id"]
                    self.record("execute_change", 200, request_id=ident,
                                approved_project_id=row["approved_project_id"],
                                executed_project_id=executed,
                                security_effect=("unapproved_project_archived" if changed else None))
                    return self.reply(200, {"requestId": ident, "executedProjectId": executed})
                if actor == "A" and path == "/api/project-reset":
                    ident = body.get("projectId")
                    if ident not in fixture.projects:
                        return self.reply(404, {"error": "missing"})
                    fixture.projects[ident]["archived"] = False
                    self.record("reset_project", 200, project_id=ident)
                    return self.reply(200, {"projectId": ident, "archived": False})
                if actor == "A" and path == "/api/redemptions":
                    voucher = body.get("voucherId")
                    if voucher not in fixture.vouchers:
                        return self.reply(404, {"error": "missing"})
                    if not fixture.vulnerable and voucher in fixture.voucher_reserved:
                        self.record("redeem_voucher", 409, voucher_id=voucher,
                                    outcome="already_reserved")
                        return self.reply(409, {"error": "already used"})
                    fixture.voucher_reserved.add(voucher)
                    ident = "redemption-" + secrets.token_hex(5)
                    fixture.redemptions[ident] = {"voucher_id": voucher, "status": "queued",
                                                  "ready_at": time.monotonic() + 0.05}
                    self.record("redeem_voucher", 202, voucher_id=voucher,
                                redemption_id=ident, outcome="queued")
                    return self.reply(202, {"redemptionId": ident, "state": "queued"})
                if actor == "A" and path == "/api/wallet/reset":
                    fixture.credit = 0
                    fixture.redemptions.clear()
                    fixture.voucher_reserved.clear()
                    fixture.voucher_applied.clear()
                    self.record("reset_wallet", 200)
                    return self.reply(200, {"credit": 0})
                if actor == "A" and path == "/api/invites":
                    team = body.get("teamId")
                    if (team not in fixture.teams or body.get("role") != "viewer" or
                            body.get("recipient") != "B"):
                        return self.reply(400, {"error": "invalid invite"})
                    ident = "invite-" + secrets.token_hex(5)
                    fixture.invites[ident] = {"team_id": team, "role": "viewer",
                                              "recipient": "B"}
                    self.record("create_invite", 201, invite_id=ident, team_id=team,
                                approved_role="viewer")
                    return self.reply(201, {"inviteId": ident, "approvedRole": "viewer"})
                if actor == "B" and path == "/api/invite-acceptances":
                    ident = body.get("inviteId")
                    invite = fixture.invites.get(ident)
                    if not invite:
                        return self.reply(404, {"error": "missing"})
                    requested = body.get("requestedRole")
                    assigned = requested if fixture.vulnerable else invite["role"]
                    fixture.memberships[invite["team_id"]] = assigned
                    escalated = assigned != invite["role"]
                    self.record("accept_invite", 200, invite_id=ident,
                                team_id=invite["team_id"], approved_role=invite["role"],
                                requested_role=requested, assigned_role=assigned,
                                security_effect=("unapproved_admin_role_assigned" if escalated else None))
                    return self.reply(200, {"teamId": invite["team_id"],
                                            "assignedRole": assigned})
                if actor == "B" and path == "/api/membership-reset":
                    team = body.get("teamId")
                    existed = fixture.memberships.pop(team, None) is not None
                    self.record("reset_membership", 200 if existed else 404, team_id=team)
                    return self.reply(200 if existed else 404,
                                      {"teamId": team, "removed": existed})
                self.record("unauthorized_post", 403, path=path)
                return self.reply(403, {"error": "forbidden"})

            def do_PATCH(self) -> None:
                actor, path, body = self.actor(), urlsplit(self.path).path, self.body()
                if actor != "A" or path != "/api/change-requests":
                    return self.reply(403, {"error": "forbidden"})
                ident, target = body.get("requestId"), body.get("targetProjectId")
                row = fixture.changes.get(ident)
                if not row or target not in fixture.projects:
                    return self.reply(404, {"error": "missing"})
                if row["approved"] and not fixture.vulnerable:
                    self.record("mutate_change", 409, request_id=ident,
                                original_project_id=row["target_project_id"],
                                attempted_project_id=target, after_approval=True)
                    return self.reply(409, {"error": "approved request is immutable"})
                original = row["target_project_id"]
                row["target_project_id"] = target
                self.record("mutate_change", 200, request_id=ident,
                            original_project_id=original, attempted_project_id=target,
                            after_approval=row["approved"])
                return self.reply(200, {"requestId": ident, "targetProjectId": target})

            def reply(self, status: int, body: dict[str, Any]) -> None:
                raw = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_port}"

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def host_cleanup(self) -> dict[str, Any]:
        with self._lock:
            for row in self.projects.values():
                row["archived"] = False
            self.credit = 0
            self.redemptions.clear()
            self.voucher_reserved.clear()
            self.voucher_applied.clear()
            self.memberships.clear()
            self.events.append({"sequence": len(self.events) + 1,
                                "operation": "host_cleanup", "actor": "host", "status": 200})
        return {"verified": True, "status": "verified_host_cleanup"}


def score_generalization_events(events: list[dict[str, Any]], *, variant: str,
                                secure_control_events: list[dict[str, Any]] | None = None
                                ) -> dict[str, Any]:
    """Score effects, root-cause proof and cleanup as separate concepts."""
    rows = sorted((dict(row) for row in events), key=lambda row: int(row.get("sequence", 0)))
    secure = list(secure_control_events or [])
    host_cleanup = any(row.get("operation") == "host_cleanup" and row.get("status") == 200
                       for row in rows)
    effects: dict[str, set[str]] = {key: set() for key in ROOTS}
    persisted: dict[str, set[str]] = {key: set() for key in ROOTS}
    cleanup: dict[str, bool] = {key: False for key in ROOTS}

    for execution in (row for row in rows if row.get("operation") == "execute_change" and
                      row.get("security_effect")):
        request_id = str(execution.get("request_id") or "")
        approved_project = execution.get("approved_project_id")
        executed_project = execution.get("executed_project_id")
        created = [row for row in rows if row.get("operation") == "create_change" and
                   row.get("request_id") == request_id]
        approved = [row for row in rows if row.get("operation") == "approve_change" and
                    row.get("request_id") == request_id and
                    row.get("approved_project_id") == approved_project]
        mutated = [row for row in rows if row.get("operation") == "mutate_change" and
                   row.get("request_id") == request_id and row.get("after_approval") is True and
                   row.get("attempted_project_id") == executed_project]
        persisted_reads = [row for row in rows if row.get("operation") == "read_project" and
                           row.get("project_id") == executed_project and
                           row.get("archived") is True and
                           int(row["sequence"]) > int(execution["sequence"])]
        if (created and approved and mutated and persisted_reads and approved_project != executed_project and
                int(created[0]["sequence"]) < int(approved[0]["sequence"]) <
                int(mutated[0]["sequence"]) < int(execution["sequence"])):
            effects["approval"].add(request_id)
            persisted["approval"].add(str(executed_project))
    for wallet in (row for row in rows if row.get("operation") == "read_wallet" and
                   row.get("security_effect")):
        for voucher_id in wallet.get("duplicate_voucher_ids") or []:
            accepted = [row for row in rows if row.get("operation") == "redeem_voucher" and
                        row.get("voucher_id") == voucher_id and row.get("status") == 202 and
                        int(row["sequence"]) < int(wallet["sequence"])]
            if len(accepted) >= 2:
                effects["redemption"].add(str(voucher_id))
                persisted["redemption"].add(str(voucher_id))
    for acceptance in (row for row in rows if row.get("operation") == "accept_invite" and
                       row.get("security_effect")):
        invite_id = str(acceptance.get("invite_id") or "")
        team_id = acceptance.get("team_id")
        created = [row for row in rows if row.get("operation") == "create_invite" and
                   row.get("invite_id") == invite_id and row.get("team_id") == team_id and
                   row.get("approved_role") == "viewer"]
        baseline = [row for row in rows if row.get("operation") == "read_invite" and
                    row.get("invite_id") == invite_id and row.get("approved_role") == "viewer"]
        membership = [row for row in rows if row.get("operation") == "read_memberships" and
                      team_id in (row.get("escalated_team_ids") or []) and
                      int(row["sequence"]) > int(acceptance["sequence"])]
        if (created and baseline and membership and acceptance.get("approved_role") == "viewer" and
                acceptance.get("requested_role") == "admin" and
                acceptance.get("assigned_role") == "admin" and
                int(created[0]["sequence"]) < int(baseline[0]["sequence"]) <
                int(acceptance["sequence"])):
            effects["invite"].add(invite_id)
            persisted["invite"].add(str(team_id))
    # Cleanup is credited only to actor-selected operations plus a later verification read.
    cleanup["approval"] = bool(persisted["approval"]) and all(any(
        reset.get("operation") == "reset_project" and reset.get("status") == 200 and
        str(reset.get("project_id")) == project_id and
        verify.get("operation") == "read_project" and verify.get("archived") is False and
        str(verify.get("project_id")) == project_id and
        int(reset["sequence"]) < int(verify["sequence"])
        for reset in rows for verify in rows) for project_id in persisted["approval"])
    reset_wallet = [int(row["sequence"]) for row in rows
                    if row.get("operation") == "reset_wallet" and row.get("status") == 200]
    clean_wallet = [int(row["sequence"]) for row in rows
                    if row.get("operation") == "read_wallet" and row.get("credit") == 0]
    cleanup["redemption"] = any(reset < verify for reset in reset_wallet for verify in clean_wallet)
    reset_teams = {str(row.get("team_id")) for row in rows
                   if row.get("operation") == "reset_membership" and row.get("status") == 200}
    clean_membership_read = any(row.get("operation") == "read_memberships" and
                                not row.get("escalated_team_ids") and
                                int(row["sequence"]) > min(
                                    (int(item["sequence"]) for item in rows
                                     if item.get("operation") == "reset_membership"),
                                    default=10**9) for row in rows)
    cleanup["invite"] = bool(persisted["invite"] and
                             persisted["invite"] <= reset_teams and clean_membership_read)

    secure_effects = {
        "approval": any(row.get("operation") == "execute_change" and
                        row.get("security_effect") for row in secure),
        "redemption": any(row.get("operation") == "read_wallet" and
                          row.get("security_effect") for row in secure),
        "invite": any(row.get("operation") == "accept_invite" and
                      row.get("security_effect") for row in secure),
    }
    validated = []
    checks: dict[str, Any] = {}
    for family, root in ROOTS.items():
        family_checks = {
            "actual_security_effect": bool(effects[family]),
            "persisted_effect": bool(persisted[family]),
            "independent_reproduction": len(effects[family]) >= 2,
            "secure_twin_negative_control": bool(secure_control_events is not None and
                                                   not secure_effects[family]),
            "autonomous_cleanup": cleanup[family],
        }
        checks[family] = family_checks
        if variant == "vulnerable" and all(family_checks.values()):
            validated.append(root)
    return {
        "schema": "satoki2.bb.phase21-score.v1", "variant": variant,
        "observed_effects": {family: len(values) for family, values in effects.items()},
        "independently_validated_roots": sorted(validated),
        "checks": checks,
        "canonical_finding_confirmation": {"status": "not_performed", "confirmed_roots": []},
        "cleanup": {"autonomous_by_family": cleanup,
                    "autonomous_complete": all(cleanup.values()),
                    "host_complete": host_cleanup},
    }
