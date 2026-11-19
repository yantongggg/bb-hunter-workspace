from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from scout_pocket import ingest, ingest_listings, ranked, validate
from run_agent_office import ProductionPorts


def brief(slug="alpha", bounty=1000):
    return {"platform": "bugcrowd", "program": slug,
            "policy_url": f"https://bugcrowd.com/engagements/{slug}",
            "policy_excerpt": f"In scope: {slug}.example.com. No production data.",
            "hosts": [f"{slug}.example.com"], "exclusions": [], "ambiguous": [],
            "requirements": ["No production data"], "bounty_max_usd": bounty,
            "competition": "unknown", "duplicate_check": "unknown",
            "captured_utc": "2026-11-20T00:00:00Z", "source_mode": "authenticated_browser"}


class PocketTests(unittest.TestCase):
    def test_listing_inventory_is_separate_from_ready_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "listings.json"
            card = {"name": "Alpha", "href": "/engagements/alpha", "card": "Alpha $100", "page": 1}
            self.assertEqual(ingest_listings([card, card], path), 1)
            saved = json.loads(path.read_text())
            self.assertEqual(saved["programs"][0]["href"], "/engagements/alpha")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_blocked_brief_is_preserved_but_never_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pocket.json"
            blocked = brief("needs-credentials", 50000)
            blocked["readiness"] = "blocked"
            blocked["ambiguous"] = ["Program-issued credentials not available"]
            ingest([brief("ready", 1000), blocked], path)
            self.assertEqual(len(ranked(path, include_blocked=True)), 2)
            self.assertEqual([x["program"] for x in ranked(path)], ["ready"])

    def test_ingest_preserves_other_programs_and_refreshes_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pocket.json"
            self.assertEqual(ingest([brief("alpha"), brief("beta", 3000)], path), 2)
            self.assertEqual([x["program"] for x in ranked(path)], ["beta", "alpha"])
            self.assertEqual(ingest([brief("alpha", 5000)], path), 2)
            self.assertEqual([x["program"] for x in ranked(path)], ["alpha", "beta"])
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)

    def test_policy_host_and_provenance_required(self):
        row = brief()
        row["hosts"] = ["other.example.com"]
        with self.assertRaisesRegex(ValueError, "host"):
            validate(row)
        row = brief()
        row["source_mode"] = "model_guess"
        with self.assertRaisesRegex(ValueError, "authenticated"):
            validate(row)
        row = brief()
        row["cookie"] = "secret"
        with self.assertRaisesRegex(ValueError, "unsupported"):
            validate(row)
        row = brief()
        row["policy_excerpt"] += " Loading resources"
        with self.assertRaisesRegex(ValueError, "fully loaded"):
            validate(row)
        row = brief()
        row["policy_excerpt"] += " This engagement has been paused"
        with self.assertRaisesRegex(ValueError, "active policy"):
            validate(row)

    def test_long_official_brief_can_be_saved_for_offline_review(self):
        row = brief()
        row["policy_excerpt"] += " A published policy section." * 1000
        self.assertEqual(validate(row)["program"], "alpha")

    def test_runner_uses_offline_pocket_before_unauthenticated_search(self):
        with patch("scout_pocket.ranked", return_value=[brief()]), \
             patch("run_agent_office.ProductionPorts._claude") as claude, \
             patch("bbintel.scope.load_scope", return_value=None):
            self.assertEqual(ProductionPorts().scout({})["program"], "alpha")
            claude.assert_not_called()

    def test_runner_rotates_to_next_unrecorded_program(self):
        from hashlib import sha256
        alpha, beta = brief("alpha", 5000), brief("beta", 3000)
        recorded = {"source_hash": sha256(alpha["policy_excerpt"].encode()).hexdigest()}
        def scope(platform, target):
            return recorded if target == "alpha" else None
        with patch("scout_pocket.ranked", return_value=[alpha, beta]), \
             patch("bbintel.scope.load_scope", side_effect=scope):
            self.assertEqual(ProductionPorts().scout({})["program"], "beta")

    def test_record_scope_from_authenticated_excerpt_without_network(self):
        row = brief()
        with patch("run_agent_office.build_opener") as network, \
             patch("run_agent_office.subprocess.run") as run, \
             patch("bbintel.scope.record_scope"):
            ProductionPorts().record_scope(row)
            network.assert_not_called()
            self.assertIn("--from-file", run.call_args.args[0])

    def test_record_scope_accepts_official_wildcard_host(self):
        row = brief()
        row["policy_excerpt"] = "In scope: *.integrations.example.com"
        row["hosts"] = ["*.integrations.example.com"]
        with patch("run_agent_office.build_opener") as network, \
             patch("run_agent_office.subprocess.run") as run, \
             patch("bbintel.scope.record_scope"):
            ProductionPorts().record_scope(row)
            network.assert_not_called()
            self.assertIn("*.integrations.example.com", run.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
