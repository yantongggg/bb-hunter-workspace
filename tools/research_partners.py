#!/usr/bin/env python3
"""Operator bridge for research records; never executes target requests."""
import argparse
import json

from bbintel.collaboration import Exchange, digest, ref, validate
from bbintel import core
from bbintel.partnership import curate_candidate, follow_up, verify_feedback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    from pathlib import Path
    parser.add_argument('--root', type=Path, help='Exchange workspace or isolated evidence bundle')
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
    args = parser.parse_args()
    e = Exchange(args.root)
    if args.action in {'validate', 'put', 'follow-up'}:
        from pathlib import Path
        record = validate(core.read_json(Path(args.file)))
        result = record if args.action == 'validate' else e.put(record) if args.action == 'put' else follow_up(e, record)
    elif args.action == 'review':
        result = e.review(args.id, args.version, reviewer=args.reviewer, reason=args.reason, approve=args.approve)
    elif args.action == 'curate':
        result = curate_candidate(e, e.get(args.id, args.version))
    elif args.action == 'poll':
        result = e.poll(args.platform, args.target, args.checkpoint)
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
                if row['kind'] == 'FB': verify_feedback(e, row)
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
