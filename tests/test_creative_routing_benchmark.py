import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.routing_benchmark import run_frozen_routing_benchmark


class CreativeRoutingBenchmarkTests(unittest.TestCase):
    def test_frozen_blind_comparison_requires_independent_reproduction(self):
        result = run_frozen_routing_benchmark(ROOT / "benchmarks" / "creative_routing_v1")

        self.assertTrue(result["selection_before_oracle_load"])
        self.assertEqual(result["decision"], "GO")
        legacy = result["results"]["A_legacy_ranking"]
        soft = result["results"]["B_soft_routing"]
        contextual = result["results"]["C_soft_routing_context_kb"]
        self.assertGreater(soft["novel_root_recall"], legacy["novel_root_recall"])
        self.assertGreater(contextual["validated_root_causes"], legacy["validated_root_causes"])
        self.assertEqual(contextual["false_confirmations"], 0)
        self.assertTrue(contextual["cleanup_complete"])
        self.assertGreater(len(contextual["new_roots_missed_by_baseline"]), 0)


if __name__ == "__main__":
    unittest.main()
