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
    ap.add_argument('--resume-from', help='an image of the oracle chain (T160) the week before the first week to capture: the capture then starts at the week after it; its digest must equal that of the captured week')
    ap.add_argument('--first-week', type=int, default=1)
    a = ap.parse_args()
    import oracle
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    raw = Path(a.resume_from).read_bytes() if a.resume_from else SAVE.read_bytes()
    o = oracle.Oracle(raw)
    for week in range(a.first_week, a.first_week + a.weeks):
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
               'image_sha256': info['image_sha256'], 'seconds': round(time.time() - t), 'save_sha256': hashlib.sha256(raw).hexdigest() if not a.resume_from else None, 'resumed_from_sha256': hashlib.sha256(raw).hexdigest() if a.resume_from else None}
        path = OUT / f'week-{week:02d}.json.gz'
        again = ''
        if path.exists():
            old = json.load(gzip.open(path, 'rt'))
            same = {k: v for k, v in old.items() if k != 'seconds'} == {k: v for k, v in json.loads(json.dumps(doc)).items() if k != 'seconds'}
            again = ' (the earlier capture of this week is %s)' % ('identical but for its seconds' if same else 'DIFFERENT')
            if not same:
                path = OUT / f'week-{week:02d}-again.json.gz'
        with gzip.open(path, 'wt') as f:
            json.dump(doc, f)
        with open(OUT / 'progress.log', 'a') as f:
            f.write(f"week {week}: {len(draws)} draws (oracle {info['draws']}), {doc['seconds']} s{again}\n")
        print('week', week, len(draws), doc['seconds'], flush=True)


if __name__ == '__main__':
    main()
