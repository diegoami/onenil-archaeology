#!/usr/bin/env python3
"""T639 (F634): watch a week of the original in the oracle and record what the human's keys do.

    python3 runs/T639/observe.py --polls N      part 1: the polls of one stretch of play, the draws between them and
                                                 the match clock; writes polls-r000N.json (append-only)

The week is league8's with Watch match on (`runtime/emul`, the setting of runs/T494). The capture lock is taken
(rule 18). Only counts, addresses of code and data, and values of the game's own counters are recorded.
"""
import argparse
import collections
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
SAVE = 'league8'
POLICY = 'first-eligible-remaining-v2'


def machine():
    import oracle
    import configuration as cfg
    raw = (ROOT / '.cache/saves' / SAVE / 'SAVE1.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy=POLICY)
    cfg.set_watch(o, 1)
    return o, hashlib.sha256(raw).hexdigest()


def chain(g, depth=4):
    """The callers of the running routine, innermost first: the far or near return addresses as image addresses."""
    return [g.image_address(g.stack_word(2), g.stack_word(0))]


class Done(Exception):
    pass


def polls(first, last):
    """From tick `first` to tick `last` of `0AB9:7A02`: every poll of `24BC:0C58`, with its caller, and every draw."""
    o, save = machine()
    w, g = o.w, o.w.g
    state = {'tick': 0, 'start': None}
    rows, others = [], collections.Counter()

    def tick(g):
        state['tick'] += 1
        if state['tick'] == first:
            state['start'] = len(w.events)
        if state['tick'] > last:
            raise Done

    def poll(g):
        if state['tick'] < first:
            return
        caller = g.image_address(g.stack_word(2), g.stack_word(0))
        if caller == '0AB9:791B':
            rows.append({'tick': state['tick'], 'events_before': len(w.events) - state['start'], 'draws': w.draws,
                         'D0AE': g.rd(0xD0AE), 'D0B0': g.rd(0xD0B0), 'D0B8': g.rd(0xD0B8, 1),
                         'CF53': g.rd(0xCF53, 1)})
        else:
            others[caller] += 1

    g.code_hook('0AB9:7A02', tick)
    g.code_hook('24BC:0C58', poll)
    try:
        o.week()
    except Done:
        pass
    events = w.events[state['start']:]
    # the callers of each draw, and between which two polls of the key step it fell
    between = collections.Counter()
    first_after = collections.Counter()
    for at, row in enumerate(rows[:-1]):
        inside = [e for e in events[row['events_before']:rows[at + 1]['events_before']] if e['kind'] == 'draw']
        between[len(inside)] += 1
        if inside:
            first_after[' < '.join(inside[0]['callers'][:3])] += 1
    per_tick = collections.Counter(row['tick'] for row in rows)
    minutes = []
    for a, b in zip(rows, rows[1:]):
        if a['D0AE'] != b['D0AE']:
            minutes.append({'at_tick': b['tick'], 'from': a['D0AE'], 'to': b['D0AE']})
    return {'schema': 't639-polls/1', 'save': SAVE, 'save_sha256': save, 'ticks': [first, last],
            'polls_of_the_key_step': len(rows), 'polls_per_tick': dict(sorted(collections.Counter(per_tick.values()).items())),
            'ticks_with_the_ball_in_play': len({r['tick'] for r in rows if r['D0B8']}),
            'clock_changes': minutes, 'D0B0_values': sorted({r['D0B0'] for r in rows}),
            'draws_between_polls': dict(sorted(between.items())),
            'first_draw_after_a_poll': dict(first_after.most_common(12)),
            'other_polls_by_return_address': dict(sorted(others.items()))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--polls', type=int)
    args = parser.parse_args()
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    if args.polls:
        record = polls(10, 130)
        with open(HERE / f'polls-r{args.polls:04d}.json', 'x') as out:
            json.dump(record, out, separators=(',', ':'))
            out.write('\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
