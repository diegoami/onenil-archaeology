#!/usr/bin/env python3
"""T494: one append-only record per watched match, from the private capture of runs/T494/match.py. Digests and decoded values only.

    python3 runs/T494/record.py --record league8 [--harness-commit SHA]     writes runs/T494/match-league8-r0001.json
    python3 runs/T494/record.py --check                                     every record's digests, and against the capture where it is present

`--harness-commit` is for a match captured before match.py stored the harness code it ran under.
"""
import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / '.cache/oracle/T494'
KEEP = ('save', 'save_sha256', 'club', 'week_before', 'week_after', 'calendar_entry', 'eleven', 'draws', 'result_byte', 'goals_for', 'goals_against', 'image_sha256',
        'team_selections', 'key_waits', 'actions', 'screens', 'delays', 'goal_lists', 'harness', 'setting', 'policy', 'rows', 'range_215D', 'seconds', 'resumed_at')


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest()


def build(name, harness_commit=None):
    doc = json.load(gzip.open(OUT / name / 'match.json.gz', 'rt'))
    record = {'schema': 'watched-match/1', 'capture': name, **{k: doc[k] for k in KEEP if k in doc}}
    if harness_commit:
        record['harness'] = {'runtime/emul/match.py': {'commit': harness_commit}}
    if 'harness' not in record:
        sys.exit(f'{name}: the capture does not say which harness code it ran under; give --harness-commit')
    sequence = [(doc['chains'][i], n) for i, n in doc['draw_chain_n']]
    record['draw_sequence_sha256'] = digest(sequence)
    record['rows_sha256'] = digest(record['rows'])
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--record')
    ap.add_argument('--harness-commit')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.record:
        path = HERE / f'match-{a.record}-r0001.json'
        if path.exists():
            print(f'{path.name} exists: records are never overwritten (rule 13)')
            return 1
        path.write_text(json.dumps(build(a.record, a.harness_commit), separators=(',', ':')) + '\n')
        print('wrote', path.name)
        return 0
    if a.check:
        records = sorted(HERE.glob('match-*-r*.json'))
        for path in records:
            kept = json.loads(path.read_text())
            if digest(kept['rows']) != kept['rows_sha256']:
                print(path.name, 'rows digest differs')
                return 1
            if (OUT / kept['capture'] / 'match.json.gz').exists():
                commit = None
                if 'sha256' not in kept['harness']['runtime/emul/match.py']:
                    commit = kept['harness']['runtime/emul/match.py']['commit']
                if json.loads(json.dumps(build(kept['capture'], commit))) != kept:
                    print(path.name, 'the capture gives another record')
                    return 1
        print(f'T494 ok: {len(records)} match record(s)')
        return 0
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
