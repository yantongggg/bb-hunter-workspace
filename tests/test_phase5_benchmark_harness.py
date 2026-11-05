import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel import core
from bbintel.deterministic_research import DeterministicChainResearchPlanner
from bbintel.scope import record_scope
from bbintel.web_research import run_web_research
from eval_evidence_gap_phase5 import ResearchFixture


class Phase5HarnessTests(unittest.TestCase):
    def test_unseen_surfaces_and_credentials_pass_no_model_smoke(self):
        for scenario in ("benign_projection", "alternate_auth_failure"):
            fixture = ResearchFixture(scenario, 31000 + len(scenario))
            base = fixture.start()
            self.addCleanup(fixture.stop)
            with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)), \
                    patch.dict(os.environ, {"PHASE5_AUTH_A": fixture.tokens["A"],
                                             "PHASE5_AUTH_B": fixture.tokens["B"]}, clear=False):
                target_name = "smoke-" + scenario.replace("_", "-")
                target = Path(tmp) / "platforms/lab" / target_name
                target.mkdir(parents=True)
                core.write_json(target / "target.json", {"base_url": base, "lab": True,
                    "research_profile": "isolated_lab", "multi_step_research": True,
                    "entrypoints": ["/"], "actors": {
                        "A": {"auth": {"kind": "bearer", "env": "PHASE5_AUTH_A"}},
                        "B": {"auth": {"kind": "bearer", "env": "PHASE5_AUTH_B"}}}})
                record_scope("lab", target_name, {"source_kind": "harness-smoke",
                    "retrieval_status": "recorded", "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
                state = run_web_research("lab", target_name, max_experiments=3,
                    planner=DeterministicChainResearchPlanner(), validate=False, collaboration=False)
                serialized = json.dumps(state)
                self.assertTrue(all(token not in serialized for token in fixture.tokens.values()))
                self.assertGreaterEqual(len(state["surface_observations"]), 2)
                self.assertNotEqual(state.get("phase"), "interrupted")


if __name__ == "__main__":
    unittest.main()
