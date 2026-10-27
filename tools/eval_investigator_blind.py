#!/usr/bin/env python3
"""Narrow withheld HTTP evaluation; the investigator never imports this fixture."""
from __future__ import annotations

import json
import os
import secrets
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from bbintel import core
from bbintel.investigator import run_lab
from bbintel.scope import record_scope


def fixture(allow_cross: bool, ids: tuple[str, str]):
    class Handler(BaseHTTPRequestHandler):
        requests = 0

        def log_message(self, *_args):
            pass

        def do_GET(self):
            self.__class__.requests += 1
            actor = {"Bearer token-a": 1, "Bearer token-b": 2}.get(self.headers.get("Authorization"))
            if not actor:
                return self.reply(401, {"error": "auth"})
            if self.path == "/api/objects":
                return self.reply(200, {"data": [{"id": ids[actor - 1], "owner_id": actor}]})
            if self.path.startswith("/api/objects/"):
                ident = self.path.rsplit("/", 1)[-1]
                if ident not in ids:
                    return self.reply(404, {"error": "missing"})
                owner = ids.index(ident) + 1
                if owner != actor and not allow_cross:
                    return self.reply(404, {"error": "missing"})
                return self.reply(200, {"id": ident, "owner_id": owner, "amount": 40 + owner})
            return self.reply(404, {"error": "missing"})

        def reply(self, code, obj):
            raw = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
    return Handler


def trial(allow_cross: bool) -> dict:
    ids = (secrets.token_hex(6), secrets.token_hex(6))
    handler = fixture(allow_cross, ids)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="bb-blind-") as tmp, \
             patch.object(core, "ROOT", Path(tmp)), \
             patch.dict(os.environ, {"BLIND_A": "token-a", "BLIND_B": "token-b"}):
            target = Path(tmp) / "platforms/lab/withheld"
            target.mkdir(parents=True)
            (target / "target.json").write_text(json.dumps({"base_url": f"http://127.0.0.1:{server.server_port}",
                "lab": True, "discovery_path": "/api/objects", "detail_path_template": "/api/objects/{id}",
                "actors": {"A": {"token_env": "BLIND_A"}, "B": {"token_env": "BLIND_B"}}}))
            record_scope("lab", "withheld", {"source_kind": "local-lab", "retrieval_status": "recorded",
                "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
            result = run_lab("lab", "withheld", max_probes=8, validate=True)
            validated = sum(bool(row["confirmed"]) for row in result.get("validation_results", {}).values())
            return {"scenario": "vulnerable" if allow_cross else "secure", "candidates": len(result["candidates"]),
                "dead_ends": len(result["dead_ends"]), "executed_requests": handler.requests,
                "seconds": round(time.monotonic() - started, 3), "confirmed_lab_records": validated,
                "failed_controls": sum(len(row["failed_controls"]) for row in result.get("validation_results", {}).values()),
                "model_invocations": 0, "reproduced_chains": 0}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def main() -> None:
    results = [trial(False), trial(True)]
    positives = results[1]["candidates"]
    false_positives = results[0]["candidates"]
    print(json.dumps({"scenarios": results,
        "candidate_precision": positives / (positives + false_positives) if positives + false_positives else None,
        "candidate_recall_of_two_directions": positives / 2,
        "unique_vulnerable_root_causes_in_fixture": 1,
        "false_confirmations": results[0]["confirmed_lab_records"],
        "validated_lab_records": results[1]["confirmed_lab_records"],
        "distinct_vulnerable_root_causes": 1,
        "seconds_to_first_verified_record_upper_bound": results[1]["seconds"] if results[1]["confirmed_lab_records"] else None,
        "model_invocations": 0,
        "end_to_end_autonomy_rate": 0,
        "baseline_comparison": "not_run_under_equivalent_tool_budget",
        "limitation": "Narrow known route shape and owned-list fixture; no model-driven plan, baseline parity, or general discovery claim. Two confirmed directions share one root cause."}, indent=2))


if __name__ == "__main__":
    main()
