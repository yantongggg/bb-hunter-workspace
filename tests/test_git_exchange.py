from __future__ import annotations

import json
import hashlib
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))


def run_git(*args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def candidate() -> dict:
    return {
        "schema": "research-partners.v1",
        "kind": "RC",
        "id": "RC-XIXI-TRANSPORT",
        "version": 1,
        "author": "xixi",
        "created_utc": "2026-11-05T00:00:00Z",
        "title": "Transport fixture",
        "claims": [
            {
                "text": "A public pattern may apply",
                "label": "ANALOGY",
                "evidence": ["https://example.org/public-research"],
            }
        ],
        "links": [],
        "sources": [
            {
                "url": "https://example.org/public-research",
                "published": "unknown",
                "title": "Public research",
            }
        ],
        "research": {
            "question": "Does the invariant hold?",
            "invariant": "Private state remains private",
            "preconditions": ["test-owned identities"],
            "falsifiers": ["scoped lookup"],
            "negative_controls": ["secure twin"],
            "tags": ["authorization"],
        },
    }


def evidence_bundle(root: Path) -> dict:
    bundle = {
        "schema": "research-partners-evidence.v1",
        "kind": "EVIDENCE",
        "id": "EV-TRANSPORT-TEST",
        "version": 1,
        "created_utc": "2026-11-05T00:00:00Z",
        "source": {"environment": "localhost", "artifact_sha256": "a" * 64},
        "summary": {"http_requests": 1, "model_calls": 0, "candidate_count": 0,
                    "fixture_confirmed_count": 0, "partnership_outcome": "INCONCLUSIVE"},
        "privacy": {"sanitized": True, "raw_bodies_included": False,
                    "credentials_included": False},
    }
    artifact = root / "collaboration/evidence/EV-TRANSPORT-TEST.v1.json"
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text(json.dumps(bundle, indent=2) + "\n")
    return bundle


def feedback(root: Path) -> dict:
    artifact = root / "collaboration/evidence/EV-TRANSPORT-TEST.v1.json"
    return {
        "schema": "research-partners.v1",
        "kind": "FB",
        "id": "FB-TRANSPORT-TEST",
        "version": 1,
        "author": "BB Hunter Agent",
        "created_utc": "2026-11-05T00:00:00Z",
        "title": "Sanitized localhost feedback",
        "claims": [{"text": "No independently validated result", "label": "OBSERVED",
                    "evidence": [artifact.relative_to(root).as_posix()]}],
        "links": [],
        "run": {"platform": "lab", "target": "transport-lab", "id": "RUN-TEST",
                "artifact": artifact.relative_to(root).as_posix(),
                "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()},
        "hypothesis_ids": [],
        "rc_refs": [],
        "outcome": "INCONCLUSIVE",
        "reason": "No independently validated result",
        "metrics": {"http_requests": 0, "model_calls": 0, "tokens": {},
                    "runtime_seconds": 0.1},
    }


class GitExchangeTransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.remote = root / "exchange.git"
        seed = root / "seed"
        run_git("init", "--bare", str(self.remote))
        run_git("init", "-b", "research-partnership-exchange", str(seed))
        run_git("config", "user.name", "fixture", cwd=seed)
        run_git("config", "user.email", "fixture@example.invalid", cwd=seed)
        (seed / "README.md").write_text("exchange fixture\n")
        run_git("add", "README.md", cwd=seed)
        run_git("commit", "-m", "seed exchange", cwd=seed)
        run_git("remote", "add", "origin", str(self.remote), cwd=seed)
        run_git("push", "origin", "research-partnership-exchange", cwd=seed)

    def transport(self, role: str = "xixi"):
        from bbintel.git_exchange import GitExchangeTransport

        return GitExchangeTransport(
            remote=str(self.remote),
            branch="research-partnership-exchange",
            role=role,
        )

    def test_enriched_model_adoption_evidence_is_schema_valid(self):
        from bbintel.collaboration import validate_evidence

        bundle = evidence_bundle(Path(self.tmp.name) / "enriched")
        bundle["model"] = {
            "identifier": "gpt-test",
            "cli_version": "0.test",
            "calls": 2,
            "successful_calls": 2,
            "tokens": {"input_tokens": 10, "output_tokens": 3},
        }
        bundle["collaboration"] = {
            "rc": {"id": "RC-XIXI-TRANSPORT", "version": 1, "sha256": "b" * 64},
            "terminal_status": "USED",
            "decision_source": "model",
            "decision_id": "D-004",
            "action": "USE",
            "reason": "The candidate supplied a discriminating identity control.",
        }
        bundle["research"] = {
            "fixture_sha256": "c" * 64,
            "model_driven_experiments": 1,
            "deterministic_preprocessing_experiments": 1,
            "independently_validated_chains": 1,
            "canonical_confirmation_required": True,
            "interruption": None,
        }
        bundle["cleanup"] = {"complete": True, "outstanding_obligations": 0}

        self.assertIs(validate_evidence(bundle), bundle)

    def test_enriched_evidence_rejects_inconsistent_adoption_status(self):
        from bbintel.collaboration import validate_evidence

        bundle = evidence_bundle(Path(self.tmp.name) / "inconsistent")
        bundle["collaboration"] = {
            "rc": {"id": "RC-XIXI-TRANSPORT", "version": 1, "sha256": "b" * 64},
            "terminal_status": "USED",
            "decision_source": "model",
            "decision_id": "D-004",
            "action": "DEFER",
            "reason": "Contradictory adoption claim.",
        }
        with self.assertRaisesRegex(ValueError, "does not match action"):
            validate_evidence(bundle)

    def test_xixi_can_publish_immutable_candidate_and_read_it_back(self):
        from bbintel.git_exchange import GitExchangeTransport, RoleViolation

        transport = self.transport()
        record = candidate()
        receipt = transport.publish_record(record)
        self.assertEqual(receipt["status"], "delivered")
        self.assertEqual(receipt["record"], {"id": record["id"], "version": 1})
        self.assertEqual(transport.read_record(record["id"], 1), record)

        forbidden = {**record, "kind": "FB", "id": "FB-XIXI-FORBIDDEN"}
        with self.assertRaises(RoleViolation):
            transport.publish_record(forbidden)

    def test_id_version_is_immutable_and_new_version_is_deliverable(self):
        from bbintel.git_exchange import DeliveryConflict

        transport = self.transport()
        record = candidate()
        transport.publish_record(record)
        self.assertEqual(transport.publish_record(record)["status"], "already_delivered")

        changed = {**record, "title": "Changed without a version bump"}
        with self.assertRaises(DeliveryConflict):
            transport.publish_record(changed)

        changed["version"] = 2
        receipt = transport.publish_record(changed)
        self.assertEqual(receipt["status"], "delivered")
        self.assertEqual(transport.read_record(changed["id"], 2), changed)

    def test_sensitive_material_is_rejected_before_git_write(self):
        from bbintel.git_exchange import SensitiveContent

        transport = self.transport()
        record = candidate()
        record["claims"][0]["text"] = "Authorization: Bearer secret-value-that-must-not-leave"
        with self.assertRaises(SensitiveContent):
            transport.publish_record(record)
        with self.assertRaises(Exception):
            transport.read_record(record["id"], 1)

    def test_only_independent_reviewer_can_publish_hash_bound_review(self):
        from bbintel.git_exchange import RoleViolation

        record = candidate()
        self.transport().publish_record(record)
        with self.assertRaises(RoleViolation):
            self.transport().publish_review(
                record["id"], 1, approve=True, reviewer="xixi", reason="self review"
            )

        reviewer = self.transport("reviewer")
        receipt = reviewer.publish_review(
            record["id"],
            1,
            approve=True,
            reviewer="independent-security-review",
            reason="Source, scope, and claim labels checked",
        )
        self.assertTrue(receipt["read_back_verified"])
        review = reviewer.read_review(record["id"], 1)
        self.assertTrue(review["approved"])
        self.assertEqual(review["sha256"], receipt["record_sha256"])

    def test_bb_hunter_syncs_only_hash_bound_reviewed_candidates(self):
        from bbintel.collaboration import Exchange

        record = candidate()
        self.transport().publish_record(record)
        local_root = Path(self.tmp.name) / "bb-local"
        exchange = Exchange(local_root)
        receiver = self.transport("bb-hunter")

        pending = receiver.sync_candidates(exchange)
        self.assertEqual(pending["accepted"], [])
        self.assertEqual(pending["rejected"][0]["classification"], "review_missing")

        self.transport("reviewer").publish_review(
            record["id"], 1, approve=True, reviewer="independent-reviewer", reason="checked"
        )
        synced = receiver.sync_candidates(exchange)
        self.assertEqual(synced["accepted"], [{"id": record["id"], "version": 1}])
        local = exchange.get(record["id"], 1)
        self.assertTrue(exchange.approved(local))
        self.assertEqual(exchange.poll("lab", "transport-lab", "start"), [record])

    def test_sync_imports_verified_candidate_provenance_for_future_feedback(self):
        from bbintel.collaboration import Exchange
        from bbintel.partnership import verify_provenance

        source_root = Path(self.tmp.name) / "bb-source"
        source = Exchange(source_root)
        bundle = evidence_bundle(source_root)
        prior_feedback = feedback(source_root)
        source.put(prior_feedback)
        publisher = self.transport("bb-hunter")
        publisher.publish_evidence(bundle)
        publisher.publish_record(prior_feedback, evidence_exchange=source)

        record = candidate()
        record["links"] = [{"id": prior_feedback["id"], "version": 1}]
        self.transport().publish_record(record)
        self.transport("reviewer").publish_review(
            record["id"], 1, approve=True, reviewer="independent-reviewer", reason="checked"
        )

        local = Exchange(Path(self.tmp.name) / "bb-local-with-provenance")
        synced = self.transport("bb-hunter").sync_candidates(local)
        self.assertEqual(synced["accepted"], [{"id": record["id"], "version": 1}])
        self.assertEqual(
            verify_provenance(local, local.get(record["id"], 1)),
            {(prior_feedback["id"], 1), (record["id"], 1)},
        )

    def test_sync_rejects_reviewed_candidate_with_missing_provenance(self):
        from bbintel.collaboration import Exchange

        record = candidate()
        record["links"] = [{"id": "FB-MISSING-PROVENANCE", "version": 1}]
        self.transport().publish_record(record)
        self.transport("reviewer").publish_review(
            record["id"], 1, approve=True, reviewer="independent-reviewer", reason="checked"
        )

        result = self.transport("bb-hunter").sync_candidates(
            Exchange(Path(self.tmp.name) / "bb-local-missing-provenance")
        )
        self.assertEqual(result["accepted"], [])
        self.assertEqual(result["rejected"][0]["classification"], "provenance_invalid")

    def test_sync_rejects_candidate_changed_after_review(self):
        from bbintel.collaboration import Exchange

        record = candidate()
        self.transport().publish_record(record)
        self.transport("reviewer").publish_review(
            record["id"], 1, approve=True, reviewer="independent-reviewer", reason="checked"
        )
        tamper = Path(self.tmp.name) / "tamper"
        run_git("clone", "--branch", "research-partnership-exchange", str(self.remote), str(tamper))
        run_git("config", "user.name", "malicious fixture", cwd=tamper)
        run_git("config", "user.email", "fixture@example.invalid", cwd=tamper)
        path = tamper / "collaboration/inbox/candidates/RC-XIXI-TRANSPORT.v1.json"
        changed = json.loads(path.read_text())
        changed["title"] = "changed after review"
        path.write_text(json.dumps(changed, indent=2) + "\n")
        run_git("add", path.relative_to(tamper).as_posix(), cwd=tamper)
        run_git("commit", "-m", "tamper candidate", cwd=tamper)
        run_git("push", "origin", "research-partnership-exchange", cwd=tamper)

        result = self.transport("bb-hunter").sync_candidates(
            Exchange(Path(self.tmp.name) / "bb-local")
        )
        self.assertEqual(result["accepted"], [])
        self.assertEqual(result["rejected"][0]["classification"], "review_hash_mismatch")

    def test_feedback_requires_local_evidence_and_xixi_ack_is_immutable(self):
        from bbintel.collaboration import Exchange
        from bbintel.git_exchange import EvidenceIntegrityError, RoleViolation

        local_root = Path(self.tmp.name) / "bb-evidence"
        exchange = Exchange(local_root)
        bundle = evidence_bundle(local_root)
        record = feedback(local_root)
        exchange.put(record)
        publisher = self.transport("bb-hunter")
        with self.assertRaises(EvidenceIntegrityError):
            publisher.publish_record(record)
        receipt = publisher.publish_record(record, evidence_exchange=exchange)
        self.assertTrue(receipt["read_back_verified"])

        xixi = self.transport("xixi")
        blocked = xixi.fetch_outbox()
        self.assertEqual(blocked["records"], [])
        self.assertEqual(blocked["rejected"][0]["classification"], "evidence_unavailable")
        evidence_receipt = publisher.publish_evidence(bundle)
        self.assertTrue(evidence_receipt["read_back_verified"])
        outbox = xixi.fetch_outbox()
        self.assertEqual([row["id"] for row in outbox["records"]], [record["id"]])
        ack = xixi.acknowledge(record["id"], 1)
        self.assertTrue(ack["read_back_verified"])
        self.assertEqual(xixi.acknowledge(record["id"], 1)["status"], "already_delivered")
        with self.assertRaises(RoleViolation):
            publisher.acknowledge(record["id"], 1)

    def test_concurrent_distinct_records_are_retried_without_lost_updates(self):
        count = 6
        barrier = threading.Barrier(count)

        def publish(index: int) -> str:
            row = candidate()
            row["id"] = f"RC-XIXI-CONCURRENT-{index}"
            row["title"] = f"Concurrent candidate {index}"
            barrier.wait()
            return self.transport().publish_record(row)["status"]

        with ThreadPoolExecutor(max_workers=count) as pool:
            statuses = list(pool.map(publish, range(count)))
        self.assertEqual(statuses, ["delivered"] * count)
        for index in range(count):
            self.assertEqual(
                self.transport().read_record(f"RC-XIXI-CONCURRENT-{index}", 1)["title"],
                f"Concurrent candidate {index}",
            )


if __name__ == "__main__":
    unittest.main()
