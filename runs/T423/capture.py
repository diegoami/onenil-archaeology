#!/usr/bin/env python3
"""T423: weeks 1-9 of the shipped save with Watch match OFF (the setting onenil's Gates B and C compare), every RNG draw's call chain kept.

    python3 runs/T423/capture.py [--weeks 9]     takes .cache/capture.lock; about 40 s per week of Unicorn; writes .cache/oracle/T423/week-NN.json.gz (private)

The oracle (T160/T167 harness) starts from the shipped save, turns Watch match off through the original's Game configuration (runtime/emul/configuration.py, T167), and plays the weeks with the declared team
policy `first-eligible-remaining-v2` (the repair a week that asks for a team needs: week 7).
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T423'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
POLICY = 'first-eligible-remaining-v2'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weeks', type=int, default=9)
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    raw = SAVE.read_bytes()
    o = oracle.Oracle(raw, team_policy=POLICY)
    setting = cfg.set_watch(o, 0)
    for week in range(1, a.weeks + 1):
        t = time.time()
        start = len(o.w.events)
        img, info = o.week()
        ev = o.w.events[start:]
        chains, draws, marks = {}, [], []
        for e in ev:
            if e['kind'] == 'draw':
                i = chains.setdefault(tuple(e['callers'][:6]), len(chains))
                draws.append([i, e['n']])
            else:
                marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
        doc = {'week': info['week'], 'draws': len(draws), 'info_draws': info['draws'], 'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks,
               'image_sha256': info['image_sha256'], 'image_size': len(img), 'team_selections': info['team_selections'], 'key_waits': info['key_waits'], 'save_sha256': hashlib.sha256(raw).hexdigest(),
               'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'before_sha256')}, 'policy': POLICY}
        with gzip.open(OUT / f'week-{week:02d}.json.gz', 'wt') as f:
            json.dump(doc, f)
        with open(OUT / 'progress.log', 'a') as f:
            f.write(f"week {week}: {len(draws)} draws (oracle {info['draws']}), image {info['image_sha256'][:8]}, {round(time.time() - t)} s\n")
        print('week', week, len(draws), info['image_sha256'][:8], flush=True)


if __name__ == '__main__':
    main()
