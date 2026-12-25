#!/usr/bin/env python3
"""T705 (F698): one watched week from a start image onenil made (`oracle/T705/week-NN.1-0` on the Drive, NN the week to be played).

    python3 runs/T705/run.py NN [--lock-held] [--draws N]     N: stop after N draws (a smoke run)

The image is checked against runs/T705/images.json, loaded in a new session, Watch as it stands (it must be on), one week with match.py's own keys, nothing picked.
A snapshot every 15 minutes (runs/T478/snapshot.py); a restarted run goes on from it. Private output .cache/oracle/T705/out-week-NN.*.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478')]
OUT = ROOT / '.cache/oracle/T705'


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


class Enough(Exception):
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('week', type=int)
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--draws', type=int)
    a = ap.parse_args()
    import oracle
    import scorers
    import snapshot
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    name = f'week-{a.week:02d}'
    raw = (OUT / f'{name}.1-0').read_bytes()
    assert sha(raw) == json.loads((HERE / 'images.json').read_text())[name], 'not the image of the list'
    flags = scorers.block(raw, '[DS:D7D2]')[0xF2:0xF7]
    assert flags[0] == 1, 'Watch match is not on in the image'
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    w = o.w
    ticks = {'n': 0}

    def tick(g):
        ticks['n'] += 1
    w.g.code_hook('0AB9:7A02', tick)
    base = [None]

    def stop(g):
        if a.draws and w.draws - base[0] >= a.draws:
            raise Enough
    w.g.code_hook('24BC:0CFD', stop)
    stem = f'out-{name}' + ('-smoke' if a.draws else '')
    base[0] = w.draws
    meta, stopped, info = {}, None, None
    try:
        img, info, _ = snapshot.run_week(o, OUT / f'{stem}.pkl.gz', {}, {}, extra={}, source=sha(raw), into=meta)
    except Enough:
        img, stopped = o.image(), 'limit'
    events = w.events[meta['start']:]
    sequence = [[list(e['callers'][:6]), e['n'], e['value']] for e in events if e['kind'] == 'draw']
    club = scorers.block(raw, 'DS:DCBA')[0]
    week = raw[oracle.WEEK]
    result_byte = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week] if club else None
    doc = {'task': 'T705', 'week': a.week, 'start_image_sha256': sha(raw), 'flags_F2_F6': list(flags), 'club': club, 'week_before': week, 'week_after': img[oracle.WEEK],
           'draws': len(sequence), 'sequence_sha256': sha(json.dumps(sequence, separators=(',', ':')).encode()), 'image_sha256': sha(img), 'result_byte': result_byte,
           'goals_for': None if result_byte is None else result_byte & 0xF, 'goals_against': None if result_byte is None else result_byte >> 4,
           'calendar_entry': list(scorers.block(raw, '[DS:D7CA]')[174 * (club - 1) + 3 * week:174 * (club - 1) + 3 * week + 3]) if club else None,
           'team_selections': info['team_selections'] if info else None, 'screens': [[e.get('action'), e['digest']] for e in events if e['kind'] == 'screen'],
           'ticks_hooked': ticks['n'], 'resumed_at': meta.get('resumed_at', []), 'stopped': stopped}
    (OUT / f'{stem}.1-0').write_bytes(img)
    with gzip.open(OUT / f'{stem}-draws.json.gz', 'wt') as f:
        json.dump(sequence, f)
    (OUT / f'{stem}.json').write_text(json.dumps(doc) + '\n')
    print(stem, 'draws', len(sequence), 'image', doc['image_sha256'][:8], 'stopped', stopped, flush=True)


if __name__ == '__main__':
    main()
