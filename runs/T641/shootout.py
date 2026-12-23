#!/usr/bin/env python3
"""T641: the kick order the human gives before a shoot-out (0AB9:7EF0 inside 8434) and how 8354 reads it.

A drawn cup tie is made as T397 made it (a declared intervention): from a corpus save the week is played with the match forced level when E069 and E0B9 read it.

    python3 runs/T641/shootout.py --save league16 --lead 4 --force 1     plays the lead weeks (image kept in .cache/oracle/T641), forks at 7EF0; children write .cache/oracle/T641/shoot-<variant>.json
"""
import argparse
import fcntl
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_WRITE  # noqa: E402

ORDER = ['Return'] * 11
# the squad screen comes first (Escape leaves it); then the order screen: Return takes the player under the bar, Escape takes the last one back
VARIANTS = {'list': ['Escape'] + ORDER,
            'second-first': ['Escape', 'Down', 'Return', 'Up', 'Return'] + ORDER[2:],
            'undo': ['Escape', 'Return', 'Escape'] + ORDER}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--save', default='league16')
    ap.add_argument('--lead', type=int, default=4)
    ap.add_argument('--force', type=int, default=1)
    ap.add_argument('--no-delays', action='store_true', help='declared intervention: DS:E0DA := 0 at each entry of 24BC:19A6, so the timed delays end at once')
    ap.add_argument('--lock-held', action='store_true')
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    if not a.lock_held:
        fcntl.flock(lock, fcntl.LOCK_EX)
    h.OUT.mkdir(parents=True, exist_ok=True)
    stored = h.OUT / f'{a.save}-lead{a.lead}.1-0'
    if not stored.exists():
        o = oracle.Oracle((h.ROOT / '.cache/saves' / a.save / 'SAVE1.1-0').read_bytes(), team_policy=h.POLICY)
        cfg.set_watch(o, 0)
        for _ in range(a.lead):
            image, info = o.week()
            print('lead week', image[oracle.WEEK], info['draws'], flush=True)
        stored.write_bytes(image)
    o = h.build(stored, 0)
    g = o.w.g
    child, forced = [], []
    delays = [0]

    def no_delay(g):
        delays[0] += 1
        if a.no_delays:
            g.put(g.DS * 16 + 0xE0DA, b'\0')
    g.code_hook('24BC:19A6', no_delay)

    def level(g):           # declared intervention (T397): the match is level when the two tests read it
        goals = a.force if not forced else max(g.rd(0xD0C4, 1), g.rd(0xD0C5, 1))
        forced.append(goals)
        g.put(g.DS * 16 + 0xD0C4, bytes([goals, goals]))

    def order(g, out):      # 84CE: 7EF0 has returned; bp is 8434's frame, the picked string of a side is at bp - 0x1A + 12 side
        ss, bp = g.reg('ss') * 16, g.reg('bp')
        side = g.mem(ss + bp - 0x1F, 1)[0]
        text = g.mem(ss + bp - 0x1A + 12 * side, 12)
        out['order'] = {'side': side, 'length': text[0], 'slots': list(text[1:1 + text[0]])}

    def kicker(g, out):     # 83A5: AL is the slot 8354 takes from the string for this kick
        ss, bp = g.reg('ss') * 16, g.word_at(g.reg('ss') * 16 + g.reg('bp') + 4)
        side = g.mem(ss + bp - 0x1F, 1)[0]
        slot = g.reg('ax') & 0xFF
        out.setdefault('kicks', []).append([side, g.mem(ss + bp - 0x1E + side, 1)[0], slot, o.w.draws])

    kick = {'on': False, 'hooked': False, 'written': set(), 'read': {}, 'event': 0}

    def access(uc, kind, address, size, value, data):
        if not kick['on']:
            return
        base = o.w.g.DS * 16
        for at in range(address - base, address - base + size):
            if not 0 <= at < h.STACK:
                continue
            if kind == UC_MEM_WRITE:
                kick['written'].add(at)
            elif at not in kick['written'] and at not in kick['read']:
                kick['read'][at] = o.w.g.mem(base + at, 1)[0]

    def kick_starts(g, out):     # 8354's entry: one call is one kick
        if not kick['hooked']:
            base = g.DS * 16
            g.mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, access, None, base, base + h.STACK - 1)
            kick['hooked'] = True
        kick.update(on=True, written=set(), read={}, event=len(o.w.events))

    def kick_ends(g, out):       # 8532: 8354 has returned
        if not kick['on']:
            return
        kick['on'] = False
        draws = h.draws_between(o, kick['event'])
        out.setdefault('per_kick', []).append({'draws': draws, 'read_before_written': sorted(kick['read'].items()), 'written': len(kick['written']),
                                               'score_after': [g.reg('ax') & 0xFF, g.reg('ax') >> 8 & 0xFF]})

    def goals(g, out):      # E101: 8434 has returned
        out['shootout'] = [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)]

    def selection(g):
        if child:
            return
        info = {'clubs': [g.rd(0xD6E4), g.rd(0xD6E6)], 'draws': o.w.draws - o.draws_before, 'forced_goals': forced, 'save': a.save, 'lead': a.lead, 'no_delays_intervention': a.no_delays, 'delays_before': delays[0]}
        print('hit', info, flush=True)
        role = h.fork_variants(o, {k: [None] + v for k, v in VARIANTS.items()}, '0AB9:E101', 0, 'shoot', info, extra={'0AB9:84CE': order, '0AB9:8354': kick_starts, '0AB9:83A5': kicker, '0AB9:8532': kick_ends, '0AB9:E101': goals})
        if role[0] == 'child':
            child.append(role)
        else:
            raise h.Enough
    g.code_hook('0AB9:E069', level)
    g.code_hook('0AB9:E0B9', level)
    g.code_hook('0AB9:7EF0', selection)
    try:
        h.run(o)
    except BaseException as error:
        if not child:
            raise
        child[0][1]['error'] = f'{type(error).__name__}: {str(error)[:300]}'
    if child:
        h.finish(o, child[0])
    if not child:
        print('no selection screen; forced', forced)
    return 0


if __name__ == '__main__':
    sys.exit(main())
