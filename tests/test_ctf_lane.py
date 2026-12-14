from __future__ import annotations

import base64
import hashlib
import json
import pathlib
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta

from tools import ctf_lane


class CTFLaneTests(unittest.TestCase):
    def test_nested_archive_encoding_is_locally_verified_without_printing_candidate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "challenge.bin"
            inner = pathlib.Path(folder) / "inner.zip"
            with zipfile.ZipFile(inner, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("evidence.txt", base64.b64encode(b"CTF{synthetic-bb-lane}"))
            with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("nested/inner.zip", inner.read_bytes())
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            request = {"schema": ctf_lane.REQUEST_SCHEMA, "challenge_id": "fixture",
                       "run_id": "run-fixture", "lane": "bb-hunter",
                       "source_artifact_hashes": [digest],
                       "attachment_references": [str(source)]}
            output = root / "output"
            output.mkdir()
            result = ctf_lane.solve(request, output)
            self.assertEqual(result["verification_status"], "candidate_found")
            recorded_at = datetime.fromisoformat(result["recorded_at"].replace("Z", "+00:00"))
            self.assertEqual(recorded_at.utcoffset(), timedelta(0))
            self.assertTrue(result["recorded_at"].endswith("Z"))
            self.assertNotIn("synthetic-bb-lane", json.dumps(result))
            self.assertTrue(pathlib.Path(result["private_writeup_reference"]).is_file())

    def test_traversal_fails_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            source = root / "bad.zip"
            with zipfile.ZipFile(source, "w") as archive:
                archive.writestr("../outside", b"x")
            request = {"schema": ctf_lane.REQUEST_SCHEMA, "challenge_id": "fixture",
                       "run_id": "run-fixture", "lane": "bb-hunter",
                       "source_artifact_hashes": [hashlib.sha256(source.read_bytes()).hexdigest()],
                       "attachment_references": [str(source)]}
            output = root / "output"
            output.mkdir()
            with self.assertRaisesRegex(ValueError, "unsafe_archive_path"):
                ctf_lane.solve(request, output)


if __name__ == "__main__":
    unittest.main()
