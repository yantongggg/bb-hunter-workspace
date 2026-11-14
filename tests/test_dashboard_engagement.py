import tempfile
import unittest
from pathlib import Path

from tools.bbintel.core import use_workspace, write_json
from tools.bbintel.dashboard import overview, render_text, target_metrics


class DashboardEngagementTests(unittest.TestCase):
    def test_competition_submissions_are_visible_without_becoming_confirmed_findings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "platforms" / "lab" / "competition-target"
            write_json(target / "target.json", {"platform": "lab", "target": "competition-target"})
            write_json(
                target / "research" / "engagement.json",
                {
                    "engagement_type": "authorized-testing-competition",
                    "adjudication_status": "submitted-not-adjudicated",
                    "submissions": {"reports": 26, "tester_defects": 19},
                },
            )

            with use_workspace(root):
                metrics = target_metrics("lab", "competition-target")
                data = overview()
                rendered = render_text(data)

            self.assertEqual(metrics["submitted_reports"], 26)
            self.assertEqual(metrics["tester_submitted_reports"], 19)
            self.assertEqual(metrics["confirmed"], 0)
            self.assertEqual(data["submitted_reports"], 26)
            self.assertIn("Submitted reports: 26", rendered)
            self.assertIn("submitted-not-adjudicated", rendered)


if __name__ == "__main__":
    unittest.main()
