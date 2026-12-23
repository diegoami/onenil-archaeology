#!/usr/bin/env python3
"""T545 (F540): the watched matches' table by side, player and position.

    python3 runs/T545/check.py --check                      derive every record's tables again from its own rows
    python3 runs/T545/check.py --record N COMMIT PATH...    write watched-r000N.json from the source records at COMMIT
                                                            (append-only: refuses to overwrite)

A record holds, per source, its path, commit, digest and the compact form (`table.extract`), so `--check` needs no
other branch; where the source commit is in the repository, `--check` also re-extracts from it.
"""
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t545_table', HERE / 'table.py')
TABLE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(TABLE)
_spec = importlib.util.spec_from_file_location('t545_reading', HERE / 'reading.py')
READING = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(READING)


def source(commit, path):
    """The bytes of `path` at `commit`, or None when the commit is not in this checkout."""
    got = subprocess.run(['git', 'show', f'{commit}:{path}'], cwd=ROOT, capture_output=True)
    return got.stdout if got.returncode == 0 else None


def build(commit, paths):
    matches = []
    for path in paths:
        raw = source(commit, path)
        if raw is None:
            raise SystemExit(f'{path}: not at {commit}')
        matches.append({'path': path, 'sha256': hashlib.sha256(raw).hexdigest(),
                        'data': TABLE.extract(json.loads(raw))})
    data = [m['data'] for m in matches]
    data = json.loads(json.dumps(data))
    return {'schema': 't545-watched/1', 'commit': commit, 'matches': matches,
            'by_position': TABLE.by_position(data), 'arrivals': TABLE.arrivals(data),
            'arrivals_by_side': TABLE.arrivals_by_side(data),
            'reordered': [TABLE.reorderings(m) for m in data]}


def record_problems(record):
    out = []
    record = json.loads(json.dumps(record))
    data = [m['data'] for m in record['matches']]
    if record['by_position'] != TABLE.by_position(data):
        out.append('by_position differs')
    if 'arrivals' in record and record['arrivals'] != TABLE.arrivals(data):
        out.append('arrivals differs')
    if 'arrivals_by_side' in record and record['arrivals_by_side'] != TABLE.arrivals_by_side(data):
        out.append('arrivals_by_side differs')
    if record['reordered'] != [TABLE.reorderings(m) for m in data]:
        out.append('reordered differs')
    for match in record['matches']:
        d = match['data']
        for player in d['players'].values():
            if not 0 <= player['yes'] <= player['calls']:
                out.append(f'{match["path"]}: more yes answers than calls')
        raw = source(record['commit'], match['path'])
        if raw is not None:
            if hashlib.sha256(raw).hexdigest() != match['sha256']:
                out.append(f'{match["path"]}: the source differs')
            elif {k: v for k, v in json.loads(json.dumps(TABLE.extract(json.loads(raw)))).items() if k in d} != d:
                out.append(f'{match["path"]}: the extraction differs')
    return out


def records():
    return sorted(HERE.glob('watched-r*.json'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', nargs='+', metavar=('N', 'COMMIT'))
    args = parser.parse_args()
    if args.record:
        number, commit, *paths = args.record
        with open(HERE / f'watched-r{int(number):04d}.json', 'x') as out:
            json.dump(build(commit, paths), out, separators=(',', ':'))
            out.write('\n')
        return 0
    problems = [f'{p.name}: {x}' for p in records() for x in record_problems(json.loads(p.read_text()))]
    if not records():
        problems = ['no record']
    problems += READING.problems()
    for path in sorted(HERE.glob('sides-r*.json')):
        for match in json.loads(path.read_text())['matches']:
            # side 1 (slots 1-11) is the home club in every entry: its calendar venue nibble is 1, the other's is not
            home, away = match['entries']['1-11'], match['entries']['12-22']
            if (home['calendar'][2] & 15, away['calendar'][2] & 15) != (1, 0) or home['calendar'][1] != away['club'] \
                    or away['calendar'][1] != home['club']:
                problems.append(f'{path.name}: {match["path"]}: side 1 is not the home club')
    for problem in problems:
        print(problem)
    print('T545 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
