from __future__ import annotations

import hashlib
import pathlib
import tempfile
import unittest

from tools.bbintel.ctf_runtime import ProgressJournal, solve_request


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
    def test_model_tool_script_execution_records_candidate_without_self_verifying(self):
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
