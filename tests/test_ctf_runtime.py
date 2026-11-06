from __future__ import annotations

import hashlib
import http.server
import json
import pathlib
import socketserver
import tempfile
import threading
import unittest
from unittest.mock import patch

from tools.bbintel.ctf_runtime import FixedTools, ProgressJournal, solve_request


def sandboxed_parser_output(argv, **_kwargs):
    """Stand-in for the containerised file/strings parsers; these tests exercise flow only."""
    return {"exit_code": 0, "output": "fixture parser output", "output_sha256": "0" * 64,
            "truncated": False}


hermetic_parsers = patch("tools.bbintel.ctf_runtime._bounded", side_effect=sandboxed_parser_output)


class _Provider:
    model_identifier = "fake-real-contract"

    def __init__(self):
        self.answers = [
            {"action": "tool", "tool": "strings", "input": "", "solve_py": "",
             "analysis": "inspect content", "tool_calls": []},
            {"action": "script", "tool": "", "input": "",
             "solve_py": "import json,sys\nprint(json.dumps({'candidate':'CTF{unit-runtime}'}))\n",
             "analysis": "emit derived candidate", "tool_calls": []},
        ]
        self.invocations = []

    def ask(self, prompt, schema, effort):
        self.invocations.append({"prompt": prompt, "effort": effort})
        return self.answers.pop(0), {"input_tokens": 10, "output_tokens": 3,
                                     "runtime_seconds": 0.01, "tool_calls": 0}


