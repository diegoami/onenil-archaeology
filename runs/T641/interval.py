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
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--heal', action='store_true', help="declared intervention: at the stop, bytes +8 and +0xB of the rows of the human club's eleven are set back to the week's start values")
    ap.add_argument('--hurt', type=int, help="declared intervention: at the stop, byte +8 of the row of the human club's player at this place is set to 0 (4F89 then answers that the player is out)")
    ap.add_argument('--watch', type=int, default=0)
    ap.add_argument('--after', type=int, default=300)
    ap.add_argument('--name', default='interval')
    ap.add_argument('--only', help='comma-separated variants')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    if not a.lock_held:
        fcntl.flock(lock, fcntl.LOCK_EX)
    h.OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(a.image, a.watch)
    child = []

    def call(g):
        if child:
            return
        info = {'D1CB': g.rd(0xD1CB, 1), 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)], 'D0AE': g.rd(0xD0AE), 'score': [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)], 'draws': o.w.draws - o.draws_before,
                'watch': a.watch, 'D18': g.rd(0xD18, 1)}
        info['eleven'] = h.eleven(o, a.image, a.heal, a.hurt)
        info.update(heal=a.heal, hurt=a.hurt)
        print('hit', info, flush=True)
        chosen = a.only.split(',') if a.only else VARIANTS
        role = h.fork_variants(o, {k: [None] + VARIANTS[k] for k in chosen}, '0AB9:7E4F', a.after, a.name, info)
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
