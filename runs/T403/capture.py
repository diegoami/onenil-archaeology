#!/usr/bin/env python3
"""T403: run the shipped save's week 1 with Watch match ON in the oracle (T160/T167 harness) and keep every RNG draw's call chain.

    python3 runs/T403/capture.py [--weeks 1]     takes .cache/capture.lock; about 3 hours of Unicorn per watched week; writes .cache/oracle/T403/week-NN.json.gz (private) and
                                                 appends a progress line to .cache/oracle/T403/progress.log. The record (`census-r0001.json`) is derived from those files by `check.py --record`.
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
OUT = ROOT / '.cache/oracle/T403'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weeks', type=int, default=1)
    a = ap.parse_args()
    import oracle
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    raw = SAVE.read_bytes()
    o = oracle.Oracle(raw)
    for week in range(1, a.weeks + 1):
        t = time.time()
        start = len(o.w.events)
        img, info = o.week()
        ev = o.w.events[start:]
        chains, table, draws, marks = {}, [], [], []
        for k, e in enumerate(ev):
            if e['kind'] == 'draw':
                chain = tuple(e['callers'][:6])
                i = chains.setdefault(chain, len(chains))
                draws.append([i, e['n']])
            else:
                marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
        doc = {'week': info['week'], 'draws': len(draws), 'info_draws': info['draws'], 'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks,
               'image_sha256': info['image_sha256'], 'seconds': round(time.time() - t), 'save_sha256': hashlib.sha256(raw).hexdigest()}
        with gzip.open(OUT / f'week-{week:02d}.json.gz', 'wt') as f:
            json.dump(doc, f)
        with open(OUT / 'progress.log', 'a') as f:
            f.write(f"week {week}: {len(draws)} draws (oracle {info['draws']}), {doc['seconds']} s\n")
        print('week', week, len(draws), doc['seconds'], flush=True)


if __name__ == '__main__':
    main()
