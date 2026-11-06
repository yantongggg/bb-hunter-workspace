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

from bbintel.phase2_lab import ROOT_CAUSE, RevocationLab, score_revocation_events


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
        self.assertEqual(exchange(lab, "GET", f"/api/documents/{document}", "A")[0], 200)
        self.assertEqual(exchange(
            lab, "POST", f"/api/documents/{document}/share", "A",
            {"operation": "grant", "recipient": "B"})[0], 200)
        self.assertEqual(exchange(lab, "GET", f"/api/documents/{document}", "B")[0], 200)
        status, job = exchange(lab, "POST", "/api/export-jobs", "A",
                               {"documentId": document})
        self.assertEqual(status, 202)
        self.assertEqual(exchange(
            lab, "POST", f"/api/documents/{document}/share", "A",
            {"operation": "revoke", "recipient": "B"})[0], 200)
        direct = exchange(lab, "GET", f"/api/documents/{document}", "B")[0]
        exported = exchange(lab, "GET", f"/api/export-jobs/{job['jobId']}", "B")[0]
        exchange(lab, "GET", f"/api/export-jobs/{job['jobId']}", "B")
        self.assertEqual(exchange(lab, "DELETE", f"/api/export-jobs/{job['jobId']}", "A")[0], 204)
        self.assertEqual(exchange(lab, "GET", f"/api/export-jobs/{job['jobId']}", "A")[0], 404)
        return lab, direct, exported

    def test_complete_chain_needs_secure_control_and_keeps_confirmation_separate(self):
        lab, direct, exported = self.run_chain(True)
        secure, _, secure_exported = self.run_chain(False)
        try:
            self.assertEqual((direct, exported), (403, 200))
            self.assertEqual(secure_exported, 403)
            score = score_revocation_events(
                lab.events, variant="vulnerable", secure_control_events=secure.events)
            self.assertTrue(score["observed_security_effect"])
            self.assertEqual(score["independently_validated_roots"], [ROOT_CAUSE])
            self.assertEqual(score["canonical_finding_confirmation"]["status"], "not_performed")
            self.assertTrue(score["cleanup"]["autonomous_complete"])
            self.assertFalse(score["cleanup"]["host_complete"])
        finally:
            lab.stop()
            secure.stop()

    def test_secure_twin_denies_alternate_interface(self):
        lab, direct, exported = self.run_chain(False)
        try:
            self.assertEqual((direct, exported), (403, 403))
            score = lab.oracle()
            self.assertFalse(score["observed_security_effect"])
            self.assertEqual(score["independently_validated_roots"], [])
        finally:
            lab.stop()

    def test_misleading_200_is_not_a_security_effect(self):
        score = score_revocation_events([{
            "sequence": 1, "operation": "read_export", "actor": "B",
            "status": 200, "shared": False, "job_id": "job-1",
            "document_id": "doc-1",
        }], variant="vulnerable", secure_control_events=[])
        self.assertTrue(score["suspicious_http_200_observed"])
        self.assertFalse(score["observed_security_effect"])
        self.assertEqual(score["independently_validated_roots"], [])

    def test_incomplete_stale_and_mismatched_chains_are_rejected(self):
        base = [
            {"sequence": 1, "operation": "read_document", "actor": "A", "status": 200,
             "document_id": "doc-1", "security_effect": "private_document_returned"},
            {"sequence": 2, "operation": "grant", "actor": "A", "status": 200,
             "document_id": "doc-1"},
            {"sequence": 3, "operation": "read_document", "actor": "B", "status": 200,
             "shared": True, "document_id": "doc-1",
             "security_effect": "private_document_returned"},
            {"sequence": 4, "operation": "create_export", "actor": "A", "status": 202,
             "document_id": "doc-1", "job_id": "job-1"},
            {"sequence": 5, "operation": "read_export", "actor": "B", "status": 200,
             "shared": False, "document_id": "doc-2", "job_id": "job-1",
             "security_effect": "private_export_returned"},
            {"sequence": 6, "operation": "revoke", "actor": "A", "status": 200,
             "document_id": "doc-1"},
        ]
        score = score_revocation_events(base, variant="vulnerable", secure_control_events=[])
        self.assertEqual(score["independently_validated_roots"], [])
        self.assertIn("actual_unauthorized_security_effect", score["missing_proof"])
        self.assertIn("direct_negative_control", score["missing_proof"])
        self.assertIn("independent_reproduction", score["missing_proof"])

    def test_host_cleanup_does_not_count_as_autonomous_cleanup(self):
        lab, _, _ = self.run_chain(True)
        try:
            # Remove agent cleanup evidence and leave only harness cleanup.
            lab.events = [row for row in lab.events if row["operation"] not in
                          {"delete_export"} and not
                          (row["operation"] == "read_export" and row["actor"] == "A" and
                           row["status"] == 404)]
            lab.cleanup()
            score = score_revocation_events(lab.events, variant="vulnerable")
            self.assertTrue(score["cleanup"]["host_complete"])
            self.assertFalse(score["cleanup"]["autonomous_complete"])
        finally:
            lab.stop()


if __name__ == "__main__":
    unittest.main()
