"""Check evaluator controls and do not treat candidates as findings."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WithheldEvaluationTests(unittest.TestCase):
    def test_secure_control_and_vulnerable_candidate_are_separated(self):
        result = subprocess.run([sys.executable, str(ROOT / "tools/eval_investigator_blind.py")],
                                cwd=ROOT, capture_output=True, text=True, timeout=15, check=True)
        report = json.loads(result.stdout)
        secure, vulnerable = report["scenarios"]
        self.assertEqual(secure["candidates"], 0)
        self.assertEqual(secure["dead_ends"], 2)
        self.assertEqual(vulnerable["candidates"], 2)
        self.assertEqual(report["validated_lab_records"], 2)
        self.assertEqual(report["false_confirmations"], 0)
        self.assertEqual(report["end_to_end_autonomy_rate"], 0)
