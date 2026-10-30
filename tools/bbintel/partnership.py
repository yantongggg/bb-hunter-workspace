"""Adapter between the existing research loop, exchange and four-layer KB."""
from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

from . import core
from .collaboration import Exchange, ref


def result_outcome(candidate: dict, validation: dict) -> tuple[str, str]:
    rejection = str(candidate.get('rejection') or '')
    if rejection.startswith('Duplicate candidate') or 'root cause already independently validated' in rejection:
        return 'DUPLICATE', rejection
    if validation.get('independently_validated'):
        return 'VALIDATED', 'Existing independent controls accepted the local result; canonical confirmation is separate.'
    checks = validation.get('checks', {})
    required = ('scope_enforced', 'two_distinct_identities', 'actor_scoped_workflows',
                'stable_legitimate_baseline', 'reader_control_is_distinct', 'public_control_is_distinct')
    if all(checks.get(k) is True for k in required) and checks.get('delta_matches_owner_resource') is False:
        return 'NEGATIVE', 'Controlled replay did not reproduce the proposed cross-identity disclosure in this run.'
    return 'INCONCLUSIVE', rejection or 'Independent controls were absent or incomplete.'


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
                    'Runtime evaluated disposition only; planner did not return an adoption decision', actor='runtime')
                status = 'CONSIDERED'
            if status == 'CONSIDERED':
                self.exchange.transition(self.platform, self.target, ref(row), 'SKIPPED',
                    'Deferred or not selected within this run; no adoption is claimed', actor='runtime')
        relative = Path('platforms') / self.platform / self.target / 'research/partnership_runs' / (self.run_id + '.json')
        snapshot = {**state, 'partnership_decisions': self.decisions}
        core.write_json(self.exchange.root / relative, snapshot)
        checksum = hashlib.sha256((self.exchange.root / relative).read_bytes()).hexdigest()
        metrics = state.get('metrics', {})
        validations = state.get('validations', []) + state.get('chain_validations', [])
        results = []
        for candidate in state.get('candidates', []) + state.get('chains', []):
            validation = next((v for v in validations if v.get('candidate_id', v.get('chain_id')) == candidate['id']), {})
            verdict, why = result_outcome(candidate, validation)
            decision_ids = candidate.get('decision_ids') or [candidate.get('decision_id', candidate['id'])]
            for ident in decision_ids:
                results.append({'hypothesis_id': self.run_id + ':' + ident, 'outcome': verdict,
                                'reason': why, 'evidence': [relative.as_posix()]})
        if state.get('interruption'):
            outcome, reason = 'BLOCKED', str(state['interruption'])
        elif any(v.get('independently_validated') for v in validations):
            outcome, reason = 'VALIDATED', 'Existing independent validator accepted local execution evidence; finding confirmation remains separate.'
        elif results and all(v['outcome'] == 'DUPLICATE' for v in results):
            outcome, reason = 'DUPLICATE', 'All submitted candidates duplicate existing validated roots.'
        elif results and all(v['outcome'] == 'NEGATIVE' for v in results):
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
              'rc_refs': [ref(r) for r in self.offered.values()], 'results': results, 'outcome': outcome, 'reason': reason,
              'metrics': {'http_requests': metrics.get('http_requests_total'),
                          'model_calls': metrics.get('model_invocations'), 'tokens': metrics.get('tokens') or (None if metrics.get('model_invocations') else {}),
                          'runtime_seconds': metrics.get('seconds')}}
        self.exchange.put(fb)
        if self.requests:
            for request in self.requests:
                request_from_feedback(self.exchange, fb, request['question'])
        elif outcome != 'VALIDATED':
            request_from_feedback(self.exchange, fb)
        return fb


def verify_feedback(exchange: Exchange, feedback: dict) -> Path:
    from .collaboration import validate
    validate(feedback)
    if feedback['kind'] != 'FB':
        raise ValueError('Expected FB')
    artifact = (exchange.root / feedback['run']['artifact']).resolve()
    if not artifact.is_relative_to(exchange.root) or not artifact.is_file():
        raise ValueError('Feedback artifact missing or outside workspace')
    if hashlib.sha256(artifact.read_bytes()).hexdigest() != feedback['run']['sha256']:
        raise ValueError('Feedback evidence hash mismatch')
    return artifact


