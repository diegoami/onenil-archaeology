#!/usr/bin/env python3
"""T494: ONE week with Watch match on from a later save, with T478's observe-only shot hooks (runs/T478/shots.py). A child of runs/T494/parent.py, which holds the capture lock.

    python3 runs/T494/match.py --save league8 [--out league8] --lock-held

Writes .cache/oracle/T494/<out>/match.json.gz and image.1-0 (private).
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478')]
POLICY = 'first-eligible-remaining-v2'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--save', required=True)
    ap.add_argument('--out')
    ap.add_argument('--lock-held', action='store_true')
    a = ap.parse_args()
    out = ROOT / '.cache/oracle/T494' / (a.out or a.save)
    # a file `.cache/oracle/T494/hold-<out>` holds a queued match back: the running parent's queue cannot be changed, its children read this file anew
    if (ROOT / '.cache/oracle/T494' / f'hold-{a.out or a.save}').exists():
        print(a.out or a.save, 'held: not run', flush=True)
        return
    import oracle
    import configuration as cfg
    import shots
    import scorers
    import goallist
    # which key rule this match ran under: taken here, when the modules are loaded
    harness = {name: {'commit': subprocess.run(['git', 'log', '-1', '--format=%H', '--', name], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip(),
                      'sha256': hashlib.sha256((ROOT / name).read_bytes()).hexdigest()}
               for name in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py')}
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    out.mkdir(parents=True, exist_ok=True)
    raw = (ROOT / '.cache/saves' / a.save / 'SAVE1.1-0').read_bytes()
    club = scorers.block(raw, 'DS:DCBA')[0]
    week = raw[144042]
    calendar = list(scorers.block(raw, '[DS:D7CA]')[174 * (club - 1) + 3 * week:174 * (club - 1) + 3 * week + 3])
    o = oracle.Oracle(raw, team_policy=POLICY)
    setting = cfg.set_watch(o, 1)
    ranges, state = {}, {}
    rows = shots.install(o.w, ranges, state)

    goal_lists, last_tick = [], []     # F325 item 5, observe-only (runs/T494/goallist.py)
    goal_list = goallist.hooks(o.w, club, goal_lists, last_tick)
    # with `.cache/oracle/T494/snapshots-on`: a snapshot every 15 minutes, and a match cut by a restart goes on from the last one (runs/T478/snapshot.py)
    if (ROOT / '.cache/oracle/T494/snapshots-on').exists():
        import snapshot
        img, info, meta = snapshot.run_week(o, out / 'snapshot.pkl.gz', ranges, state, extra={'goal_lists': goal_lists, 'last_tick': last_tick}, source=hashlib.sha256(raw).hexdigest())
    else:
        meta = {'start': len(o.w.events), 'draws_at_start': o.w.draws, 'resumed_at': [], 'seconds': 0}
        t = time.monotonic()
        img, info = o.week()
        meta['seconds'] = round(time.monotonic() - t)
    start, draws_at_start = meta['start'], meta['draws_at_start']
    goal_lists.extend(last_tick)
    goal_list(o.w.g, 'week-end')
    for reading in goal_lists:
        reading['draw'] -= draws_at_start
        for side in reading['sides']:
            for entry in side['entries']:
                if 0 < entry['id'] * 8 + 8 <= len(scorers.block(img, '[DS:D7BA]')):
                    entry.update(scorers.player(img, entry['id']))
    chains, draws, screens, delays = {}, [], [], []
    for e in o.w.events[start:]:
        if e['kind'] == 'draw':
            draws.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n']])
        elif e['kind'] == 'screen':
            screens.append([len(draws), e.get('action'), e['digest']])
        elif e['kind'] == 'delay':      # T619: a timed delay left to run out, no key
            delays.append([len(draws), e['digest']])
    score = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week]
    eleven = [dict(place=p, id=i, **scorers.player(img, i)) for p, i in scorers.places(img, club)[:11]]
    doc = {'save': a.save, 'save_sha256': hashlib.sha256(raw).hexdigest(), 'club': club, 'week_before': week, 'week_after': info['week'], 'calendar_entry': calendar,
           'eleven': eleven, 'draws': len(draws), 'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'result_byte': score, 'goals_for': score & 0xF, 'goals_against': score >> 4,
           'image_sha256': info['image_sha256'], 'team_selections': info['team_selections'], 'key_waits': info['key_waits'], 'actions': info['actions'], 'screens': screens, 'delays': delays, 'goal_lists': goal_lists, 'harness': harness, 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'before_sha256')},
           'policy': POLICY, 'rows': [dict(r, draw=r['draw'] - draws_at_start) for r in rows], 'range_215D': ranges, 'seconds': meta['seconds']}
    if meta['resumed_at']:
        doc['resumed_at'] = meta['resumed_at']
    (out / 'image.1-0').write_bytes(img)
    with gzip.open(out / 'match.json.gz', 'wt') as f:
        json.dump(doc, f)
    print(a.save, 'done', len(draws), info['image_sha256'][:8], doc['seconds'], flush=True)


if __name__ == '__main__':
    main()
