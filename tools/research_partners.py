#!/usr/bin/env python3
"""Operator bridge for research records; never executes target requests."""
import argparse
import json
import subprocess
from pathlib import Path

from bbintel.collaboration import Exchange, digest, ref, validate
from bbintel import core
from bbintel.git_exchange import GitExchangeTransport
from bbintel.partnership import curate_candidate, follow_up, verify_feedback, verify_provenance


def add_git_location(parser):
    parser.add_argument('--remote', default='origin',
                        help='Git remote name, URL, or local bare repository path')
    parser.add_argument('--branch', default='research-partnership-exchange')


def resolve_remote(value: str, root: Path) -> str:
    result = subprocess.run(['git', '-C', str(root), 'remote', 'get-url', value],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=core.ROOT,
                        help='Local BB Hunter data root; defaults to this checkout')
    sub = parser.add_subparsers(dest='action', required=True)
    for action in ('validate', 'put', 'follow-up'):
        sub.add_parser(action).add_argument('file')
    review = sub.add_parser('review')
    for field in ('id', 'version', 'reviewer', 'reason'):
        review.add_argument('--' + field, required=True, type=int if field == 'version' else str)
    review.add_argument('--approve', action='store_true')
    curate = sub.add_parser('curate')
    curate.add_argument('--id', required=True)
    curate.add_argument('--version', type=int, required=True)
    poll = sub.add_parser('poll')
    poll.add_argument('--platform', required=True)
    poll.add_argument('--target', required=True)
    poll.add_argument('--checkpoint', default='operator')
    for action in ('outbox', 'ack'):
        command = sub.add_parser(action)
        command.add_argument('--consumer', required=True)
        if action == 'ack':
            command.add_argument('--id', required=True)
            command.add_argument('--version', type=int, required=True)
    sub.add_parser('migrate-legacy')
    adoption = sub.add_parser('adoption')
    adoption.add_argument('--platform', required=True)
    adoption.add_argument('--target', required=True)
    publish = sub.add_parser('git-publish')
    publish.add_argument('file', type=Path)
    publish.add_argument('--role', required=True, choices=('xixi', 'bb-hunter'))
    publish.add_argument('--evidence-root', type=Path)
    add_git_location(publish)
    publish_evidence = sub.add_parser('git-publish-evidence')
    publish_evidence.add_argument('file', type=Path)
    add_git_location(publish_evidence)
    remote_review = sub.add_parser('git-review')
    for field in ('id', 'version', 'reviewer', 'reason'):
        remote_review.add_argument('--' + field, required=True,
                                   type=int if field == 'version' else str)
    remote_review.add_argument('--approve', action='store_true')
    add_git_location(remote_review)
    remote_sync = sub.add_parser('git-sync')
    add_git_location(remote_sync)
    remote_outbox = sub.add_parser('git-outbox')
    add_git_location(remote_outbox)
    remote_ack = sub.add_parser('git-ack')
    remote_ack.add_argument('--id', required=True)
    remote_ack.add_argument('--version', required=True, type=int)
    add_git_location(remote_ack)
    args = parser.parse_args()
    root = args.root.resolve()
    e = Exchange(root)
    if args.action.startswith('git-'):
        remote = resolve_remote(args.remote, root)
        role = {'git-review': 'reviewer', 'git-sync': 'bb-hunter',
                'git-outbox': 'xixi', 'git-ack': 'xixi'}.get(args.action,
                getattr(args, 'role', ''))
        if args.action == 'git-publish-evidence':
            role = 'bb-hunter'
        transport = GitExchangeTransport(remote=remote, branch=args.branch, role=role)
        if args.action == 'git-publish':
            record = validate(core.read_json(args.file))
            evidence = Exchange(args.evidence_root.resolve()) if args.evidence_root else None
            result = transport.publish_record(record, evidence_exchange=evidence)
        elif args.action == 'git-publish-evidence':
            result = transport.publish_evidence(core.read_json(args.file))
        elif args.action == 'git-review':
            result = transport.publish_review(args.id, args.version, approve=args.approve,
                                              reviewer=args.reviewer, reason=args.reason)
        elif args.action == 'git-sync':
            result = transport.sync_candidates(e)
        elif args.action == 'git-outbox':
            result = transport.fetch_outbox()
        else:
            result = transport.acknowledge(args.id, args.version)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    if args.action in {'validate', 'put', 'follow-up'}:
        record = validate(core.read_json(Path(args.file)))
        result = record if args.action == 'validate' else e.put(record) if args.action == 'put' else follow_up(e, record)
    elif args.action == 'review':
        result = e.review(args.id, args.version, reviewer=args.reviewer, reason=args.reason, approve=args.approve)
    elif args.action == 'curate':
        result = curate_candidate(e, e.get(args.id, args.version))
    elif args.action == 'poll':
        result = e.poll(args.platform, args.target, args.checkpoint)
    elif args.action == 'adoption':
        result = e.adoption_summary(args.platform, args.target)
    elif args.action == 'migrate-legacy':
        result = e.migrate_legacy()
    else:
        core.require_slug(args.consumer, 'consumer')
        path = e.base / 'consumers' / (args.consumer + '.json')
        with e.locked():
            cursor = core.read_json(path, {})
            if args.action == 'ack':
                row = e.get(args.id, args.version)
                if row['kind'] == 'RC':
                    raise ValueError('Outbox acknowledgment requires FB or RQ')
                verify_provenance(e, row)
                cursor[f"{row['id']}@{row['version']}"] = digest(row)
                core.write_json(path, cursor)
                result = {'acknowledged': ref(row)}
            else:
                result = []
                for kind in ('FB', 'RQ'):
                    for row in e.records(kind):
                        key = f"{row['id']}@{row['version']}"
                        if key in cursor and cursor[key] != digest(row):
                            raise ValueError('Acknowledged record mutated without version bump')
                        if key not in cursor: result.append(row)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