def request_from_feedback(exchange: Exchange, feedback: dict, question: str = '') -> dict:
    verify_feedback(exchange, feedback)
    gap = {'NEGATIVE': 'negative_result', 'BLOCKED': 'blocked_execution',
           'DUPLICATE': 'missing_precondition'}.get(feedback['outcome'], 'inconclusive_result')
    rq = {'schema': 'research-partners.v1', 'kind': 'RQ',
          'id': 'RQ-' + hashlib.sha256((feedback['id'] + question).encode()).hexdigest()[:24].upper(),
          'version': 1, 'author': 'BB Hunter Agent', 'created_utc': feedback['created_utc'],
          'title': 'Public research gap: ' + feedback['run']['target'],
          'claims': [{'text': feedback['reason'], 'label': 'OBSERVED',
                      'evidence': [feedback['run']['artifact']]}], 'links': [ref(feedback)],
          'question': question or ('Find public alternative explanations, missing prerequisites and falsifiers '
                                   'for this result. Execution may be blocked; do not infer a target vulnerability. '
                                   + feedback['reason']),
          'allowed_work': 'public_research_only', 'execution_authorized': False,
          'priority': 'high' if feedback['outcome'] == 'BLOCKED' else 'normal', 'gap': gap}
    exchange.put(rq)
    return rq


def follow_up(exchange: Exchange, candidate: dict) -> dict:
    """Accept externally authored follow-up; no invented xixi response or auto-review."""
    from .collaboration import validate
    validate(candidate)
    if candidate['kind'] != 'RC':
        raise ValueError('Follow-up must be an RC')
    linked = [r for r in candidate['links'] if r['id'].startswith(('FB-', 'RQ-'))]
    if not linked:
        raise ValueError('Follow-up must link feedback or a research request')
    for reference in linked:
        original = exchange.get(reference['id'], reference['version'])
        if original['kind'] == 'FB':
            verify_feedback(exchange, original)
    result = exchange.put(candidate)
    sync = exchange.base / 'follow-ups' / f"{candidate['id']}.v{candidate['version']}.json"
    core.write_json(sync, {'candidate': ref(candidate), 'answers': linked,
                          'review_required': True, 'next_question': candidate['research']['question']})
    return result


def curate_candidate(exchange: Exchange, candidate: dict) -> list[str]:
    """Link reviewed source records to the existing KB; never promote a technique."""
    if exchange.root != core.ROOT.resolve() or not exchange.approved(candidate):
        raise ValueError('Curating requires a reviewed candidate in the active workspace')
    from .knowledge import LAYER_DIRS, save_source, sources
    if LAYER_DIRS[1].resolve() != (exchange.root / 'knowledge/layer1-sources').resolve():
        raise ValueError('KB data root differs from exchange root; configure both roots together')
    existing = {r.get('url'): r for r in sources()}
    linked = []
    for source in candidate['sources']:
        ident = existing.get(source['url'], {}).get('id') or ('SRC-RC-' + hashlib.sha256(source['url'].encode()).hexdigest()[:24].upper())
        from .knowledge import layer_dir
        path = layer_dir(1) / (ident + '.json')
        if not path.exists():
            save_source({'id': ident, 'title': source['title'], 'url': source['url'],
                         'published': source['published'], 'verification_status': 'unverified',
                         'pipeline_status': 'source_recorded', 'collaboration_ref': ref(candidate)})
        linked.append(ident)
    core.write_json(exchange.base / 'knowledge-links' / f"{candidate['id']}.v{candidate['version']}.json",
                    {'candidate': ref(candidate), 'layer1_source_ids': linked,
                     'promotion': 'Existing Knowledge Curator validation and review pipeline only'})
    return linked
