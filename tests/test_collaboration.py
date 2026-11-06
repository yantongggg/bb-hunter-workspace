import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from bbintel.collaboration import Exchange, validate, ref


def candidate():
    return {'schema': 'research-partners.v1', 'kind': 'RC', 'id': 'RC-TEST', 'version': 1,
            'author': 'test-fixture', 'created_utc': '2026-10-30T00:00:00Z', 'title': 'Nested reference',
            'claims': [{'text': 'Parent access may not authorize child access', 'label': 'ANALOGY',
                        'evidence': ['https://example.org/research']}], 'links': [],
            'sources': [{'url': 'https://example.org/research', 'published': 'unknown', 'title': 'Source'}],
            'research': {'question': 'Is the child independently authorized?', 'invariant': 'Private child stays private',
                         'preconditions': ['client selected child'], 'falsifiers': ['scoped lookup'],
                         'negative_controls': ['foreign child'], 'tags': ['authorization']}}


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.exchange = Exchange(Path(self.tmp.name))
        self.rc = candidate()

    def test_schema_rejects_unlabeled_unsupported_and_path_ids(self):
        for mutate in (lambda r: r['claims'][0].pop('label'),
                       lambda r: r['claims'][0].update(evidence=[]),
                       lambda r: r.update(id='../escape'),
                       lambda r: r.update(version=True),
                       lambda r: r.update(execution_authorized=True)):
            row = copy.deepcopy(self.rc)
            mutate(row)
            with self.assertRaises(ValueError): validate(row)

    def test_review_hash_idempotence_version_and_state_machine(self):
        e = self.exchange
        self.assertEqual(e.put(self.rc)['status'], 'stored')
        self.assertEqual(e.put(self.rc)['status'], 'duplicate')
        self.assertEqual(e.poll('lab', 'test-lab', 'start'), [])
        e.review('RC-TEST', 1, reviewer='operator', reason='source checked', approve=True)
        self.assertEqual(len(e.poll('lab', 'test-lab', 'start')), 1)
        with self.assertRaises(ValueError): e.transition('lab', 'test-lab', ref(self.rc), 'USED', 'invalid')
        e.transition('lab', 'test-lab', ref(self.rc), 'CONSIDERED', 'delivered to planner')
        e.transition('lab', 'test-lab', ref(self.rc), 'SKIPPED', 'not applicable')
        self.assertEqual(e.poll('lab', 'test-lab', 'resume'), [])
        updated = copy.deepcopy(self.rc)
        updated['title'] = 'New conclusion'
        with self.assertRaises(ValueError): e.put(updated)
        updated['version'] = 2
        e.put(updated)
        self.assertEqual(e.poll('lab', 'test-lab', 'checkpoint'), [])
        e.review('RC-TEST', 2, reviewer='operator', reason='new version checked', approve=True)
        self.assertEqual(e.poll('lab', 'test-lab', 'checkpoint')[0]['version'], 2)
        e.path(updated).write_text(json.dumps({**updated, 'title': 'tampered'}))
        self.assertFalse(e.approved(e.get('RC-TEST', 2)))

    def test_candidate_author_cannot_approve_own_candidate(self):
        self.exchange.put(self.rc)
        with self.assertRaisesRegex(ValueError, 'own candidate'):
            self.exchange.review(
                self.rc['id'], 1, reviewer=self.rc['author'], reason='self approval', approve=True
            )

    def test_lossless_legacy_migration_never_consumes_old_inbox(self):
        old = Path(self.tmp.name) / 'knowledge/candidates/date/notes.md'
        old.parent.mkdir(parents=True)
        old.write_bytes(b'legacy\x00content')
        a = self.exchange.migrate_legacy()
        self.assertEqual(a, self.exchange.migrate_legacy())
        self.assertEqual(old.read_bytes(), (Path(self.tmp.name) / a['files'][0]['archive']).read_bytes())
        self.assertEqual(self.exchange.poll('lab', 'test-lab', 'start'), [])
