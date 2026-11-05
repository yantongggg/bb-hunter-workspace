import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.agent_runner import CodexChainResearchPlanner, CodexEvidenceGapResearchPlanner
from bbintel.evidence_gap import build_evidence_gap_frontier
from bbintel.surface import SurfaceCatalog
from bbintel.observations import ObservationGraph


def context(route="/v9/parcels/{parcelKey}", field="parcelKey"):
    return {
        "identities": [{"actor": "owner", "kind": "test"},
                       {"actor": "peer", "kind": "test"}],
        "endpoints": [
            {"id": "ep-list", "path_template": "/v9/parcels", "methods": ["GET"],
             "path_slots": [], "observations": [{"method": "GET", "status": 200}]},
            {"id": "ep-observe", "path_template": route, "methods": ["GET"],
             "path_slots": [field], "observations": []},
            {"id": "ep-write", "path_template": route, "methods": ["POST"],
             "path_slots": [field], "observations": []},
        ],
        "observation_graph": {"resources": [{
            "handle": "ref-unseen-41", "field": field,
            "associated_actors": ["owner"], "seen_by": ["owner"],
        }]},
        "recent_decisions": [{"action": "experiment", "observation": {"status": 202}}],
        "attempted_experiments": [],
    }


class EvidenceGapTests(unittest.TestCase):
    def test_ranks_catalog_bound_controls_without_route_vocabulary(self):
        frontier = build_evidence_gap_frontier(context())
        rows = frontier["ranked_catalog_opportunities"]
        self.assertTrue(rows)
        self.assertTrue(all(row["endpoint"] != "ep-write" for row in rows))
        self.assertEqual({row["actor"] for row in rows if row["endpoint"] == "ep-observe"},
                         {"owner", "peer"})
        self.assertTrue(all(row["resource_refs"] == ["ref-unseen-41"]
                            for row in rows if row["endpoint"] == "ep-observe"))
        self.assertIn("response_observed_but_independent_state_or_effect_not_yet_bound",
                      frontier["proof_gaps"])

    def test_generalizes_to_different_route_and_suppresses_exact_attempt(self):
        value = context("/internal/cases/{caseNonce}", "caseNonce")
        value["attempted_experiments"] = [{"endpoint": "ep-observe", "method": "GET",
                                             "actor": "owner", "resource_refs": ["ref-unseen-41"]}]
        rows = build_evidence_gap_frontier(value)["ranked_catalog_opportunities"]
        self.assertFalse(any(row["endpoint"] == "ep-observe" and row["actor"] == "owner"
                             for row in rows))
        self.assertTrue(any(row["endpoint"] == "ep-observe" and row["actor"] == "peer"
                            for row in rows))

    def test_feature_is_opt_in_and_does_not_change_evidence_gate(self):
        self.assertFalse(getattr(CodexChainResearchPlanner(timeout=1),
                                 "evidence_gap_enabled", False))
        self.assertTrue(CodexEvidenceGapResearchPlanner(timeout=1).evidence_gap_enabled)

    def test_surface_catalog_does_not_hide_unseen_version_or_service_routes(self):
        catalog = SurfaceCatalog()
        self.assertIsNotNone(catalog.add('/v8/parcels/{parcelKey}', methods=['GET'],
                                         source='fixture', source_type='javascript'))
        self.assertIsNotNone(catalog.add('/service/cases/{caseNonce}', methods=['GET'],
                                         source='fixture', source_type='javascript'))
        self.assertIsNone(catalog.add('/assets/app.js', methods=['GET'],
                                      source='fixture', source_type='javascript'))

    def test_observation_graph_retains_opaque_route_keys_but_not_secrets(self):
        graph = ObservationGraph()
        observation = graph.observe(actor='A', endpoint_id='ep-list', method='GET',
            path='/service/cases', status=200,
            response_text='{"caseNonce":"CASE-41","parcelKey":"PARCEL-8","apiKey":"never-store"}',
            request_key='fixture')
        self.assertEqual(len(observation['resource_handles']), 2)
        self.assertEqual({row['field'] for row in graph.resources.values()},
                         {'caseNonce', 'parcelKey'})


if __name__ == "__main__":
    unittest.main()
