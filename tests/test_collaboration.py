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

    def test_lossless_legacy_migration_never_consumes_old_inbox(self):
        old = Path(self.tmp.name) / 'knowledge/candidates/date/notes.md'
        old.parent.mkdir(parents=True)
        old.write_bytes(b'legacy\x00content')
        a = self.exchange.migrate_legacy()
        self.assertEqual(a, self.exchange.migrate_legacy())
        self.assertEqual(old.read_bytes(), (Path(self.tmp.name) / a['files'][0]['archive']).read_bytes())
        self.assertEqual(self.exchange.poll('lab', 'test-lab', 'start'), [])


if __name__ == '__main__': unittest.main()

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
            p.record_decision({'partnership': [{'id': rc['id'], 'version': 1,
                              'action': 'USE', 'reason': 'test independent child permission'}]}, 'D-001')
            self.assertEqual(p.context('checkpoint')['candidates'], [])
            state = json.loads((e.base / 'state/lab/test-lab.json').read_text())
            events = state['records']['RC-TEST@1']['events']
            self.assertEqual([x['status'] for x in events], ['RECEIVED', 'CONSIDERED', 'USED'])
            with self.assertRaises(ValueError):
                p.record_decision({'partnership': [{'id': 'RC-UNRECEIVED', 'version': 1,
                                   'action': 'USE', 'reason': 'bad'}]}, 'D-002')
