from __future__ import annotations

import unittest

from tools.ctf_evidence_gate import ProbeState, classify_evidence, probe_decision


class CTFEvidenceGateTests(unittest.TestCase):
    def test_platform_rejection_overrides_internal_checksum_consistency(self):
        status, reason = classify_evidence({
            "candidate_recovered": True,
            "checksum_consistent": True,
            "platform_checked": True,
            "platform_accepted": False,
        })
        self.assertEqual(status, "disproved")
        self.assertEqual(reason, "exact_platform_oracle_rejected")

    def test_candidate_format_is_not_verification(self):
        status, _ = classify_evidence({"candidate_recovered": True})
        self.assertEqual(status, "candidate_found")

    def test_platform_acceptance_is_strongest_oracle(self):
        status, _ = classify_evidence({
            "candidate_recovered": True,
            "platform_checked": True,
            "platform_accepted": True,
        })
        self.assertEqual(status, "platform_accepted")

    def test_manifest_blocks_redundant_broad_scan(self):
        decision, reason = probe_decision(
            ProbeState(service_manifest_observed=True), "broad_scan"
        )
        self.assertEqual(decision, "stop")
        self.assertEqual(reason, "reuse_observed_service_manifest")

    def test_malformed_budget_trips_circuit_breaker(self):
        decision, _ = probe_decision(
            ProbeState(consecutive_malformed=3), "targeted_probe"
        )
        self.assertEqual(decision, "stop")


if __name__ == "__main__":
    unittest.main()