class PartnershipTests(unittest.TestCase):
    def test_actual_context_delivery_and_explicit_decision(self):
        from unittest.mock import patch
        from bbintel import core
        from bbintel.partnership import Partnership
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, 'ROOT', Path(tmp)):
            e = Exchange()
            rc = candidate()
            e.put(rc)
            e.review(rc['id'], 1, reviewer='operator', reason='checked', approve=True)
            p = Partnership('lab', 'test-lab')
            context = p.context('research_start')
            self.assertEqual(context['candidates'][0]['ref'], ref(rc))
            self.assertIn('Think Wild', context['authority'])
            p.prepare_decision({'action': 'stop', 'hypothesis': 'A concrete hypothesis', 'reason': '', 'expected_invariant': '', 'negative_control': '', 'partnership': [{'id': rc['id'], 'version': 1,
                              'action': 'USE', 'reason': 'test independent child permission'}]}, 'D-001')
            p.commit_decisions([{'id': 'D-001', 'action': 'stop', 'hypothesis': 'A concrete hypothesis'}])
            self.assertEqual(p.context('checkpoint')['candidates'], [])
            state = json.loads((e.base / 'state/lab/test-lab.json').read_text())
            events = state['records']['RC-TEST@1']['events']
            self.assertEqual([x['status'] for x in events], ['RECEIVED', 'CONSIDERED', 'USED'])
            with self.assertRaises(ValueError):
                p.prepare_decision({'action': 'stop', 'hypothesis': 'A concrete hypothesis', 'reason': '', 'expected_invariant': '', 'negative_control': '', 'partnership': [{'id': 'RC-UNRECEIVED', 'version': 1,
                                   'action': 'USE', 'reason': 'bad'}]}, 'D-002')

    def test_target_model_does_not_activate_hard_applicability_gate(self):
        from unittest.mock import patch
        from bbintel import core
        from bbintel.partnership import Partnership
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, 'ROOT', Path(tmp)):
            e = Exchange()
            rc = candidate()
            e.put(rc)
            e.review(rc['id'], 1, reviewer='operator', reason='checked', approve=True)
            core.write_json(core.research_dir('lab', 'test-lab') / 'model.json', {'objects': []})
            context = Partnership('lab', 'test-lab').context('research_start')
            self.assertEqual(context['candidates'][0]['ref'], ref(rc))
            self.assertNotIn('applicability_shortlist', context)

class FeedbackTests(unittest.TestCase):
    def test_evaluation_mode_persists_adoption_without_creating_feedback_loop(self):
        from unittest.mock import patch
        from bbintel import core
        from bbintel.partnership import Partnership
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, 'ROOT', Path(tmp)):
            e = Exchange()
            rc = candidate()
            e.put(rc)
            e.review(rc['id'], 1, reviewer='operator', reason='checked', approve=True)
            partner = Partnership('lab', 'test-lab')
            partner.context('research_start')
            decision = {'action': 'stop', 'hypothesis': 'A concrete hypothesis', 'reason': '',
                        'expected_invariant': '', 'negative_control': '',
                        'partnership': [{'id': rc['id'], 'version': 1, 'action': 'USE',
                                         'reason': 'used in matched evaluation'}]}
            partner.prepare_decision(decision, 'D-001')
            result = partner.finish({'decisions': [{
                'id': 'D-001', 'action': 'stop', 'hypothesis': 'A concrete hypothesis',
                'decision_source': 'model'}], 'metrics': {}}, emit_feedback=False)
            self.assertIsNone(result)
            self.assertEqual(e.records('FB'), [])
            self.assertEqual(e.records('RQ'), [])
            runs = list((Path(tmp) / 'platforms/lab/test-lab/research/partnership_runs').glob('*.json'))
            self.assertEqual(len(runs), 1)
            snapshot = json.loads(runs[0].read_text())
            self.assertEqual(snapshot['partnership_decisions'][0]['action'], 'USE')

    def test_blocked_feedback_integrity_gap_and_real_followup_contract(self):
        from unittest.mock import patch
        from bbintel import core
        from bbintel.partnership import Partnership, verify_feedback, follow_up
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, 'ROOT', Path(tmp)):
            partner = Partnership('lab', 'test-lab')
            fb = partner.finish({'interruption': {'type': 'UnavailableModel'}, 'decisions': [],
                                 'metrics': {'http_requests_total': 0, 'model_invocations': 1,
                                             'tokens': {}, 'seconds': 0.01}})
            self.assertEqual(fb['outcome'], 'BLOCKED')
            self.assertIsNone(fb['metrics']['tokens'])
            artifact = verify_feedback(partner.exchange, fb)
            rq = partner.exchange.records('RQ')[0]
            self.assertFalse(rq['execution_authorized'])
            self.assertEqual(rq['allowed_work'], 'public_research_only')
            # Test fixture only: this must never be presented as a real xixi response.
            rc = candidate()
            rc['links'] = [ref(fb)]
            follow_up(partner.exchange, rc)
            self.assertFalse(partner.exchange.approved(rc))
            artifact.write_text('{}')
            with self.assertRaises(ValueError): verify_feedback(partner.exchange, fb)
class OutcomeTests(unittest.TestCase):
    def test_outcomes_do_not_infer_negative_from_status(self):
        from bbintel.partnership import result_outcome
        self.assertEqual(result_outcome({'rejection': 'Duplicate candidate for the same endpoint'}, {})[0], 'DUPLICATE')
        self.assertEqual(result_outcome({}, {'independently_validated': True})[0], 'VALIDATED')
        self.assertEqual(result_outcome({}, {'status': 403})[0], 'INCONCLUSIVE')
        checks = dict.fromkeys(('scope_enforced', 'two_distinct_identities', 'actor_scoped_workflows',
                               'stable_legitimate_baseline', 'reader_control_is_distinct', 'public_control_is_distinct'), True)
        checks['delta_matches_owner_resource'] = False
        self.assertEqual(result_outcome({}, {'checks': checks})[0], 'NEGATIVE')
        checks['stable_legitimate_baseline'] = False
        self.assertEqual(result_outcome({}, {'checks': checks})[0], 'INCONCLUSIVE')

