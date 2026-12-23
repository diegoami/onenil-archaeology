#!/usr/bin/env python3
"""T641: the interval (0AB9:7DD3 calls 0AB9:D5D6(0) at 7E4C when the human's club plays) and each thing the human can do there.

    python3 runs/T641/interval.py --image <week image> [--watch 0] --name interval     forks at the call; children write .cache/oracle/T641/<name>-<variant>.json
"""
import argparse
import fcntl
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402
from notice import TO_STARTER, SUB  # noqa: E402

# every key is given to a key wait of the team screen: the first entry (queued before the screen is drawn) is None
VARIANTS = {'play': ['Return'], 'escape': ['Escape'], 'squad-look': ['space', 'Escape', 'Return'], 'sub': SUB[1:], 'sub-abandoned': TO_STARTER[1:] + ['Escape', 'Escape', 'Return'],
            'sub-twice': SUB[1:-2] + ['Return', 'Down', 'Return', 'space', 'Escape', 'Escape', 'Return'],
            'tactics-change': ['Down', 'Return', 'Return', 'Escape', 'Up', 'Return']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--watch', type=int, default=0)
    ap.add_argument('--after', type=int, default=300)
    ap.add_argument('--name', default='interval')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    h.OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(a.image, a.watch)
    child = []

    def call(g):
        if child:
            return
        info = {'D1CB': g.rd(0xD1CB, 1), 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)], 'D0AE': g.rd(0xD0AE), 'score': [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)], 'draws': o.w.draws - o.draws_before,
                'watch': a.watch, 'D18': g.rd(0xD18, 1)}
        print('hit', info, flush=True)
        role = h.fork_variants(o, {k: [None] + v for k, v in VARIANTS.items()}, '0AB9:7E4F', a.after, a.name, info)
        if role[0] == 'child':
            child.append(role)
        else:
            raise h.Enough
    o.w.g.code_hook('0AB9:7E4C', call)
    try:
        h.run(o)
    except BaseException as error:
        if not child:
            raise
        child[0][1]['error'] = f'{type(error).__name__}: {str(error)[:300]}'
    if child:
        h.finish(o, child[0])
    return 0


if __name__ == '__main__':
    sys.exit(main())
