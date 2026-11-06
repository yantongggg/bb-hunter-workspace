import unittest

from bbintel.dashboard import render_text


class ValidationDashboardTests(unittest.TestCase):
    def test_validation_center_keeps_reviewer_and_execution_status_separate(self):
        text = render_text({
            "utc": "2026-11-06T00:00:00Z",
            "targets": 0,
            "cases": 0,
            "runs": 0,
            "hypotheses": 0,
            "confirmed_findings": 0,
            "knowledge": {},
            "items": [],
            "validation_center": {
                "candidate_commit": "abc123",
                "manifest_integrity": {"status": "PASS"},
                "deepseek_evaluation": {"status": "BLOCKED", "recommendation": None},
                "claude_review": {"status": "PASS", "recommendation": "NO-GO"},
                "claude_retest": {"status": "FAIL"},
                "regression_results": {"status": "PASS"},
                "final_readiness_verdict": "NO-GO",
            },
        })
        self.assertIn("DeepSeek evaluation: BLOCKED", text)
        self.assertIn("Claude review: PASS", text)
        self.assertIn("Claude independent retest: FAIL", text)
        self.assertIn("Final readiness: NO-GO", text)
        self.assertIn("advisory", text)


if __name__ == "__main__":
    unittest.main()