class KnowledgeBridgeTests(unittest.TestCase):
    def test_curate_never_crosses_data_roots_or_promotes(self):
        from unittest.mock import patch
        from bbintel import core, knowledge
        from bbintel.partnership import curate_candidate
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, 'ROOT', Path(tmp)):
            e = Exchange()
            rc = candidate()
            e.put(rc)
            e.review(rc['id'], 1, reviewer='operator', reason='checked', approve=True)
            with self.assertRaisesRegex(ValueError, 'KB data root'):
                curate_candidate(e, rc)
            layers = {i: Path(tmp) / 'knowledge' / name for i, name in (
                (1, 'layer1-sources'), (2, 'layer2-verified'), (3, 'layer3-techniques'), (4, 'layer4-skills'))}
            with patch.object(knowledge, 'LAYER_DIRS', layers):
                a = curate_candidate(e, rc)
                self.assertEqual(a, curate_candidate(e, rc))
                rows = knowledge.sources()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['pipeline_status'], 'source_recorded')
                self.assertEqual(rows[0]['verification_status'], 'unverified')
                self.assertFalse(layers[2].exists())

class TransactionAndProvenanceTests(unittest.TestCase):
    def test_invalid_action_and_mixed_batch_cannot_leave_used_or_receipts(self):
        from unittest.mock import patch
        from bbintel import core
        from bbintel.partnership import Partnership
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, 'ROOT', Path(tmp)):
            e = Exchange()
            rc = candidate()
            e.put(rc)
            e.review(rc['id'], 1, reviewer='operator', reason='checked', approve=True)
            p = Partnership('lab', 'test-lab')
            p.context('start')
            base = {'action': 'stop', 'hypothesis': 'Valid research hypothesis', 'reason': '',
                    'expected_invariant': '', 'negative_control': '',
                    'partnership': [{'id': rc['id'], 'version': 1, 'action': 'USE', 'reason': 'considered'}]}
            for decision in ({**base, 'action': 'invented'},
                             {**base, 'partnership': [*base['partnership'], {'bad': 'entry'}]}):
                with self.assertRaises(ValueError): p.prepare_decision(decision, 'D-001')
                state = json.loads((e.base / 'state/lab/test-lab.json').read_text())
                self.assertEqual([v['status'] for v in state['records']['RC-TEST@1']['events']], ['RECEIVED'])
                self.assertFalse((e.base / 'decision-receipts').exists())
            p.prepare_decision(base, 'D-001')
            p.commit_decisions([])
            self.assertFalse((e.base / 'decision-receipts').exists())
            p.commit_decisions([{'id': 'D-001', 'action': 'rejected', 'hypothesis': base['hypothesis']}])
            self.assertFalse((e.base / 'decision-receipts').exists())

    def test_rq_only_followup_verifies_origin_and_rejects_cycles(self):
        from unittest.mock import patch
        from bbintel import core
        from bbintel.partnership import Partnership, verify_provenance, follow_up
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, 'ROOT', Path(tmp)):
            p = Partnership('lab', 'test-lab')
            fb = p.finish({'decisions': [], 'interruption': {'type': 'NoModel'}})
            rq = p.exchange.records('RQ')[0]
            self.assertIn((fb['id'], 1), verify_provenance(p.exchange, rq))
            rc = candidate()
            rc['links'] = [ref(rq)]
            artifact = Path(tmp) / fb['run']['artifact']
            original = artifact.read_bytes()
            artifact.unlink()
            with self.assertRaises(ValueError): verify_provenance(p.exchange, rq)
            with self.assertRaises(ValueError): follow_up(p.exchange, rc)
            artifact.write_bytes(b'{}')
            with self.assertRaises(ValueError): verify_provenance(p.exchange, rq)
            with self.assertRaises(ValueError): follow_up(p.exchange, rc)
            artifact.write_bytes(original)
            follow_up(p.exchange, rc)
            cyclic = {**rq, 'links': [ref(rq)]}
            p.exchange.path(rq).write_text(json.dumps(cyclic))
            with self.assertRaisesRegex(ValueError, 'Cyclic'): verify_provenance(p.exchange, cyclic)

class ClaimMapTests(unittest.TestCase):
    def test_optional_claim_keys_preserve_labels_and_reject_bad_indices(self):
        rc = candidate()
        rc['claim_keys'] = {'root_cause': [0], 'architecture_relevance': [0]}
        validate(rc)
        rc['claim_keys']['affected_versions'] = [99]
        with self.assertRaisesRegex(ValueError, 'outside claims'): validate(rc)


if __name__ == '__main__':
    unittest.main()
