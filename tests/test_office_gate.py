from __future__ import annotations

import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from office_gate import delivery_gate


def ready():
    package = {
        "target": {"program": "example", "asset": "app.example", "path": "/account",
                   "bug_class": "authz", "method": "GET"},
        "policy": {"record_id": "scope-1", "current": True, "program": "example",
                   "ambiguous": [], "allowed": {"asset": ["app.example"],
                   "path": ["/account"], "bug_class": ["authz"], "method": ["GET"]},
                   "excluded": {}},
        "evidence": {"replayable_poc": "poc-1", "baseline": "run-a",
                     "negative_control": "run-b", "linked_effect": "run-c",
                     "evidence_gate_passed": True},
        "visual": {"screenshot": {"artifact_ref": "redacted.png", "redacted": True,
                                  "claude_check_passed": True}},
        "review": {"receipt_id": "review-1", "independent": True,
                   "reviewer_id": "deepseek", "hunter_id": "claude",
                   "severity": "P2", "program_scale": "example",
                   "program_class_allowed": True},
        "cleanup_resolved": True, "submitted_before": False,
    }
    mission = {"submit_external": True, "submit_programs": ["example"]}
    return package, mission


class GateTests(unittest.TestCase):
    def test_complete_package_requires_exact_submit_grant(self):
        package, mission = ready()
        self.assertTrue(delivery_gate(package, mission).allow)
        mission["submit_external"] = False
        self.assertEqual(delivery_gate(package, mission).missing, ("submit_external_grant",))

    def test_every_missing_check_denies(self):
        changes = [
            ("current_program_policy", lambda p: p["policy"].update(current=False)),
            ("current_program_policy", lambda p: p["target"].update(path="/excluded")),
            ("replayable_poc", lambda p: p["evidence"].update(replayable_poc="")),
            ("baseline", lambda p: p["evidence"].update(baseline="")),
            ("negative_control", lambda p: p["evidence"].update(negative_control="")),
            ("linked_effect", lambda p: p["evidence"].update(linked_effect="")),
            ("evidence_gate", lambda p: p["evidence"].update(evidence_gate_passed=False)),
            ("visual_or_equivalent_proof", lambda p: p["visual"].clear()),
            ("independent_review", lambda p: p["review"].update(receipt_id="")),
            ("program_severity", lambda p: p["review"].update(severity="P3")),
            ("program_severity", lambda p: p["review"].update(program_class_allowed=False)),
            ("cleanup_resolved", lambda p: (p["target"].update(bug_class="ssrf"),
                                             p.update(cleanup_resolved=False))),
            ("not_previously_submitted", lambda p: p.update(submitted_before=True)),
        ]
        for expected, change in changes:
            package, mission = ready()
            change(package)
            with self.subTest(expected=expected):
                self.assertIn(expected, delivery_gate(package, mission).missing)
                self.assertFalse(delivery_gate(package, mission).allow)

    def test_documented_nonvisual_effect_is_allowed(self):
        package, mission = ready()
        package["visual"] = {"nonvisual": {"reason": "API-only persisted effect",
                                            "replayable_evidence_ref": "run-c"}}
        self.assertTrue(delivery_gate(package, mission).allow)

    def test_gate_does_not_modify_inputs(self):
        package, mission = ready()
        original = deepcopy((package, mission))
        delivery_gate(package, mission)
        self.assertEqual((package, mission), original)


if __name__ == "__main__":
    unittest.main()
