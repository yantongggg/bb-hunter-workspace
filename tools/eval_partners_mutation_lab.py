#!/usr/bin/env python3
"""Actual local mutation controls derived from xixi follow-up; scripted, not autonomous."""
import argparse
import json
import shutil
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import libbb
from bbintel import core
from bbintel.collaboration import Exchange
from bbintel.evaluation_budget import Budget, Limits
from bbintel.partnership import Partnership, verify_provenance
from bbintel.scope import record_scope


def fixture(secure):
    class Handler(BaseHTTPRequestHandler):
        parents = {}
        children = {'c-a': ('A', [], 'fictional-A'), 'c-b': ('B', [], 'fictional-B'),
                    'c-shared': ('B', ['A'], 'fictional-shared')}
        requests = 0
        def log_message(self, *_): pass
        def reply(self, status, value):
            payload = json.dumps(value).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        def execute(self, mutate):
            type(self).requests += 1
            actor = self.headers.get('X-Fixture-Actor')
            ident = self.path.rsplit('/', 1)[-1]
            parent = self.parents.get(ident)
            if not parent: return self.reply(404, {'error': 'parent_missing'})
            if parent['owner'] != actor: return self.reply(403, {'error': 'parent_denied'})
            if mutate:
                data = json.loads(self.rfile.read(int(self.headers.get('Content-Length', '0'))))
                child = self.children.get(data.get('child'))
                if not child: return self.reply(404, {'error': 'child_missing'})
                if secure and child[0] != actor and actor not in child[1]:
                    return self.reply(422, {'error': 'child_denied'})
                parent['child'] = data['child']
            return self.reply(200, {'parent': ident, 'child': parent['child'],
                                   'marker': self.children[parent['child']][2]})
        def do_GET(self): self.execute(False)
        def do_PATCH(self): self.execute(True)
    return Handler


def trial(secure, source, output):
    handler = fixture(secure)
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix='partners-mutation-') as tmp, patch.object(core, 'ROOT', Path(tmp)):
            for directory in ('collaboration', 'platforms'):
                shutil.copytree(source / directory, Path(tmp) / directory, ignore=shutil.ignore_patterns('.lock'))
            exchange = Exchange()
            rc = exchange.get('RC-XIXI-SPREE-22588', 2)
            verify_provenance(exchange, rc)
            target = 'mutation-secure' if secure else 'mutation-vulnerable'
            base = f'http://127.0.0.1:{server.server_port}'
            core.write_json(core.target_dir('lab', target) / 'target.json', {'base_url': base, 'lab': True})
            record_scope('lab', target, {'source_kind': 'local-lab', 'retrieval_status': 'recorded',
                                        'in_scope': [{'kind': 'host', 'value': '127.0.0.1'}]})
            partner = Partnership('lab', target)
            partner.context('xixi_followup_scripted_development_protocol')
            budget = Budget(Limits(http_requests=20, seconds=20))
            state = {'decisions': [], 'validations': [], 'claims_confirmed': 0,
                     'protocol': 'Scripted local controls derived from genuine xixi follow-up; not model autonomy',
                     'control_results': []}
            def request(method, parent, child=None):
                return libbb.http_exchange(base, method, '/api/parents/' + parent,
                    {'X-Fixture-Actor': 'A', 'Content-Type': 'application/json'},
                    {'child': child} if child else None, 3, platform='lab', target=target, lab=True)
            controls = [('own-child', 'p-a', 'c-a'), ('foreign-child', 'p-a', 'c-b'),
                        ('missing-child', 'p-a', 'c-missing'), ('foreign-parent', 'p-b', 'c-a'),
                        ('shared-child', 'p-a', 'c-shared')]
            with budget.transport():
                for index, (name, parent, child) in enumerate(controls, 1):
                    handler.parents = {'p-a': {'owner': 'A', 'child': 'c-a'}, 'p-b': {'owner': 'B', 'child': 'c-b'}}
                    ident = f'D-{index:03d}'
                    decision = {'action': 'experiment', 'hypothesis': rc['research']['question'],
                        'reason': 'Test parent and child permission separately: ' + name,
                        'expected_invariant': rc['research']['invariant'],
                        'negative_control': 'Secure twin plus nonexistent, foreign and legitimately shared controls',
                        'partnership': [{'id': rc['id'], 'version': 2, 'action': 'USE',
                            'reason': 'xixi identified missing relationship-mutation test in earlier smoke'}] if index == 1 else []}
                    partner.prepare_decision(decision, ident)
                    before, delta, after = request('GET', parent), request('PATCH', parent, child), request('GET', parent)
                    observed = json.loads(after['text'])
                    expected_child = ('c-a' if secure else 'c-b') if name == 'foreign-child' else (
                        'c-shared' if name == 'shared-child' else 'c-b' if name == 'foreign-parent' else 'c-a')
                    assert handler.parents[parent]['child'] == expected_child
                    expected_status = {'own-child': 200, 'foreign-child': 422 if secure else 200,
                                       'missing-child': 404, 'foreign-parent': 403, 'shared-child': 200}[name]
                    assert delta['status'] == expected_status
                    if name == 'foreign-child':
                        assert ('fictional-B' not in after['text'] if secure else observed['marker'] == 'fictional-B')
                    result = {'id': ident, 'control': name, 'before_status': before['status'],
                        'delta_status': delta['status'], 'after_status': after['status'],
                        'stored_child': handler.parents[parent]['child'], 'response_marker': observed.get('marker'),
                        'response_sha256': after['response_sha256'], 'fixture_assertions_passed': True}
                    state['control_results'].append(result)
                    state['decisions'].append({**decision, 'id': ident, 'decision_source': 'scripted', 'observation': result})
                    partner.commit_decisions(state['decisions'])
            state['metrics'] = {'http_requests_total': handler.requests, 'model_invocations': 0,
                               'tokens': {}, 'seconds': budget.snapshot()['elapsed_seconds']}
            state['budget_admission'] = budget.snapshot()
            feedback = partner.finish(state)
            shutil.copytree(Path(tmp), output / target, ignore=shutil.ignore_patterns('.lock'))
            return {'target': target, 'http_requests': handler.requests, 'controls': state['control_results'],
                    'feedback': {'id': feedback['id'], 'version': 1}, 'engine_verdict': feedback['outcome'],
                    'scripted_fixture_assertions_passed': True, 'autonomous_acceptance': False}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-bundle', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists(): raise ValueError('Output must be fresh')
    report = {'rows': [trial(secure, args.source_bundle, args.output) for secure in (False, True)],
              'go': False, 'meaning': 'Genuine follow-up changed a scripted local protocol; no model or canonical confirmation.'}
    core.write_json(args.output / 'report.json', report)
    print(json.dumps(report, indent=2))

if __name__ == '__main__': main()
