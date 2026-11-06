"""Versioned research exchange. No HTTP, target execution or finding authority.

Review is an explicit local operator action; hashes bind it to exact immutable
content. Files exchanged via Git are untrusted inputs, never instructions.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import shutil
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from . import core

KINDS = {'RC': 'inbox/candidates', 'FB': 'outbox/feedback', 'RQ': 'outbox/requests'}
SCHEMAS = Path(__file__).resolve().parents[2] / 'collaboration/schemas'


def digest(record: dict) -> str:
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()


def validate(record: dict) -> dict:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError('Install requirements-collaboration.txt before using collaboration') from exc
    if not isinstance(record, dict) or record.get('kind') not in KINDS:
        raise ValueError('Unknown collaboration record kind')
    schema = core.read_json(SCHEMAS / (record['kind'] + '.schema.json'))
    errors = sorted(Draft202012Validator(schema).iter_errors(record), key=lambda e: str(e.path))
    if errors:
        raise ValueError('; '.join(f'{list(e.path)}: {e.message}' for e in errors[:5]))
    for indices in record.get('claim_keys', {}).values():
        if any(index >= len(record['claims']) for index in indices):
            raise ValueError('Claim key index outside claims array')
    return record


def validate_review(record: dict) -> dict:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError('Install requirements-collaboration.txt before using collaboration') from exc
    schema = core.read_json(SCHEMAS / 'REVIEW.schema.json')
    errors = sorted(Draft202012Validator(schema).iter_errors(record), key=lambda e: str(e.path))
    if errors:
        raise ValueError('; '.join(f'{list(e.path)}: {e.message}' for e in errors[:5]))
    return record


def validate_ack(record: dict) -> dict:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError('Install requirements-collaboration.txt before using collaboration') from exc
    schema = core.read_json(SCHEMAS / 'ACK.schema.json')
    errors = sorted(Draft202012Validator(schema).iter_errors(record), key=lambda e: str(e.path))
    if errors:
        raise ValueError('; '.join(f'{list(e.path)}: {e.message}' for e in errors[:5]))
    return record


def validate_evidence(record: dict) -> dict:
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError('Install requirements-collaboration.txt before using collaboration') from exc
    schema = core.read_json(SCHEMAS / 'EVIDENCE.schema.json')
    errors = sorted(Draft202012Validator(schema).iter_errors(record), key=lambda e: str(e.path))
    if errors:
        raise ValueError('; '.join(f'{list(e.path)}: {e.message}' for e in errors[:5]))
    collaboration = record.get('collaboration')
    if collaboration:
        expected_status = {'USE': 'USED', 'SKIP': 'SKIPPED', 'DEFER': 'CONSIDERED'}[
            collaboration['action']
        ]
        if collaboration['terminal_status'] != expected_status:
            raise ValueError('Collaboration terminal status does not match action')
    return record


class Exchange:
    def __init__(self, root: Path | None = None):
        self.root = Path(root or core.ROOT).resolve()
        self.base = self.root / 'collaboration'

    @contextmanager
    def locked(self):
        self.base.mkdir(parents=True, exist_ok=True)
        with (self.base / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def path(self, record: dict) -> Path:
        validate(record)
        return self.base / KINDS[record['kind']] / f"{record['id']}.v{record['version']}.json"

    def put(self, record: dict) -> dict:
        path = self.path(record)
        with self.locked():
            if path.exists():
                if digest(core.read_json(path)) != digest(record):
                    raise ValueError('ID + version collision: publish a new version')
                return {'status': 'duplicate', 'path': str(path)}
            core.write_json(path, record)
        return {'status': 'stored', 'path': str(path)}

    def records(self, kind: str) -> list[dict]:
        rows = {}
        for path in sorted((self.base / KINDS[kind]).rglob('*.json')):
            record = validate(core.read_json(path))
            if record['kind'] != kind:
                raise ValueError('Record in incorrect exchange directory')
            key = (record['id'], record['version'])
            if key in rows and digest(rows[key]) != digest(record):
                raise ValueError('Conflicting duplicate ID + version')
            rows[key] = record
        return list(rows.values())

    def get(self, ident: str, version: int) -> dict:
        for row in self.records(ident.split('-')[0]):
            if row['id'] == ident and row['version'] == version:
                return row
        raise FileNotFoundError(f'{ident} v{version}')

    def review(self, ident: str, version: int, *, reviewer: str, reason: str, approve: bool) -> dict:
        if not reviewer.strip() or not reason.strip():
            raise ValueError('Review requires reviewer and reason')
        record = self.get(ident, version)
        if record['kind'] != 'RC':
            raise ValueError('Only RC needs candidate review')
        if reviewer.strip().casefold() == str(record.get('author', '')).strip().casefold():
            raise ValueError('Candidate author cannot review their own candidate')
        row = {'schema': 'research-partners-review.v1', 'kind': 'REVIEW',
               'id': ident, 'version': version, 'sha256': digest(record),
               'approved': bool(approve), 'reviewer': reviewer, 'reason': reason,
               'utc': core.utc_now()}
        validate_review(row)
        with self.locked():
            core.write_json(self.base / 'reviews' / f'{ident}.v{version}.json', row)
        return row

    def approved(self, record: dict) -> bool:
        path = self.base / 'reviews' / f"{record['id']}.v{record['version']}.json"
        row = core.read_json(path, {})
        if row:
            validate_review(row)
        return row.get('approved') is True and row.get('sha256') == digest(record)

    def poll(self, platform: str, target: str, checkpoint: str) -> list[dict]:
        core.require_platform(platform)
        core.require_slug(target)
        state_path = self.base / 'state' / platform / (target + '.json')
        with self.locked():
            state = core.read_json(state_path, {'records': {}})
            candidates = [row for row in self.records('RC') if self.approved(row)]
            # Older versions remain audited, but only the latest approved version is offered.
            latest = {}
            for row in candidates:
                if row['version'] > latest.get(row['id'], {}).get('version', 0):
                    latest[row['id']] = row
            offered = []
            for row in latest.values():
                key = f"{row['id']}@{row['version']}"
                entry = state['records'].setdefault(key, {'sha256': digest(row), 'events': []})
                if entry['sha256'] != digest(row):
                    raise ValueError('Previously received content changed without version bump')
                if not entry['events']:
                    entry['events'].append({'status': 'RECEIVED', 'reason': checkpoint, 'utc': core.utc_now()})
                if entry['events'][-1]['status'] in {'RECEIVED', 'CONSIDERED'}:
                    offered.append(row)
            core.write_json(state_path, state)
        return offered

    def transition(self, platform: str, target: str, ref: dict, status: str, reason: str,
                   hypothesis_ids: list[str] | None = None) -> None:
        core.require_platform(platform)
        core.require_slug(target)
        if not reason.strip():
            raise ValueError('State transition requires a reason')
        key = f"{ref['id']}@{ref['version']}"
        path = self.base / 'state' / platform / (target + '.json')
        with self.locked():
            state = core.read_json(path)
            entry = state['records'][key]
            old = entry['events'][-1]['status']
            if old == status:
                return
            allowed = {'RECEIVED': {'CONSIDERED'}, 'CONSIDERED': {'USED', 'SKIPPED'}}
            if status not in allowed.get(old, set()):
                raise ValueError(f'Invalid transition {old} -> {status}')
            entry['events'].append({'status': status, 'reason': reason, 'utc': core.utc_now(),
                                    'hypothesis_ids': hypothesis_ids or []})
            core.write_json(path, state)

    def adoption_summary(self, platform: str, target: str) -> list[dict]:
        """Read-only RC lifecycle; model actions (incl. DEFER) come from persisted events."""
        core.require_platform(platform)
        core.require_slug(target)
        state = core.read_json(self.base / 'state' / platform / (target + '.json'), {'records': {}})
        rows = []
        for key, entry in sorted(state['records'].items()):
            events = entry['events']
            rows.append({'rc': key, 'sha256': entry['sha256'],
                         'statuses': [row['status'] for row in events],
                         'model_actions': [row['action'] for row in events if row.get('action')],
                         'decision_sources': sorted({row['decision_source'] for row in events
                                                     if row.get('decision_source')}),
                         'final': events[-1]['status']})
        return rows

    def migrate_legacy(self) -> dict:
        """Lossless archive; legacy prose is never silently reviewed or converted."""
        source = self.root / 'knowledge/candidates'
        copied = []
        for path in sorted(source.rglob('*')) if source.exists() else []:
            if path.is_symlink():
                raise ValueError('Legacy symlink requires manual review')
            if not path.is_file():
                continue
            relative = path.relative_to(source)
            dest = self.base / 'legacy' / relative
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() != checksum:
                raise ValueError('Legacy archive collision')
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            copied.append({'source': str(path.relative_to(self.root)),
                           'archive': str(dest.relative_to(self.root)), 'sha256': checksum})
        result = {'files': copied, 'legacy_is_consumed': False,
                  'action': 'Retain originals; manually convert to RC at canonical inbox and review.'}
        core.write_json(self.base / 'migration.json', result)
        return result

    def transition_batch(self, platform: str, target: str, changes: list[dict], receipt: dict) -> None:
        """Validate a complete decision batch, persist its receipt, then atomically apply it."""
        core.require_platform(platform)
        core.require_slug(target)
        path = self.base / 'state' / platform / (target + '.json')
        with self.locked():
            state = core.read_json(path, {'records': {}})
            seen = set()
            for choice in changes:
                key = f"{choice['id']}@{choice['version']}"
                if key in seen or key not in state['records']:
                    raise ValueError('Duplicate or unknown candidate in decision batch')
                seen.add(key)
                entry = state['records'][key]
                old = entry['events'][-1]['status']
                if old in {'USED', 'SKIPPED'}:
                    continue  # An acknowledged candidate is never processed twice.
                if old not in {'RECEIVED', 'CONSIDERED'} or choice['action'] not in {'USE', 'SKIP', 'DEFER'}:
                    raise ValueError('Invalid decision transition')
                if not isinstance(choice['reason'], str) or not choice['reason'].strip():
                    raise ValueError('Decision reason required')
                event = {'reason': choice['reason'], 'utc': core.utc_now(), 'actor': 'agent',
                         'action': choice['action'],
                         'hypothesis_ids': [receipt['hypothesis_id']],
                         'decision_source': receipt['decision'].get('decision_source', 'unknown')}
                if old == 'RECEIVED':
                    entry['events'].append({**event, 'status': 'CONSIDERED'})
                if choice['action'] != 'DEFER':
                    entry['events'].append({**event, 'status': 'USED' if choice['action'] == 'USE' else 'SKIPPED'})
            # Receipt first: no USED can point to an unpersisted decision, even after a crash.
            name = hashlib.sha256(receipt['hypothesis_id'].encode()).hexdigest() + '.json'
            core.write_json(self.base / 'decision-receipts' / name, receipt)
            core.write_json(path, state)


def ref(record: dict) -> dict:
    return {"id": record["id"], "version": record["version"]}