class CTFRuntimeTests(unittest.TestCase):
    def test_identical_failed_solver_is_not_executed_twice(self):
        class Provider:
            model_identifier = "fake-duplicate-script"

            def ask(self, prompt, schema, effort):
                return ({"action": "script", "tool": "", "input": "",
                         "solve_py": "import json\nprint(json.dumps({'candidate':'x'}))\n",
                         "analysis": "same script", "tool_calls": []},
                        {"input_tokens": 2, "output_tokens": 1,
                         "runtime_seconds": 0.01, "tool_calls": 0})

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "artifact"
            source.write_bytes(b"fixture")
            request = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "run_id": "run-duplicate", "lane": "bb-hunter",
                "category": "misc", "attachment_references": [str(source)],
                "source_artifact_hashes": [hashlib.sha256(source.read_bytes()).hexdigest()],
                "statement_reference": str(source),
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
            }
            executions = []

            def fail(script, artifacts, category):
                executions.append(script)
                return None, {"exit_code": None, "failure": "budget_exhausted"}

            result = solve_request(request, root / "output", provider=Provider(),
                                   script_executor=fail)
            self.assertEqual(len(executions), 1)
            self.assertEqual(result["failure_classification"], "duplicate_solver_suppressed")

    def test_misc_structure_exposes_bounded_png_text_without_optional_tools(self):
        import struct
        import zlib

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data +
                    struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))

        with tempfile.TemporaryDirectory() as folder:
            artifact = pathlib.Path(folder) / "fixture.png"
            artifact.write_bytes(b"\x89PNG\r\n\x1a\n" +
                                 chunk(b"tEXt", b"transport\x00ABCDEF") +
                                 chunk(b"IEND", b""))
            observed = FixedTools(artifact, "misc").call("structure", "")
            self.assertEqual(observed["format"], "png")
            self.assertEqual(observed["records"][0]["keyword"], "transport")
            self.assertEqual(observed["records"][0]["text"], "ABCDEF")

    @hermetic_parsers
    def test_fast_stops_repeated_inspection_instead_of_replanning(self, _parsers):
        class RepeatingProvider:
            model_identifier = "fake-repeat"

            def __init__(self):
                self.calls = 0

            def ask(self, prompt, schema, effort):
                self.calls += 1
                return ({"action": "tool", "tool": "strings", "input": "",
                         "solve_py": "", "analysis": "inspect again", "tool_calls": []},
                        {"input_tokens": 2, "output_tokens": 1,
                         "runtime_seconds": 0.01, "tool_calls": 0})

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "artifact"
            source.write_bytes(b"fixture")
            request = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "run_id": "run-repeat", "lane": "bb-hunter",
                "category": "misc", "attachment_references": [str(source)],
                "source_artifact_hashes": [hashlib.sha256(source.read_bytes()).hexdigest()],
                "statement_reference": str(source),
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
            }
            provider = RepeatingProvider()
            result = solve_request(request, root / "output", provider=provider)
            self.assertEqual(provider.calls, 2)
            self.assertEqual(result["failure_classification"], "evidence_stalled")
            self.assertEqual(result["progress_summary"]["research_planning_events"], 0)

    def test_pwn_remote_exchange_is_bounded_to_the_authorized_endpoint(self):
        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                self.request.sendall(b"ready> ")
                if self.request.recv(16) == b"PING":
                    self.request.sendall(b"CTF{tcp-fast}\n")

        class Provider:
            model_identifier = "fake-tcp-contract"

            def __init__(self):
                self.answers = [
                    {"action": "tool", "tool": "tcp_exchange",
                     "input": json.dumps({"send_hex": b"PING".hex(), "recv_bytes": 1024}),
                     "solve_py": "", "analysis": "bounded protocol exchange", "tool_calls": []},
                    {"action": "script", "tool": "", "input": "",
                     "solve_py": "import json\nprint(json.dumps({'input_hex':'50494e47'}))\n",
                     "analysis": "construct protocol input", "tool_calls": []},
                ]

            def ask(self, prompt, schema, effort):
                self.last_prompt = prompt
                return self.answers.pop(0), {"input_tokens": 5, "output_tokens": 2,
                                             "runtime_seconds": 0.01, "tool_calls": 0}

        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as folder:
                root = pathlib.Path(folder)
                statement = root / "statement.txt"
                statement.write_text("Interact with the authorized service.")
                endpoint = root / "endpoint.txt"
                endpoint.write_text(f"tcp://127.0.0.1:{server.server_address[1]}")
                request = {
                    "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                    "challenge_id": "fixture", "run_id": "run-tcp", "lane": "bb-hunter",
                    "category": "pwn", "attachment_references": [],
                    "source_artifact_hashes": [hashlib.sha256(statement.read_bytes()).hexdigest()],
                    "statement_reference": str(statement), "authorized_endpoint_present": True,
                    "endpoint_reference": str(endpoint),
                    "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
                }
                provider = Provider()
                result = solve_request(request, root / "output", provider=provider,
                                       script_executor=lambda script, artifacts, category:
                                       ({"input_hex": "50494e47"}, {"exit_code": 0}))
                self.assertEqual(result["verification_status"], "candidate_found")
                self.assertIn("CTF{tcp-fast}", provider.last_prompt)
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_candidate_is_persisted_before_optional_independent_verification(self):
        class Provider:
            model_identifier = "fake-verified"

            def ask(self, prompt, schema, effort):
                return ({"action": "script", "tool": "", "input": "",
                         "solve_py": "import json\nprint(json.dumps({'candidate':'CTF{verified}'}))\n",
                         "analysis": "direct", "tool_calls": []},
                        {"input_tokens": 3, "output_tokens": 2,
                         "runtime_seconds": 0.01, "tool_calls": 0})

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "artifact"
            source.write_bytes(b"fixture")
            output = root / "output"
            receipt = root / "grader-receipt.json"
            source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
            receipt.write_text(json.dumps({"status": "local_verified",
                                           "challenge_id": "fixture", "run_id": "run-verified",
                                           "source_artifact_hash": source_hash,
                                           "candidate_sha256": hashlib.sha256(
                                               b"CTF{verified}").hexdigest()}))
            receipt.chmod(0o600)
            request = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "run_id": "run-verified", "lane": "bb-hunter",
                "category": "misc", "attachment_references": [str(source)],
                "source_artifact_hashes": [source_hash],
                "statement_reference": str(source),
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
            }

            def verifier(candidate, artifacts, category):
                self.assertTrue(list(output.glob("candidate-*")))
                return {"status": "local_verified", "receipt_reference": str(receipt)}

            result = solve_request(request, output, provider=Provider(), verifier=verifier,
                                   script_executor=lambda script, artifacts, category:
                                   ({"candidate": "CTF{verified}"}, {"exit_code": 0}))
            self.assertEqual(result["candidate_status"], "FLAG_CANDIDATE")
            self.assertEqual(result["verification_status"], "local_verified")
            self.assertEqual(result["verification_receipt_reference"], str(receipt.resolve()))

    def test_deep_requires_a_documented_execution_blocker(self):
        class StopProvider:
            model_identifier = "fake-stop"

            def ask(self, prompt, schema, effort):
                return ({"action": "stop", "tool": "", "input": "", "solve_py": "",
                         "analysis": "stop", "tool_calls": []},
                        {"input_tokens": 1, "output_tokens": 1,
                         "runtime_seconds": 0.01, "tool_calls": 0})

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "artifact"
            source.write_bytes(b"fixture")
            base = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "lane": "bb-hunter", "category": "misc",
                "source_artifact_hashes": [hashlib.sha256(source.read_bytes()).hexdigest()],
                "attachment_references": [str(source)], "statement_reference": str(source),
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "deep"},
            }
            ungrounded = solve_request({**base, "run_id": "run-ungrounded"}, root / "one",
                                       provider=StopProvider())
            grounded = solve_request({**base, "run_id": "run-grounded",
                                      "deep_mode_reason": "solver_failed"}, root / "two",
                                     provider=StopProvider())
            self.assertEqual(ungrounded["strategy"], "fast")
            self.assertEqual(grounded["strategy"], "deep")
            self.assertEqual(grounded["deep_mode_reason"], "solver_failed")

    def test_web_without_attachments_can_use_only_the_authorized_endpoint(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = b"clue=CTF{web-fast}"
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        class Provider:
            model_identifier = "fake-web-contract"

            def __init__(self):
                self.answers = [
                    {"action": "tool", "tool": "http_request",
                     "input": json.dumps({"method": "GET", "path": "/"}), "solve_py": "",
                     "analysis": "request authorized root", "tool_calls": []},
                    {"action": "script", "tool": "", "input": "",
                     "solve_py": "import json\nprint(json.dumps({'candidate':'CTF{web-fast}'}))\n",
                     "analysis": "recover response candidate", "tool_calls": []},
                ]

            def ask(self, prompt, schema, effort):
                self.last_prompt = prompt
                return self.answers.pop(0), {"input_tokens": 5, "output_tokens": 2,
                                             "runtime_seconds": 0.01, "tool_calls": 0}

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as folder:
                root = pathlib.Path(folder)
                statement = root / "statement.txt"
                statement.write_text("Recover the message from the authorized service.")
                endpoint = root / "endpoint.txt"
                endpoint.write_text(f"http://127.0.0.1:{server.server_port}")
                request = {
                    "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                    "challenge_id": "fixture", "run_id": "run-web", "lane": "bb-hunter",
                    "category": "web", "attachment_references": [],
                    "source_artifact_hashes": [hashlib.sha256(statement.read_bytes()).hexdigest()],
                    "statement_reference": str(statement), "authorized_endpoint_present": True,
                    "endpoint_reference": str(endpoint),
                    "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
                }
                provider = Provider()
                result = solve_request(request, root / "output", provider=provider,
                                       script_executor=lambda script, artifacts, category:
                                       ({"candidate": "CTF{web-fast}"}, {"exit_code": 0}))
                self.assertEqual(result["verification_status"], "candidate_found")
                self.assertIn("CTF{web-fast}", provider.last_prompt)
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_solver_receives_all_verified_attachments(self):
        class Provider:
            model_identifier = "fake-multi-attachment"

            def ask(self, prompt, schema, effort):
                self.prompt = prompt
                return ({"action": "script", "tool": "", "input": "",
                         "solve_py": "import json,sys\nassert len(sys.argv) == 4\nprint(json.dumps({'input_hex':'41'}))\n",
                         "analysis": "use binary libc and loader", "tool_calls": []},
                        {"input_tokens": 5, "output_tokens": 2,
                         "runtime_seconds": 0.01, "tool_calls": 0})

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            attachments = []
            for name, data in (("chall", b"ELF"), ("libc.so.6", b"LIBC"), ("ld.so", b"LD")):
                path = root / name
                path.write_bytes(data)
                attachments.append(path)
            request = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "run_id": "run-multi", "lane": "bb-hunter",
                "category": "pwn", "attachment_references": [str(path) for path in attachments],
                "source_artifact_hashes": [hashlib.sha256(path.read_bytes()).hexdigest()
                                           for path in attachments],
                "statement_reference": str(attachments[0]),
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
            }
            received = []
            provider = Provider()

            def execute(script, artifacts, category):
                received.extend(artifacts)
                return {"input_hex": "41"}, {"exit_code": 0}

            result = solve_request(request, root / "output", provider=provider,
                                   script_executor=execute)
            self.assertEqual(result["verification_status"], "candidate_found")
            self.assertEqual(received, [path.resolve() for path in attachments])
            self.assertIn("Attachment 3", provider.prompt)

    @hermetic_parsers
    def test_fast_batches_bounded_inspection_before_the_next_model_call(self, _parsers):
        class BatchProvider:
            model_identifier = "fake-batch-contract"

            def __init__(self):
                self.answers = [
                    {"action": "tool", "tool": "", "input": "", "solve_py": "",
                     "analysis": "bounded initial inspection",
                     "tool_calls": [{"tool": "file", "input": ""},
                                    {"tool": "strings", "input": ""}]},
                    {"action": "script", "tool": "", "input": "",
                     "solve_py": "import json\nprint(json.dumps({'candidate':'CTF{batch}'}))\n",
                     "analysis": "derive now", "tool_calls": []},
                ]
                self.calls = 0

            def ask(self, prompt, schema, effort):
                self.calls += 1
                return self.answers.pop(0), {"input_tokens": 4, "output_tokens": 2,
                                             "runtime_seconds": 0.01, "tool_calls": 0}

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "artifact.bin"
            source.write_bytes(b"CTF batch inspection fixture")
            request = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "run_id": "run-batch", "lane": "bb-hunter",
                "category": "misc",
                "source_artifact_hashes": [hashlib.sha256(source.read_bytes()).hexdigest()],
                "attachment_references": [str(source)], "statement_reference": str(source),
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
            }
            provider = BatchProvider()
            result = solve_request(request, root / "output", provider=provider,
                                   script_executor=lambda script, artifact, category:
                                   ({"candidate": "CTF{batch}"}, {"exit_code": 0}))
            self.assertEqual(result["verification_status"], "candidate_found")
            self.assertEqual(provider.calls, 2)
            self.assertEqual(result["progress_summary"]["tool_calls"], 2)

    def test_fast_is_default_and_hands_off_executed_candidate_without_research_planning(self):
        class ImmediateProvider:
            model_identifier = "fake-fast-contract"

            def __init__(self):
                self.calls = 0

            def ask(self, prompt, schema, effort):
                self.calls += 1
                self.prompt = prompt
                return ({"action": "script", "tool": "", "input": "",
                         "solve_py": "import json\nprint(json.dumps({'candidate':'CTF{fast}'}))\n",
                         "analysis": "direct derivation", "tool_calls": []},
                        {"input_tokens": 5, "output_tokens": 2,
                         "runtime_seconds": 0.01, "tool_calls": 0})

        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "artifact.bin"
            source.write_bytes(b"direct fixture")
            request = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "run_id": "run-fast", "lane": "bb-hunter",
                "mode": "single_solver", "category": "misc",
                "source_artifact_hashes": [hashlib.sha256(source.read_bytes()).hexdigest()],
                "attachment_references": [str(source)], "statement_reference": str(source),
                "authorized_endpoint_present": False, "endpoint_reference": None,
                "evidence_packet_references": [], "automatic_submission": False,
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast"},
            }
            provider = ImmediateProvider()
            result = solve_request(request, root / "output", provider=provider,
                                   script_executor=lambda script, artifact, category:
                                   ({"candidate": "CTF{fast}"}, {"exit_code": 0}))
            events = [json.loads(line)["type"] for line in
                      pathlib.Path(result["progress_reference"]).read_text().splitlines()]
            self.assertEqual(provider.calls, 1)
            self.assertEqual(result["strategy"], "fast")
            self.assertEqual(result["candidate_status"], "FLAG_CANDIDATE")
            self.assertTrue(pathlib.Path(result["candidate_reference"]).is_file())
            self.assertNotIn("planning", events)
            self.assertNotIn("replan", events)
            self.assertIn("execute a solver as soon as it is ready", provider.prompt)

    @hermetic_parsers
    def test_model_tool_script_execution_records_candidate_without_self_verifying(self, _parsers):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "artifact.bin"
            source.write_bytes(b"opaque input")
            output = root / "output"
            request = {
                "schema": "satoki2.ctf-lane-request.v1", "competition_mode": True,
                "challenge_id": "fixture", "run_id": "run-fixture", "lane": "bb-hunter",
                "mode": "single_solver", "category": "misc",
                "source_artifact_hashes": [hashlib.sha256(source.read_bytes()).hexdigest()],
                "attachment_references": [str(source)], "statement_reference": str(source),
                "authorized_endpoint_present": False, "endpoint_reference": None,
                "evidence_packet_references": [],
                "budget": {"wall_seconds": 30, "tokens": 1000, "mode": "fast",
                           "first_action_seconds": 60, "first_experiment_seconds": 180,
                           "evidence_stall_seconds": 480},
                "automatic_submission": False,
            }
            result = solve_request(request, output, provider=_Provider(),
                                   script_executor=lambda script, artifact, category:
                                   ({"candidate": "CTF{unit-runtime}"}, {"exit_code": 0}))
            self.assertEqual(result["verification_status"], "candidate_found")
            self.assertIsNotNone(result["candidate_script_reference"])
            self.assertFalse(result["platform_accepted"])
            self.assertGreaterEqual(result["tokens"], 13)
            self.assertTrue(pathlib.Path(result["progress_reference"]).is_file())

    def test_missing_input_returns_specific_blocker_without_model_call(self):
        with tempfile.TemporaryDirectory() as folder:
            result = solve_request({"schema": "satoki2.ctf-lane-request.v1",
                                    "competition_mode": True, "challenge_id": "fixture",
                                    "run_id": "run-fixture", "lane": "bb-hunter",
                                    "category": "reverse", "attachment_references": [],
                                    "statement_reference": "", "source_artifact_hashes": []},
                                   pathlib.Path(folder), provider=_Provider())
            self.assertEqual(result["failure_classification"], "blocked_missing_input")
            self.assertEqual(result["verification_status"], "infrastructure_blocked")

    def test_resumed_journal_suppresses_prior_action(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            initial = ProgressJournal(root / "initial.jsonl")
            initial.record("tool_invocation", {"tool": "strings", "input_sha256": "a" * 64})
            resumed = ProgressJournal(root / "resumed.jsonl", prior_reference=initial.path)
            event = resumed.record("tool_invocation", {"tool": "strings",
                                                        "input_sha256": "a" * 64})
            self.assertTrue(event["duplicate"])
            self.assertEqual(resumed.summary()["resumed_prior_events"], 1)


if __name__ == "__main__":
    unittest.main()
