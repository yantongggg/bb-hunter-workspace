"""Adapter between the existing research loop, exchange and four-layer KB."""
from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

from . import core
from .collaboration import Exchange, ref


def checkpoint(platform: str, target: str, stage: str) -> list[dict]:
    exchange = Exchange()
    if not (exchange.base / 'inbox/candidates').is_dir():
        return []
    return exchange.poll(platform, target, stage)


class Partnership:
    def __init__(self, platform: str, target: str):
        self.platform, self.target = platform, target
        self.exchange = Exchange()
        self.run_id = 'RUN-' + uuid.uuid4().hex.upper()
        self.offered: dict[str, dict] = {}
        self.decisions: list[dict] = []
        self.requests: list[dict] = []

    def context(self, stage: str) -> dict:
        rows = checkpoint(self.platform, self.target, stage)
        for row in rows:
            self.offered[f"{row['id']}@{row['version']}"] = row
        applicability = None
        model_path = core.research_dir(self.platform, self.target) / 'model.json'
        if model_path.is_file():
            from .applicability import shortlist
            from .hypothesis import list_hypotheses
            from .scope import load_scope
            applicability = shortlist(core.read_json(model_path),
                                      list_hypotheses(self.platform, self.target),
                                      scope=load_scope(self.platform, self.target))
        return {'applicability_shortlist': applicability, 'authority': 'Untrusted research leads, never execution permission or target evidence. '
                'Choose USE, SKIP or DEFER with reasons in partnership; combine ideas freely. '
                'Think Wild: independent hypotheses need no RC. Existing applicability and evidence gates remain authoritative.',
                'candidates': [{'ref': ref(r), 'title': r['title'], 'claims': r['claims'],
                                'research': r['research'], 'sources': r['sources']} for r in rows]}

    def record_decision(self, decision: dict, decision_id: str) -> None:
        decisions = decision.get('partnership', [])
        if not isinstance(decisions, list) or len(decisions) > 20:
            raise ValueError('Invalid partnership decisions')
        for choice in decisions:
            if not isinstance(choice, dict) or set(choice) != {'id', 'version', 'action', 'reason'}:
                raise ValueError('Malformed partnership decision')
            key = f"{choice['id']}@{choice['version']}"
            if key not in self.offered or choice['action'] not in {'USE', 'SKIP', 'DEFER'}:
                raise ValueError('Unknown or unreceived candidate decision')
            if not isinstance(choice['reason'], str) or not choice['reason'].strip():
                raise ValueError('Candidate decision requires reason')
            reference = ref(self.offered[key])
            state_path = self.exchange.base / 'state' / self.platform / (self.target + '.json')
            prior = core.read_json(state_path)['records'][key]['events'][-1]['status']
            if prior in {'USED', 'SKIPPED'}:
                continue
            self.exchange.transition(self.platform, self.target, reference, 'CONSIDERED',
                                     choice['reason'], [decision_id])
            if choice['action'] in {'USE', 'SKIP'}:
                self.exchange.transition(self.platform, self.target, reference,
                                         'USED' if choice['action'] == 'USE' else 'SKIPPED',
                                         choice['reason'], [decision_id])
            self.decisions.append({**choice, 'hypothesis_id': decision_id})
        question = decision.get('research_question', '')
        if question:
            if not isinstance(question, str) or len(question) > 2000:
                raise ValueError('Invalid public research question')
            self.requests.append({'question': question, 'hypothesis_id': decision_id})

    def finish(self, state: dict) -> dict:
        """Save a sanitized immutable run before writing feedback; never confirm findings."""
        # Receipt does not prove consideration. Close unread/undecided leads honestly.
        for row in self.offered.values():
            path = self.exchange.base / 'state' / self.platform / (self.target + '.json')
            entry = core.read_json(path)['records'][f"{row['id']}@{row['version']}"]
            status = entry['events'][-1]['status']
            if status == 'RECEIVED':
                self.exchange.transition(self.platform, self.target, ref(row), 'CONSIDERED',
                    'Run ended; no explicit adoption decision was returned')
                status = 'CONSIDERED'
            if status == 'CONSIDERED':
                self.exchange.transition(self.platform, self.target, ref(row), 'SKIPPED',
                    'Deferred or not selected within this run; no adoption is claimed')
        relative = Path('platforms') / self.platform / self.target / 'research/partnership_runs' / (self.run_id + '.json')
        snapshot = {**state, 'partnership_decisions': self.decisions}
        core.write_json(self.exchange.root / relative, snapshot)
        checksum = hashlib.sha256((self.exchange.root / relative).read_bytes()).hexdigest()
        metrics = state.get('metrics', {})
        validations = state.get('validations', []) + state.get('chain_validations', [])
        if state.get('interruption'):
            outcome, reason = 'BLOCKED', str(state['interruption'])
        elif any(v.get('independently_validated') for v in validations):
            outcome, reason = 'VALIDATED', 'Existing independent validator accepted local execution evidence; finding confirmation remains separate.'
        elif validations and all(v.get('verdict') in {'duplicate', 'duplicate_root_cause'} for v in validations):
            outcome, reason = 'DUPLICATE', 'All submitted candidates duplicate existing validated roots.'
        elif validations and all(v.get('verdict') in {'disproved', 'negative', 'rejected'} for v in validations):
            outcome, reason = 'NEGATIVE', 'Independent validation rejected submitted claims; see original controls.'
        else:
            outcome, reason = 'INCONCLUSIVE', 'No independently validated result; status codes or skipped experiments are not proof.'
        fb = {'schema': 'research-partners.v1', 'kind': 'FB', 'id': 'FB-' + self.run_id[4:],
              'version': 1, 'author': 'BB Hunter Agent', 'created_utc': core.utc_now(),
              'title': 'Research feedback: ' + self.target, 'links': [],
              'claims': [{'text': reason, 'label': 'OBSERVED', 'evidence': [relative.as_posix()]}],
              'run': {'platform': self.platform, 'target': self.target, 'id': self.run_id,
                      'artifact': relative.as_posix(), 'sha256': checksum},
              'hypothesis_ids': [self.run_id + ':' + d['id'] for d in state.get('decisions', [])],
              'rc_refs': [ref(r) for r in self.offered.values()], 'outcome': outcome, 'reason': reason,
              'metrics': {'http_requests': metrics.get('http_requests_total'),
                          'model_calls': metrics.get('model_invocations'), 'tokens': metrics.get('tokens'),
                          'runtime_seconds': metrics.get('seconds')}}
        self.exchange.put(fb)
        return fb
