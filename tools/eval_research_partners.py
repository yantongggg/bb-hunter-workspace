#!/usr/bin/env python3
"""Real HTTP smoke evidence and a model comparison; no fake fallback success.

All target state is temporary. Only explicitly selected sanitized exchange/run
artifacts are copied to the requested output directory. Existing execution and
independent validation code is reused unchanged.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import shutil
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from bbintel import core
from bbintel.agent_runner import CodexResearchPlanner
from bbintel.collaboration import Exchange
from bbintel.deterministic_research import DeterministicResearchPlanner
from bbintel.scope import record_scope
from bbintel.evaluation_budget import Budget, BoundedPlanner, Limits
from bbintel.web_research import run_web_research
from eval_generalized_loop import fixture, fixture_sha256


class RawContext:
    """Ablation adapter only; same model, schema, executor and safety constraints."""
    decision_source = 'model'

    def __init__(self, planner): self.planner = planner
    @property
    def invocations(self): return self.planner.invocations
    def configure_isolation(self, **kwargs): self.planner.configure_isolation(**kwargs)
    def decide(self, context):
        keep = {'phase', 'objective', 'identities', 'endpoints', 'observation_graph',
                'steps_remaining', 'recent_decisions', 'attempted_experiments',
                'independent_validation_available'}
        return self.planner.decide({k: v for k, v in context.items() if k in keep})


def trial(arm, vulnerable, rc, output, budget, limits, seed):
    identifiers = tuple('VEH-' + hashlib.sha256(f'{seed}:{i}'.encode()).hexdigest()[:12] for i in (0, 1))
    handler, _ = fixture('nested', vulnerable, frozen_identifiers=identifiers)
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    label = arm + ('-vulnerable' if vulnerable else '-secure')
    try:
        with tempfile.TemporaryDirectory(prefix='bb-partnership-') as tmp, patch.object(core, 'ROOT', Path(tmp)):
            e = Exchange()
            if arm in {'xixi', 'deterministic-smoke'}:
                e.put(rc)
                e.review(rc['id'], rc['version'], reviewer='implementation-agent',
                         reason='Review of externally supplied public research; analogy only, no execution authority', approve=True)
            target = core.target_dir('lab', 'comparison-lab')
            core.write_json(target / 'target.json', {
                'base_url': f'http://127.0.0.1:{server.server_port}', 'lab': True,
                'research_mode': 'generalized', 'entrypoints': ['/'], 'research_profile': 'isolated_lab',
                'actors': {a: {'auth': {'kind': 'cookie', 'env': 'PARTNER_' + a, 'cookie_name': 'sid'}}
                           for a in ('A', 'B')}})
            record_scope('lab', 'comparison-lab', {'source_kind': 'local-lab', 'retrieval_status': 'recorded',
                                                   'in_scope': [{'kind': 'host', 'value': '127.0.0.1'}]})
            planner = DeterministicResearchPlanner() if arm == 'deterministic-smoke' else CodexResearchPlanner(timeout=30)
            if arm == 'raw-context-ablation': planner = RawContext(planner)
            admission = Budget(limits)
            planner = BoundedPlanner(planner, admission)
            with patch.dict(os.environ, {'PARTNER_A': 'cookie-a', 'PARTNER_B': 'cookie-b'}), admission.transport():
                state = run_web_research('lab', 'comparison-lab', max_experiments=budget,
                                        planner=planner, collaboration=arm in {'xixi', 'deterministic-smoke'})
            destination = output / label
            destination.mkdir(parents=True, exist_ok=True)
            core.write_json(destination / 'state.json', state)
            # Preserve paths relative to the artifact bundle, so FB hashes remain verifiable.
            for name in ('collaboration', 'platforms/lab/comparison-lab/research/partnership_runs'):
                src = Path(tmp) / name
                if src.exists(): shutil.copytree(src, destination / name, dirs_exist_ok=True,
                                                ignore=shutil.ignore_patterns('.lock'))
            metrics = state['metrics']
            validations = state.get('validations', [])
            validated = [r for r in validations if r.get('independently_validated')]
            candidates = state.get('candidates', [])[:5]
            ids = {r['id'] for r in candidates}
            top_hits = sum(r.get('candidate_id') in ids and r.get('independently_validated') and vulnerable
                           for r in validations)
            blocked = bool(state.get('interruption'))
            return {'arm': arm, 'scenario': 'vulnerable' if vulnerable else 'secure',
                    'fixture_sha256': fixture_sha256('nested', vulnerable), 'experiment_budget': budget,
                    'frozen_identifiers_sha256': hashlib.sha256(json.dumps(identifiers).encode()).hexdigest(),
                    'budget_admission': admission.snapshot(),
                    'status': 'BLOCKED' if blocked else 'COMPLETE', 'failure': state.get('interruption'),
                    'top5_precision': None if blocked or not candidates else top_hits / len(candidates),
                    'top5_denominator': len(candidates),
                    'independently_validated_root_causes': None if blocked else len({r['root_cause_key'] for r in validated}),
                    'false_confirmations': None if blocked else (len(validated) if not vulnerable else 0),
                    'http_requests': handler.requests, 'engine_http_requests': metrics['http_requests_total'],
                    'model_calls': metrics['model_invocations'],
                    'successful_model_responses': metrics['successful_model_responses'],
                    'tokens': metrics['tokens'] or (None if metrics['model_invocations'] else {}),
                    'runtime_seconds': metrics['seconds'],
                    'artifact': label + '/state.json'}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--mode', choices=['smoke', 'comparison'], required=True)
    parser.add_argument('--budget', type=int, default=8)
    parser.add_argument('--request-cap', type=int, default=40)
    parser.add_argument('--call-cap', type=int, default=14)
    parser.add_argument('--token-cap', type=int, default=20000)
    parser.add_argument('--seconds-cap', type=float, default=60)
    parser.add_argument('--seed', default='partners-heldout-20261030')
    args = parser.parse_args()
    limits = Limits(args.request_cap, args.call_cap, args.token_cap, args.seconds_cap)
    if args.output.exists():
        raise ValueError('Use a fresh output directory to preserve earlier evidence')
    rc = core.read_json(args.candidate)
    arms = ['deterministic-smoke'] if args.mode == 'smoke' else ['raw-context-ablation', 'current', 'xixi']
    rows = [trial(arm, vulnerable, rc, args.output, args.budget, limits, args.seed)
            for arm in arms for vulnerable in (True, False)]
    result = {'schema': 'research-partners.evaluation.v1', 'mode': args.mode,
              'fixture_source_sha256': hashlib.sha256(Path(__file__).with_name('eval_generalized_loop.py').read_bytes()).hexdigest(),
              'rows': rows, 'go': False,
              'interpretation': 'Operational deterministic smoke is not autonomous or benefit evidence.' if args.mode == 'smoke'
              else 'No uplift claim: blocked rows are unmeasured. Raw is a context ablation, not a separately validated baseline. '
                   'IDs and admission budgets are frozen across arms. The existing Codex adapter lacks an enforceable total-token cap, '
                   'so bounded comparison refuses inference; a cap-capable authorized adapter and independent Raw baseline remain required.'}
    core.write_json(args.output / 'report.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
