"""Independent audit regressions. All fixtures stay in temporary directories."""
import json
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import race_run
import run_cases
import ab_compare
import klaviyo_owned_scope_probe
import libbb
from bbintel import core, knowledge
from bbintel.adversary import evidence_completeness, set_chain_status
from bbintel.evidence import add_evidence
from bbintel.hypothesis import save_hypothesis
from bbintel.ingest import classify_source, extract_technique_stub, ingest_source, mark_reproduced
from bbintel.lab import LabServer
from bbintel.report import confirm_finding
from bbintel.scope import require_authorized_execution


class IntegrityRegressions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.core_patch = patch.object(core, "ROOT", self.root)
        self.core_patch.start()
        self.addCleanup(self.core_patch.stop)

    def target(self, platform="lab", target="audit-fixture", scope=None):
        dest = self.root / "platforms" / platform / target
        (dest / "cases").mkdir(parents=True)
        base = "http://127.0.0.1:8471" if platform == "lab" else "https://example.invalid"
        (dest / "target.json").write_text(json.dumps({"base_url": base, "lab": platform == "lab"}))
        (dest / "cases" / "RACE-001.json").write_text(json.dumps({
            "id": "RACE-001", "category": "race-state-hunter", "race": True,
            "request": {"method": "GET", "path": "/ping", "headers": {}},
            "assert": {"status": 200},
        }))
        if scope is not None:
            (dest / "research").mkdir()
            (dest / "research" / "scope.json").write_text(json.dumps(scope))
        return dest

    def test_claimed_impact_without_linked_run_cannot_confirm(self):
        hyp = {
            "id": "H-001", "platform": "lab", "target": "audit-fixture",
            "title": "claim", "expected_behavior": "deny",
            "actual_behavior": "cross-account read observed",
            "negative_controls": ["own object works"], "status": "hypothesis",
        }
        save_hypothesis(hyp)
        add_evidence("lab", "audit-fixture", {
            "hypothesis_id": "H-001", "reachable_self_owned": True,
            "baseline_recorded": True, "single_delta": True,
            "negative_control": "own object works", "reproduction_status": "reproduced",
            "actual": "cross-account read observed",
        })
        result = confirm_finding("lab", "audit-fixture", "H-001", "claimed exposure")
        self.assertFalse(result["gate"]["confirmed"])
        self.assertIsNone(result["finding"])

    def test_live_mechanical_proof_cannot_claim_unreviewed_privacy_intent(self):
        excerpt = "Official test assets: example.invalid"
        self.target(platform="hackerone", scope={"source_kind": "official-brief-file",
            "source_url": "https://policy.example.org/program", "retrieval_status": "recorded",
            "raw_excerpt": excerpt, "source_hash": hashlib.sha256(excerpt.encode()).hexdigest(),
            "in_scope": [{"kind": "host", "value": "example.invalid"}]})
        hyp = {"id": "H-001", "platform": "hackerone", "target": "audit-fixture", "in_scope": True,
               "expected_behavior": "private", "actual_behavior": "cross-owner data observed"}
        mechanical = {"artifact_links": [{"path": "/ping"}], "artifact_roles": [
            "baseline", "delta", "negative_control", "public_control", "effect", "reproduction"],
            "in_scope": True, "reachable_self_owned": True, "baseline_recorded": True,
            "single_delta": True, "actual_behavior": "cross-owner data observed",
            "negative_control": "self-owned control", "sensitive_field": "amount",
            "status_only": False, "matches_fp": False, "same_owner": False,
            "public_data": False, "reproduction_status": "reproduced",
            "read_delta": True, "nonpublic_control_denied": True}
        with patch("bbintel.evidence.merge_for_gate", return_value=mechanical):
            result = evidence_completeness(hyp)
        self.assertEqual(result["missing"], ["semantic_intent_review"])
        self.assertFalse(result["complete"])

    def test_race_runner_rejects_recorded_out_of_scope_host(self):
        self.target(scope={"retrieval_status": "recorded", "in_scope": [],
                           "out_of_scope": [{"kind": "host", "value": "127.0.0.1"}]})
        argv = ["race_run.py", "--platform", "lab", "--target", "audit-fixture",
                "--case", "RACE-001.json", "--workers", "2", "--repeat", "2", "--execute"]
        with patch.object(race_run, "ROOT", self.root), patch.object(sys, "argv", argv), \
             patch.object(race_run.libbb, "http_exchange") as exchange:
            with self.assertRaises(SystemExit):
                race_run.main()
            exchange.assert_not_called()

    def test_case_runner_rejects_missing_scope(self):
        self.target(platform="hackerone")
        argv = ["run_cases.py", "--platform", "hackerone", "--target", "audit-fixture",
                "--case", "RACE-001.json", "--execute"]
        with patch.object(run_cases, "ROOT", self.root), patch.object(sys, "argv", argv), \
             patch.object(run_cases.libbb, "http_exchange") as exchange:
            with self.assertRaises(SystemExit):
                run_cases.main()
            exchange.assert_not_called()

    def test_chain_cannot_be_reproduced_by_status_label_alone(self):
        path = self.root / "platforms/lab/audit-fixture/research/chains/C-001.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"id": "C-001", "platform": "lab", "target": "audit-fixture",
                                    "hypothesis_ids": ["H-001", "H-002"], "status": "hypothetical"}))
        with self.assertRaises(ValueError):
            set_chain_status("lab", "audit-fixture", "C-001", "reproduced", "claimed impact")

    def test_missing_lab_case_cannot_be_marked_reproduced(self):
        with patch.object(knowledge, "KNOWLEDGE", self.root / "knowledge"), \
             patch.dict(knowledge.LAYER_DIRS, {i: self.root / "knowledge" / f"layer{i}" for i in range(1, 5)}):
            src = ingest_source("audit", "https://example.invalid/post", ident="SRC-AUDIT")
            classify_source(src["id"], "technique", ["generic"])
            extract_technique_stub(src["id"], {"id": "TECH-AUDIT", "title": "audit"})
            with self.assertRaises((ValueError, FileNotFoundError)):
                mark_reproduced(src["id"], "nonexistent-lab-case")

    def test_lab_api_rejects_public_bind(self):
        with self.assertRaises(ValueError):
            server = LabServer("0.0.0.0", 0)
            server.httpd.server_close()

    def test_ab_runner_rejects_missing_scope_before_http(self):
        self.target(platform="hackerone")
        argv = ["ab_compare.py", "--platform", "hackerone", "--target", "audit-fixture",
                "--case", "RACE-001.json", "--execute"]
        with patch.object(ab_compare, "ROOT", self.root), patch.object(sys, "argv", argv), \
             patch.object(ab_compare.libbb, "http_exchange") as exchange:
            with self.assertRaises(SystemExit):
                ab_compare.main()
            exchange.assert_not_called()

    def test_url_scope_restricts_request_path(self):
        self.target(scope={"retrieval_status": "recorded", "source_kind": "local-lab",
                           "in_scope": [{"kind": "url", "value": "http://127.0.0.1:8471/allowed/*"}], "out_of_scope": []})
        self.assertEqual(require_authorized_execution("lab", "audit-fixture", "http://127.0.0.1:8471",
                                                     lab=True, path="/allowed/one")["verdict"], "allow")
        with self.assertRaises(ValueError):
            require_authorized_execution("lab", "audit-fixture", "http://127.0.0.1:8471",
                                         lab=True, path="/private/one")

    def test_wildcard_does_not_authorize_apex(self):
        from bbintel.scope import host_verdict
        scope = {"retrieval_status": "recorded", "in_scope": [{"kind": "wildcard", "value": "*.example.com"}]}
        self.assertEqual(host_verdict(scope, "api.example.com")["verdict"], "allow")
        self.assertEqual(host_verdict(scope, "example.com")["verdict"], "deny")

    def test_live_scope_entry_must_match_official_excerpt(self):
        excerpt = "Official test assets: api.other.invalid"
        self.target(platform="hackerone", scope={"source_kind": "official-brief-file", "source_url": "https://policy.example.org/program",
            "retrieval_status": "recorded", "raw_excerpt": excerpt, "source_hash": hashlib.sha256(excerpt.encode()).hexdigest(),
            "in_scope": [{"kind": "host", "value": "example.invalid"}]})
        with self.assertRaises(ValueError):
            require_authorized_execution("hackerone", "audit-fixture", "https://example.invalid")
        valid = "Official test assets: example.invalid"
        path = self.root / "platforms/hackerone/audit-fixture/research/scope.json"
        policy = json.loads(path.read_text())
        policy.update({"raw_excerpt": valid, "source_hash": hashlib.sha256(valid.encode()).hexdigest()})
        path.write_text(json.dumps(policy))
        self.assertEqual(require_authorized_execution("hackerone", "audit-fixture", "https://example.invalid")["verdict"], "allow")

    def test_url_only_scope_allows_case_runner_path(self):
        dest = self.target(scope={"retrieval_status": "recorded", "source_kind": "local-lab",
                                  "in_scope": [{"kind": "url", "value": "http://127.0.0.1:8471/ping"}]})
        argv = ["run_cases.py", "--platform", "lab", "--target", "audit-fixture",
                "--case", "RACE-001.json", "--execute"]
        exchange = {"status": 200, "text": "{}", "duration_ms": 1, "response_bytes_capped": 2,
                    "response_sha256": "a" * 64, "response_header_names": []}
        with patch.object(run_cases, "ROOT", self.root), patch.object(sys, "argv", argv), \
             patch.object(run_cases.libbb, "http_exchange", return_value=exchange) as http:
            run_cases.main()
            self.assertEqual(http.call_count, 1)

    def test_actor_ref_must_match_credential_actually_sent(self):
        self.target(scope={"retrieval_status": "recorded", "source_kind": "local-lab",
                           "in_scope": [{"kind": "host", "value": "127.0.0.1"}]})
        config = {"lab": True, "actors": {"A": {"token_env": "TOKEN_A"}, "B": {"token_env": "TOKEN_B"}}}
        case = {"id": "ALIAS-001", "actor_ref": "B", "request": {"method": "GET", "path": "/api/me",
                "headers": {"Authorization": "Bearer token-a"}}, "assert": {"status": 200}}
        with patch.dict("os.environ", {"TOKEN_A": "token-a", "TOKEN_B": "token-b"}), \
             patch.object(run_cases.libbb, "http_exchange") as http:
            with self.assertRaises(ValueError):
                run_cases.run_case("http://127.0.0.1:8471", config, case, 1, "lab", "audit-fixture")
            http.assert_not_called()

    def test_direct_helper_checks_scope_before_http(self):
        with patch.object(klaviyo_owned_scope_probe, "require_authorized_execution", side_effect=ValueError("scope")), \
             patch.object(klaviyo_owned_scope_probe.urllib.request, "Request") as request:
            with self.assertRaises(ValueError):
                klaviyo_owned_scope_probe.request(None, "/api/accounts", "revision", "fake-key")
            request.assert_not_called()

    def test_low_level_http_cannot_skip_scope(self):
        self.target(platform="hackerone")
        with patch.object(libbb.urllib.request, "build_opener") as opener:
            with self.assertRaises(ValueError):
                libbb.http_exchange("https://example.invalid", "GET", "/ping", {}, None, 1,
                                    platform="hackerone", target="audit-fixture")
            opener.assert_not_called()

    def test_knowledge_verified_label_needs_finding_artifacts(self):
        with patch.object(knowledge, "KNOWLEDGE", self.root / "knowledge"), \
             patch.dict(knowledge.LAYER_DIRS, {i: self.root / "knowledge" / f"layer{i}" for i in range(1, 5)}):
            with self.assertRaises(ValueError):
                knowledge.save_verified({"id": "VER-FAKE", "platform": "lab", "target": "audit-fixture",
                                         "verification_status": "lab-validated", "artifact_links": []})
            with self.assertRaises(ValueError):
                knowledge.save_technique({"id": "TECH-FAKE", "verification_status": "lab-validated"})

    def test_evidence_id_cannot_escape_research_directory(self):
        with self.assertRaises(ValueError):
            add_evidence("lab", "audit-fixture", {"id": "../../scope", "hypothesis_id": "H-001"})
        self.assertFalse((self.root / "platforms/lab/audit-fixture/scope.json").exists())


if __name__ == "__main__":
    unittest.main()
