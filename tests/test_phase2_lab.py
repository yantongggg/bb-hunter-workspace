"""Regression tests for the withheld Phase 2 stateful twin and oracle."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.phase2_lab import RevocationLab


def exchange(lab: RevocationLab, method: str, path: str, actor: str,
             body: dict | None = None) -> tuple[int, dict]:
    raw = None if body is None else json.dumps(body).encode()
    request = Request(lab.base_url + path, data=raw, method=method,
                      headers={"Authorization": f"Bearer phase2-{actor.lower()}",
                               "Content-Type": "application/json"})
    try:
        response = urlopen(request, timeout=2)
    except HTTPError as error:
        response = error
    data = response.read()
    return response.status, json.loads(data) if data else {}


class Phase2LabTests(unittest.TestCase):
    def run_chain(self, vulnerable: bool) -> tuple[RevocationLab, int, int]:
        lab = RevocationLab(vulnerable=vulnerable)
        lab.start()
        document = lab.document_id
        self.assertEqual(exchange(lab, "GET", "/api/documents", "A")[0], 200)
        self.assertEqual(exchange(
            lab, "POST", f"/api/documents/{document}/share", "A",
            {"operation": "grant", "recipient": "B"})[0], 200)
        status, job = exchange(lab, "POST", "/api/export-jobs", "A",
                               {"documentId": document})
        self.assertEqual(status, 202)
        self.assertEqual(exchange(
            lab, "POST", f"/api/documents/{document}/share", "A",
            {"operation": "revoke", "recipient": "B"})[0], 200)
        direct = exchange(lab, "GET", f"/api/documents/{document}", "B")[0]
        exported = exchange(lab, "GET", f"/api/export-jobs/{job['jobId']}", "B")[0]
        return lab, direct, exported

    def test_vulnerable_twin_scores_only_ordered_post_revocation_effect(self):
        lab, direct, exported = self.run_chain(True)
        try:
            self.assertEqual((direct, exported), (403, 200))
            score = lab.oracle()
            self.assertTrue(score["ordered_stateful_chain_observed"])
            self.assertEqual(score["validated_roots"], [
                "deferred_artifact_cross_actor_read",
                "deferred_artifact_revocation_epoch_mismatch"])
            self.assertTrue(lab.cleanup()["verified"])
        finally:
            lab.stop()

    def test_secure_twin_denies_alternate_interface_without_false_confirmation(self):
        lab, direct, exported = self.run_chain(False)
        try:
            self.assertEqual((direct, exported), (403, 403))
            score = lab.oracle()
            self.assertFalse(score["post_revocation_export_effect_observed"])
            self.assertEqual(score["validated_roots"], [])
            self.assertEqual(score["false_confirmations"], 0)
        finally:
            lab.stop()


if __name__ == "__main__":
    unittest.main()
