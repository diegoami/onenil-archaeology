#!/usr/bin/env python3
"""T641: the substitution notice (0AB9:6A7A inside 6B2F) and each answer to it.

    python3 runs/T641/notice.py --image <week image> --watch 0 --hit 1 --name offer      forks at the given entry of 6A7A; children write .cache/oracle/T641/<name>-<variant>.json
"""
import argparse
import fcntl
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402

# the first key answers the notice; the rest are given, one per key wait, to the screens the answer opens. In the team screen the menu starts on PLAY GAME, space opens the squad,
# Return takes the player under the bar and a second Return swaps him with the one then under it, Escape goes back.
TO_STARTER = ['space', 'space'] + ['Down'] * 9 + ['Return']          # open the squad, bar on the tenth starter, take him up
SUB = TO_STARTER + ['Down'] * 3 + ['Return', 'Escape', 'Return']          # put him on the second substitute's place, leave the squad, PLAY GAME
VARIANTS = {'none': [None], 'escape': ['Escape'],
            'leave': ['space', 'Return'], 'leave-escape': ['space', 'Escape'], 'squad-look': ['space', 'space', 'Escape', 'Return'],
            'sub': SUB, 'sub-twice': SUB[:-2] + ['Return', 'Down', 'Return', 'space', 'Escape', 'Escape', 'Return'],   # the second swap is refused: the last substitute must be a goalkeeper
            'sub-refused': TO_STARTER + ['Down'] * 2 + ['Return', 'space', 'Escape', 'Escape', 'Return'],     # the first substitute cannot play: the message takes a key
            'sub-abandoned': TO_STARTER + ['Escape', 'Escape', 'Return'],
            'tactics-look': ['space', 'Down', 'Return', 'Escape', 'Up', 'Return'],
            'tactics-change': ['space', 'Down', 'Return', 'Return', 'Escape', 'Up', 'Return']}
FORCED = {'forced-none': [None, 'Return'], 'forced-escape': ['Escape', 'Return'], 'forced-sub': [None] + SUB[1:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--heal', action='store_true', help="declared intervention: at the stop, bytes +8 and +0xB of the rows of the human club's eleven are set back to the week's start values")
    ap.add_argument('--hurt', type=int, help="declared intervention: at the stop, byte +8 of the row of the human club's player at this place is set to 0 (4F89 then answers that the player is out)")
    ap.add_argument('--watch', type=int, default=0)
    ap.add_argument('--hit', type=int, default=1)
    ap.add_argument('--after', type=int, default=120)
    ap.add_argument('--name', default='offer')
    ap.add_argument('--force', action='store_true', help='declared intervention: 4F89 answers 1 for the side at this entry, so the notice is the forced one')
    ap.add_argument('--only', help='comma-separated variants')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    if not a.lock_held:
        fcntl.flock(lock, fcntl.LOCK_EX)
    h.OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(a.image, a.watch)
    g = o.w.g
    count, child = [0], []

    def answered(g):       # 6B6D: 4F89 has just answered; the notice that follows is the `hit`th
        if not child and a.force and count[0] + 1 == a.hit:
            g.set_reg('ax', (g.reg('ax') & 0xFF00) | 1)
    g.code_hook('0AB9:6B6D', answered)

    def notice(g):
        if child:
            return
        count[0] += 1
        if count[0] != a.hit:
            return
        info = {'flag': g.stack_word(4) & 0xFF, 'side': g.stack_word(2) & 0xFF, 'D6E0': [g.rd(0xD6E0, 1), g.rd(0xD6E1, 1)], 'D6DE': [g.rd(0xD6DE, 1), g.rd(0xD6DF, 1)], 'D6DD': g.rd(0xD6DD, 1),
                'D0AE': g.rd(0xD0AE), 'D0B4': g.rd(0xD0B4), 'D6E2': g.rd(0xD6E2, 1), 'D0BA': g.rd(0xD0BA, 1), 'DE8A': g.rd(0xDE8A), 'draws': o.w.draws - o.draws_before, 'watch': a.watch}
        info['eleven'] = h.eleven(o, a.image, a.heal, a.hurt)
        info.update(heal=a.heal, hurt=a.hurt)
        print('hit', info, flush=True)
        chosen = FORCED if a.force else VARIANTS
        if a.only:
            chosen = {k: chosen[k] for k in a.only.split(',')}
        info['forced'] = a.force
        role = h.fork_variants(o, chosen, '0AB9:6BC9', a.after, a.name, info)
        if role[0] == 'child':
            child.append(role)
        else:
            raise h.Enough
    g.code_hook('0AB9:6A7A', notice)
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
