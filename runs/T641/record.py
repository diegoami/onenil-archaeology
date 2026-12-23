#!/usr/bin/env python3
"""T641: the tracked records from the private outputs. Digests and decoded values only: no screen text, and of the data segment only the bytes named in NAMED with their values (the rest as a count and a digest).

    python3 runs/T641/record.py --record GROUP [GROUP ...]     writes runs/T641/<group>-r0001.json from .cache/oracle/T641/<group>-*.json (never overwritten)
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T641'
# data-segment bytes recorded with their values: the offer flags and counts, the key words, the actor, the screen flag, the pick words (F328), the ratings (F225), the counters D1D4-D1DB (F403)
NAMED = [0xD09F, 0x0D18, 0xD0BA, 0xD6DD, 0xD6DE, 0xD6DF, 0xD6E0, 0xD6E1, 0xD6E2, 0xDE88, 0xDE89, 0xDE8A, 0xDE8B] + list(range(0xCF5E, 0xCF72)) + list(range(0xD1D4, 0xD1DC)) + list(range(0xD676, 0xD686))


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest()


def ds_part(changes):
    return {'count': len(changes), 'digest': digest(changes), 'named': [c for c in changes if c[0] in NAMED]}


def variant(doc):
    out = {'keys': doc['keys'], 'waits': [{'draws': m['draws'], 'key': m['key'], 'D6E0': m['D6E0'], 'screen_sha256': m['screen']} for m in doc['menus']]}
    for key in ('error', 'order', 'kicks', 'shootout'):
        if key in doc:
            out[key] = doc[key]
    if 'per_kick' in doc:
        out['per_kick'] = [{'draws': len(k['draws']), 'sequence_sha256': digest(k['draws']), 'score_after': k['score_after']} for k in doc['per_kick']]
    at = doc.get('at_return')
    if at:
        out['at_return'] = {'draws': at['draws'], 'sequence_sha256': digest(at['sequence']), 'ds': ds_part(at['ds']), 'save': at['save']}
    after = doc.get('after')
    if after:
        out['after'] = {'draws': after['draws'], 'sequence_sha256': digest(after['sequence']), 'ds_count': len(after['ds_from_return']), 'save_bytes': len(after['save_from_return']), 'save_sha256': after['save_sha256']}
    return out


def build(group):
    files = sorted(OUT.glob(f'{group}-*.json'))
    if not files:
        sys.exit(f'{group}: no private output in {OUT}')
    docs = {f.stem[len(group) + 1:]: json.loads(f.read_text()) for f in files}
    hit = next(iter(docs.values()))['hit']
    return {'task': 'T641', 'group': group, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'hit': hit,
            'variants': {name: variant(doc) for name, doc in docs.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--record', nargs='+', required=True)
    a = ap.parse_args()
    for group in a.record:
        path = HERE / f'{group}-r0001.json'
        if path.exists():
            print(f'{path.name} exists: records are never overwritten (rule 13)')
            return 1
        path.write_text(json.dumps(build(group), separators=(',', ':')) + '\n')
        print('wrote', path.name, path.stat().st_size)
    return 0


if __name__ == '__main__':
    sys.exit(main())
