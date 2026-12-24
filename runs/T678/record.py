#!/usr/bin/env python3
"""T678: the tracked records from the private outputs: decoded values, counts, saved bytes by block and offset, digests. No screen text: each message is named by
this project's own word for it.

    python3 runs/T678/record.py     writes runs/T678/bench-r0001.json and computer-r0001.json (never overwritten)
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bench  # noqa: E402
import computer  # noqa: E402
import scenarios  # noqa: E402

OUT = bench.OUT
# name: a few words the message's row holds, lower case
MESSAGES = {'no-player': 'no player here', 'final-must-be-keeper': 'final substitute', 'illegal': 'illegal substitution', 'two-goalkeepers': 'two goalkeepers',
            'cannot-play': 'cannot play', 'nice-try': 'nice try', 'no-goalkeeper': 'no goalkeeper'}
NAME_TABLES = ('[DS:DCCC]', '[DS:DCD4]', '[DS:D7AA]')


def named(rows):
    out = []
    for row in rows:
        found = [name for name, part in MESSAGES.items() if part in row.lower()]
        if len(found) != 1:
            raise ValueError(f'a message this record does not know: {len(found)} names')
        out.append(found[0])
    return out


def pick(entry):
    out = dict(entry)
    for key in ('said', 'refused_at_first', 'play_game_refused', 'after_escape'):
        if key in out:
            out[key] = named(out[key])
    return out


def scenario(group, label):
    doc = json.loads((OUT / f'{group}-{label}.json').read_text())
    changes = doc.get('save_changes', [])
    if any(row[0] in NAME_TABLES for row in changes):
        raise ValueError(f'{group}-{label}: a change inside a name table')
    return {'plan': doc['plan'], 'pokes': doc['pokes'], 'counts_at_start': doc['start']['counts'], 'picks': [pick(p) for p in doc['picks']],
            'charged': [h['charged_player'] for h in doc['hits']], 'returned': doc.get('returned', False), 'counts_at_return': doc['counts_at_return'],
            'save_changes': changes, 'error': doc.get('error')}


def bench_record():
    groups = {}
    for name, group in scenarios.GROUPS.items():
        declared = json.loads((OUT / f'{name}.declared.json').read_text())
        first = json.loads((OUT / f'{name}-{next(iter(group["scenarios"]))}.json').read_text())
        groups[name] = {'from': declared['from'], 'edits': declared['edits'], 'edited_bytes': declared['bytes'], 'side': first['start']['side'],
                        'squad': first['start']['squad'], 'scenarios': {label: scenario(name, label) for label in group['scenarios']}}
    return {'groups': groups}


def computer_record():
    return {'jobs': {name: json.loads((OUT / f'computer-{name}.json').read_text()) for name in computer.JOBS}}


def main():
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=bench.ROOT, text=True).strip()
    common = {'task': 'T678', 'code_commit': head, 'team_policy': bench.POLICY, 'watch': 0}
    for name, build in (('bench', bench_record), ('computer', computer_record)):
        path = HERE / f'{name}-r0001.json'
        if path.exists():
            print(f'{path.name} exists: records are never overwritten (rule 13)')
            continue
        path.write_text(json.dumps({**common, **build()}, separators=(',', ':')) + '\n')
        print('wrote', path.name, path.stat().st_size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
