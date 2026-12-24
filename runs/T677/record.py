#!/usr/bin/env python3
"""T677 (F672): the tracked records, from the private probe files of runs/T677/probe.py and the private captures of T660 and T661. Keys, digests, counts and decoded values only: no screen text.

    python3 runs/T677/record.py [NAME-VARIANT ...]     writes runs/T677/<name>-<variant>-r0001.json (never over one that exists)
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T677'


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def digest(v):
    return sha(json.dumps(v, separators=(',', ':')).encode())


def load(path):
    with gzip.open(path, 'rt') as f:
        return json.load(f)


def capture_draws(task):
    d = load(ROOT / '.cache/oracle' / task / 'run/match.json.gz')
    chains = d['chains']
    return [[chains[c], n, v] for c, n, v in d['draw_chain_n_value']], d['image_sha256']


def first_difference(a, b):
    for k, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return k
    return None if len(a) == len(b) else min(len(a), len(b))


def build(path):
    d = load(path)
    seq, start = d['sequence'], d['from_draw']
    control, control_image = capture_draws(d['capture'])
    rest = control[start:]
    at = first_difference(seq, rest)
    marks, last = [], None
    for draw, what, state, squad in d['marks']:
        row = [draw, what, state, squad]
        if last is None or row[1:] != last[1:]:
            marks.append(row)
        last = row
    record = {k: d[k] for k in ('name', 'variant', 'capture', 'snapshot', 'snapshot_sha256', 'start_image_sha256', 'from_draw', 'state_at_snapshot', 'squad_at_snapshot', 'injured_at_snapshot', 'stopped', 'keys',
                                'state_at_end', 'squad_at_end', 'injured_at_end', 'ticks_after_key', 'image_sha256', 'result_keys')}
    for extra in ('state_at_key', 'swap', 'result_pressed'):
        if extra in d:
            record[extra] = d[extra]
    for extra in ('notice', 'result_screen'):
        if extra in d:
            record[extra] = {k: v for k, v in d[extra].items() if k != 'private_text'}
            record[extra]['screen_text_sha256'] = sha(d[extra]['private_text'].encode())
    record.update(schema='watched-stop/1', draws_total=d['draws'], draws_from_snapshot=len(seq), sequence_sha256=digest(seq),
                  control={'what': 'the capture itself from the same snapshot, no key of this run', 'draws_from_snapshot': len(rest), 'sequence_sha256': digest(rest), 'image_sha256': control_image,
                           'first_different_draw': None if at is None else start + at},
                  screens_count=len(d['screens']), screens_sha256=digest(d['screens']), screen_actions=[[a, k, act] for a, k, act, _ in d['screens'] if k == 'screen'][:200],
                  unknown_screens=[[a, sha(t.encode())] for a, _, t in d['unknown_screens']], marks=marks[:600], marks_count=len(marks))
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stems', nargs='*')
    ap.add_argument('--rev', default='r0001')
    a = ap.parse_args()
    stems = a.stems or sorted(p.name[:-len('.json.gz')] for p in OUT.glob('*.json.gz') if not p.name.endswith('next-week.json.gz') and 'smoke' not in p.name)
    for stem in stems:
        path = HERE / f'{stem}-{a.rev}.json'
        if path.exists():
            print(f'{path.name} exists: records are never overwritten (rule 13)')
            continue
        path.write_text(json.dumps(build(OUT / f'{stem}.json.gz'), separators=(',', ':')) + '\n')
        print('wrote', path.name)
    for source in OUT.glob('*-next-week.json.gz'):
        path = HERE / source.name.replace('.json.gz', '-r0001.json')
        if not path.exists():
            d = load(source)
            seq = d.pop('sequence')
            d.update(schema='watched-stop-next-week/1', sequence_sha256=digest(seq))
            path.write_text(json.dumps(d, separators=(',', ':')) + '\n')
            print('wrote', path.name)


if __name__ == '__main__':
    main()
