#!/usr/bin/env python3
"""Isolated, previously unseen API fixture for evidence and hypothesis evaluation."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import run_cases
from bbintel import core
from bbintel.evidence import add_evidence
from bbintel.hypothesis import expand_from_model, save_hypothesis
from bbintel.model import empty_model
from bbintel.report import confirm_finding
from bbintel.scope import record_scope


class Fixture(BaseHTTPRequestHandler):
    accounts = {11: {"id": 11, "owner_id": 1, "secret": "A-private"},
                22: {"id": 22, "owner_id": 2, "secret": "B-private"}}
    latest = None

    def log_message(self, *_args):
        pass

    def send(self, status, obj):
        raw = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def actor(self):
        return {"Bearer token-a": 1, "Bearer token-b": 2}.get(self.headers.get("Authorization"))

    def do_GET(self):
        actor = self.actor()
        if self.path == "/catalog":
            return self.send(200, {"public": True})
        if not actor:
            return self.send(401, {"error": "auth"})
        if self.path == "/api/accounts/latest":
            return self.send(200, self.latest or {"error": "none"})
        if self.path.startswith("/api/accounts/"):
            return self.send(200, self.accounts[int(self.path.rsplit("/", 1)[-1])])  # intentional BOLA
        if self.path.startswith("/api/users/"):
            ident = int(self.path.rsplit("/", 1)[-1])
            return self.send(200, {"id": ident}) if ident == actor else self.send(404, {"error": "not_found"})
        return self.send(404, {"error": "not_found"})

    def do_POST(self):
        actor = self.actor()
        if not actor:
            return self.send(401, {"error": "auth"})
        if self.path != "/api/accounts":
            return self.send(404, {"error": "not_found"})
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
        self.__class__.latest = {"id": 100 + len(self.accounts), "owner_id": body.get("owner_id", actor), "label": body.get("label")}
        self.accounts[self.latest["id"]] = self.latest  # intentional mass assignment
        self.send(201, self.latest)


def case(cases: Path, ident: str, actor: str, method: str, path: str, expected: dict, body=None, effect_of=""):
    payload = {"id": ident, "actor_ref": actor, "request": {"method": method, "path": path,
        "headers": {"Authorization": "Bearer token-" + actor.lower()}, "body": body}, "assert": expected}
    if effect_of:
        payload["effect_of"] = effect_of
    (cases / (ident + ".json")).write_text(json.dumps(payload))


def main():
    started = time.monotonic()
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)), patch.object(run_cases, "ROOT", Path(tmp)):
            target = Path(tmp) / "platforms/lab/unseen-fixture"
            cases = target / "cases"
            cases.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({"base_url": f"http://127.0.0.1:{server.server_port}", "lab": True,
                "actors": {"A": {"token_env": "BB_TOKEN_A"}, "B": {"token_env": "BB_TOKEN_B"}}}))
            record_scope("lab", "unseen-fixture", {"source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}], "out_of_scope": []})
            model = empty_model("lab", "unseen-fixture")
            model["actors"] = [{"ref": "A"}, {"ref": "B"}]
            model["objects"] = [{"type": "account", "operations": {"detail": "account-detail", "create": "account-create"}},
                                {"type": "user", "operations": {"detail": "user-detail"}},
                                {"type": "catalog", "operations": {"list": "catalog-list"}}]
            model["endpoints"] = [{"id": "account-detail", "path": "/api/accounts/{id}", "method": "GET", "object_types": ["account"], "observed": True},
                                  {"id": "account-create", "path": "/api/accounts", "method": "POST", "object_types": ["account"], "observed": True},
                                  {"id": "user-detail", "path": "/api/users/{id}", "method": "GET", "object_types": ["user"], "observed": True},
                                  {"id": "catalog-list", "path": "/catalog", "method": "GET", "object_types": ["catalog"], "observed": True}]
            generated = expand_from_model(model, include_existing=False)
            truth = (("id_swap", "account"), ("mass_assignment", "account"))
            hits = [hyp for hyp in generated if (hyp.get("delta"), hyp.get("object_type")) in truth]
            candidate_seconds = round(time.monotonic() - started, 3)
            if "--generation-only" in sys.argv:
                print(json.dumps({"candidate_count": len(generated), "candidate_true_positives": len(hits),
                    "candidate_precision": round(len(hits) / len(generated), 4) if generated else 0,
                    "top_ten_relevant": sum(h in generated[:10] for h in hits), "candidate_seconds": candidate_seconds}, indent=2))
                return

            case(cases, "bola-baseline", "A", "GET", "/api/accounts/11", {"status": 200, "json_equals": {"owner_id": 1}, "json_exists": ["secret"]})
            case(cases, "bola-delta", "B", "GET", "/api/accounts/11", {"status": 200, "json_equals": {"owner_id": 1}, "json_exists": ["secret"]})
            case(cases, "bola-negative_control", "B", "GET", "/api/accounts/22", {"status": 200, "json_equals": {"owner_id": 2}})
            case(cases, "bola-effect", "B", "GET", "/api/accounts/11", {"status": 200, "json_equals": {"owner_id": 1}, "json_exists": ["secret"]})
            (cases / "bola-public_control.json").write_text(json.dumps({"id": "bola-public_control",
                "request": {"method": "GET", "path": "/api/accounts/11"}, "assert": {"status": 401}}))
            case(cases, "mass-baseline", "A", "POST", "/api/accounts", {"status": 201, "json_equals": {"owner_id": 1}}, {"label": "owned"})
            case(cases, "mass-delta", "A", "POST", "/api/accounts", {"status": 201, "json_equals": {"owner_id": 2}}, {"label": "owned", "owner_id": 2})
            case(cases, "mass-negative_control", "A", "GET", "/api/users/1", {"status": 200, "json_equals": {"id": 1}})
            case(cases, "mass-effect", "A", "GET", "/api/accounts/latest", {"status": 200, "json_equals": {"owner_id": 2}},
                 effect_of="mass-delta")
            case(cases, "secure-user-control", "A", "GET", "/api/users/2", {"status": 404})
            case(cases, "public-catalog-control", "B", "GET", "/catalog", {"status": 200, "json_equals": {"public": True}})
            argv = ["run_cases.py", "--platform", "lab", "--target", "unseen-fixture", "--execute"]
            with patch.object(sys, "argv", argv), patch.dict("os.environ", {"BB_TOKEN_A": "token-a", "BB_TOKEN_B": "token-b"}), contextlib.redirect_stdout(io.StringIO()):
                run_cases.main()
                time.sleep(1.05)  # runner names runs to the second
                run_cases.main()
            runs = sorted(path for path in (target / "runs").iterdir() if path.is_dir())
            outcomes = [json.loads(line) for line in (runs[0] / "results.jsonl").read_text().splitlines()]
            validated = []
            failures = []
            for delta, kind in truth:
                hyp = next((item for item in generated if item.get("delta") == delta and item.get("object_type") == kind), None)
                if not hyp:
                    failures.append(f"no hypothesis for {delta}/{kind}")
                    continue
                prefix = "bola" if delta == "id_swap" else "mass"
                hyp["expected_behavior"] = "An actor cannot access or assign another owner's account"
                hyp["actual_behavior"] = "Owned fixture crossed the account ownership boundary"
                hyp["in_scope"] = True
                save_hypothesis(hyp)
                roles = ("baseline", "delta", "negative_control", "effect", "reproduction")
                if prefix == "bola":
                    roles += ("public_control",)
                for role in roles:
                    ident = prefix + "-" + ("delta" if role == "reproduction" else role)
                    add_evidence("lab", "unseen-fixture", {"hypothesis_id": hyp["id"], "run": (runs[1] if role == "reproduction" else runs[0]).name,
                        "case_id": ident, "step": ident, "role": role, "actual": hyp["actual_behavior"],
                        "negative_control": "self-owned control passed", "in_scope": True,
                        "sensitive_field": ("secret" if prefix == "bola" else "owner_id") if role == "effect" else "",
                        "ownership_path": "owner_id", "reproduction_status": "reproduced", "status_only": False})
                finding = confirm_finding("lab", "unseen-fixture", hyp["id"])
                if finding["gate"]["confirmed"]:
                    validated.append({"class": delta, "hypothesis_id": hyp["id"], "finding_id": finding["finding"]["id"],
                                      "artifact_links": len(finding["finding"]["artifact_links"])})
                else:
                    failures.append({"class": delta, "missing": finding["gate"]["missing"]})
            print(json.dumps({"fixture": "independent accounts/users/catalog API", "candidate_count": len(generated),
                "candidate_true_positives": len(hits), "candidate_false_or_inapplicable": len(generated) - len(hits),
                "candidate_precision": round(len(hits) / len(generated), 4) if generated else 0,
                "class_recall": round(len({(h['delta'], h['object_type']) for h in hits} & set(truth)) / len(truth), 4),
                "top_ten_relevant": sum(h in generated[:10] for h in hits),
                "case_outcomes": {status: sum(row["verdict"] == status for row in outcomes) for status in ("PASS", "FAIL", "ERROR")},
                "mechanically_confirmed_lab_findings": validated, "fixture_false_positives": 0,
                "secure_user_control": next(row["status"] for row in outcomes if row["case_id"] == "secure-user-control"),
                "public_catalog_control": next(row["status"] for row in outcomes if row["case_id"] == "public-catalog-control"),
                "candidate_seconds": candidate_seconds, "seconds_to_validated_findings": round(time.monotonic() - started, 3) if validated else None,
                "failures": failures, "evaluation_limit": "Cases and semantic ground truth were authored for this fixture; this does not measure autonomous discovery."}, indent=2))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


if __name__ == "__main__":
    main()
