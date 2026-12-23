#!/usr/bin/env python3
"""T641: the result screen after the match (0AB9:E008, the key read at E1BF) and each key on it.

The screen is drawn only when `DS:D074` is 0 (a watched match). `--unwatched` reaches it from a match played with Watch off by setting D074 = 0 at E190 (a declared intervention).

    python3 runs/T641/fulltime.py --image <week image> [--watch 0 --unwatched] --name fulltime
"""
import argparse
import fcntl
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402

# 26C9:1986 of the key: 0x50 (p) prints, 0x20 (space) shows the commentary, 2 (Return) opens the team screen 0AB9:D5D6(1), anything else ends the routine
VARIANTS = {'n': ['n'], 'escape': ['Escape'], 'space': ['space', 'Escape', 'n'], 'p': ['p', 'space', 'n', 'n'], 'return': ['Return', 'Return', 'n'],
            'return-squad': ['Return', 'space', 'Escape', 'Return', 'n']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--watch', type=int, default=0)
    ap.add_argument('--unwatched', action='store_true')
    ap.add_argument('--after', type=int, default=300)
    ap.add_argument('--name', default='fulltime')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    h.OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(a.image, a.watch)
    child = []

    def test_d074(g):       # E190: cmp byte ptr [0xd074], 0
        if a.unwatched:
            g.put(g.DS * 16 + 0xD074, bytes([0]))

    def read(g):
        if child:
            return
        info = {'D074': g.rd(0xD074, 1), 'D075': g.rd(0xD075, 1), 'score': [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)], 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)], 'draws': o.w.draws - o.draws_before,
                'watch': a.watch, 'unwatched_intervention': a.unwatched}
        print('hit', info, flush=True)
        role = h.fork_variants(o, {k: [None] + v for k, v in VARIANTS.items()}, '0AB9:E1EE', a.after, a.name, info)
        if role[0] == 'child':
            child.append(role)
        else:
            raise h.Enough
    o.w.g.code_hook('0AB9:E190', test_d074)
    o.w.g.code_hook('0AB9:E1BF', read)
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
