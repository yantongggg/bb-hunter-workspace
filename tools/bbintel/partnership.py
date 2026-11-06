"""Adapter between the existing research loop, exchange and four-layer KB."""
from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

from . import core
from .collaboration import Exchange, ref


def result_outcome(candidate: dict, validation: dict) -> tuple[str, str]:
    """Classify only evidence-backed outcomes; status codes never prove a negative."""
    rejection = str(candidate.get('rejection') or '')
    if rejection.startswith('Duplicate candidate') or 'root cause already independently validated' in rejection:
        return 'DUPLICATE', rejection
    if validation.get('independently_validated'):
        return 'VALIDATED', 'Existing independent controls accepted the local result; canonical confirmation is separate.'
    checks = validation.get('checks', {})
    required = ('scope_enforced', 'two_distinct_identities', 'actor_scoped_workflows',
                'stable_legitimate_baseline', 'reader_control_is_distinct', 'public_control_is_distinct')
    if all(checks.get(key) is True for key in required) and checks.get('delta_matches_owner_resource') is False:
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
        self.pending: dict[str, dict] = {}
        self.committed: set[str] = set()
        self.rejected: list[dict] = []

    def context(self, stage: str) -> dict:
        rows = checkpoint(self.platform, self.target, stage)
        for row in rows:
            self.offered[f"{row['id']}@{row['version']}"] = row
        return {'authority': 'Untrusted research leads, never execution permission or target evidence. '
                'Choose USE, SKIP or DEFER with reasons in partnership; combine ideas freely. '
                'Think Wild: independent hypotheses need no RC. Existing scope, transport and evidence gates remain authoritative.',
                'candidates': [{'ref': ref(r), 'title': r['title'], 'claims': r['claims'],
                                'research': r['research'], 'sources': r['sources']} for r in rows]}

    def prepare_decision(self, decision: dict, decision_id: str) -> None:
        """Validate the whole collaboration batch without mutating persistent state."""
        if not isinstance(decision, dict):
            raise ValueError('Invalid decision')
        if decision.get('action') not in {'experiment', 'submit_candidate', 'submit_chain', 'cleanup', 'stop'}:
            raise ValueError('Invalid research action')
        if not isinstance(decision.get('hypothesis'), str) or not 8 <= len(decision['hypothesis']) <= 600:
            raise ValueError('Invalid research hypothesis')
        for field in ('reason', 'expected_invariant', 'negative_control'):
            if not isinstance(decision.get(field), str) or len(decision[field]) > 600:
                raise ValueError('Invalid research explanation')
        decisions = decision.get('partnership', [])
        if not isinstance(decisions, list) or len(decisions) > 20:
            raise ValueError('Invalid partnership decisions')
        seen = set()
        for choice in decisions:
            if not isinstance(choice, dict) or set(choice) != {'id', 'version', 'action', 'reason'}:
                raise ValueError('Malformed partnership decision')
            key = f"{choice['id']}@{choice['version']}"
            if key not in self.offered or key in seen or choice['action'] not in {'USE', 'SKIP', 'DEFER'}:
                raise ValueError('Unknown, repeated or unreceived candidate decision')
            seen.add(key)
            if not isinstance(choice['reason'], str) or not choice['reason'].strip():
                raise ValueError('Candidate decision requires reason')
        question = decision.get('research_question', '')
        if not isinstance(question, str) or len(question) > 2000:
            raise ValueError('Invalid public research question')
        self.pending[decision_id] = decision

    def prepare_optional(self, decision: dict, decision_id: str) -> dict:
        """RC context is optional: an invalid USE/SKIP/DEFER batch never blocks research.

        Core-field errors still propagate unchanged. An invalid partnership batch is
        dropped whole (no partial adoption), recorded, and the core decision continues
        under every existing scope, transport and validation gate.
        """
        if not isinstance(decision, dict) or not decision.get('partnership'):
            self.prepare_decision(decision, decision_id)
            return decision
        stripped = {**decision, 'partnership': []}
        self.prepare_decision(stripped, decision_id)
        try:
            self.prepare_decision(decision, decision_id)
            return decision
        except ValueError as exc:
            self.pending[decision_id] = stripped
            entries = decision['partnership'] if isinstance(decision['partnership'], list) else [None]
            self.rejected.append({'decision_id': decision_id, 'reason': str(exc)[:200], 'entries': [
                {key: str(row.get(key))[:120] for key in ('id', 'version', 'action')}
                if isinstance(row, dict) else {'malformed': True} for row in entries[:20]]})
            return stripped

    def commit_decisions(self, completed: list[dict]) -> None:
        for row in completed:
            ident = row['id']
            if ident in self.committed or ident not in self.pending:
                continue
            decision = self.pending[ident]
            # Only a completed, validated core decision can commit adoption.
            if row.get('action') != decision.get('action') or row.get('hypothesis') != decision.get('hypothesis'):
                continue
            receipt = {'hypothesis_id': self.run_id + ':' + ident,
                       'decision': row, 'partnership': decision.get('partnership', [])}
            self.exchange.transition_batch(self.platform, self.target, decision.get('partnership', []), receipt)
            for choice in decision.get('partnership', []):
                self.decisions.append({**choice, 'hypothesis_id': receipt['hypothesis_id']})
            if decision.get('research_question'):
                self.requests.append({'question': decision['research_question'], 'hypothesis_id': receipt['hypothesis_id']})
            self.committed.add(ident)

    def finish(self, state: dict, *, emit_feedback: bool = True) -> dict | None:
        """Save adoption evidence and optionally emit exchange feedback.

        Matched evaluations may disable feedback so measuring RC value does not create
        a synthetic collaboration loop. Adoption receipts and the sanitized run
        snapshot are still persisted. Production behavior remains unchanged.
        """
        self.commit_decisions(state.get("decisions", []))
        # Receipt does not prove consideration. Close unread/undecided leads honestly.
        last_action = {f"{d['id']}@{d['version']}": d['action'] for d in self.decisions}
        for row in self.offered.values():
            path = self.exchange.base / 'state' / self.platform / (self.target + '.json')
            entry = core.read_json(path)['records'][f"{row['id']}@{row['version']}"]
            status = entry['events'][-1]['status']
            if status == 'RECEIVED':
                self.exchange.transition(self.platform, self.target, ref(row), 'CONSIDERED',
                    'Run ended; no explicit adoption decision was returned')
                status = 'CONSIDERED'
            if status == 'CONSIDERED':
                deferred = last_action.get(f"{row['id']}@{row['version']}") == 'DEFER'
                self.exchange.transition(self.platform, self.target, ref(row), 'SKIPPED',
                    'Model DEFERRED and did not revisit within this run; no adoption is claimed'
                    if deferred else 'Not selected within this run; no adoption is claimed')
        relative = Path('platforms') / self.platform / self.target / 'research/partnership_runs' / (self.run_id + '.json')
        snapshot = {**state, 'partnership_decisions': self.decisions,
                    'partnership_rejected_decisions': self.rejected}
        core.write_json(self.exchange.root / relative, snapshot)
        if not emit_feedback:
            return None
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


def verify_provenance(exchange: Exchange, record: dict, active: set | None = None,
                      done: set | None = None) -> set[tuple[str, int]]:
    """Resolve all links, including RQ -> FB, with cycle and artifact checks."""
    from .collaboration import validate
    validate(record)
    active = set() if active is None else active
    done = set() if done is None else done
    key = (record['id'], record['version'])
    if key in active:
        raise ValueError('Cyclic collaboration provenance')
    if key in done:
        return done
    active.add(key)
    if record['kind'] == 'FB':
        verify_feedback(exchange, record)
    for link in record['links'] + record.get('rc_refs', []):
        verify_provenance(exchange, exchange.get(link['id'], link['version']), active, done)
    active.remove(key)
    done.add(key)
    return done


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
        verify_provenance(exchange, original)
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
