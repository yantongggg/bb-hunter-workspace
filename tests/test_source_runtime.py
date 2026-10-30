import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.source_runtime import source_runtime_leads
from bbintel.surface import SurfaceCatalog


class SourceRuntimeTests(unittest.TestCase):
    def test_static_privileged_surface_becomes_a_prioritized_experiment_lead(self):
        catalog = SurfaceCatalog()
        catalog.add(
            "/api/catalog", methods=["GET"], source="openapi.json",
            source_type="openapi", confidence="inferred")
        admin = catalog.add(
            "/api/admin/export", methods=["GET"], source="routes.py:88",
            source_type="source", confidence="documented")

        leads = source_runtime_leads(catalog, attempted=[])

        self.assertEqual(leads[0]["endpoint"], admin["id"])
        self.assertEqual(leads[0]["method"], "GET")
        self.assertIn("privileged path", leads[0]["risk_signals"])
        self.assertEqual(leads[0]["claim_type"], "INFERRED")
        self.assertFalse(leads[0]["finding_evidence"])
        self.assertEqual(leads[0]["source_refs"][0]["source"], "routes.py:88")

    def test_attempted_operation_key_preserves_method(self):
        catalog = SurfaceCatalog()
        endpoint = catalog.add(
            "/api/admin/export", methods=["GET", "PATCH"], source="routes.py:88",
            source_type="source", confidence="documented")

        leads = source_runtime_leads(catalog, attempted=[{
            "endpoint": endpoint["id"], "method": "GET",
        }])

        self.assertEqual([(row["endpoint"], row["method"]) for row in leads],
                         [(endpoint["id"], "PATCH")])


if __name__ == "__main__":
    unittest.main()
