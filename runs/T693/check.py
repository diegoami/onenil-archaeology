#!/usr/bin/env python3
"""T693 (F688): what the records say of the computer's side losing its goalkeeper.

    python3 runs/T693/check.py --check      without the originals: the committed records against the finding's claims"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ('injury-keeper-on-bench', 'injury-keeper-on-bench-count-0', 'injury-no-keeper', 'injury-no-keeper-count-0', 'injury-no-keeper-count-0-slot-spent',
         'sending-off-keeper-on-bench', 'sending-off-no-keeper', 'sending-off-no-keeper-count-0')
BENCH_KEEPER, OUTFIELD = 2101, 2112          # the made-up club's second keeper and the outfield player who goes in goal, by their ids


def load(name):
    return json.loads((HERE / f'{name}-r0001.json').read_text())


def facts(doc):
    """What a record shows of the event: the player charged for it, the computer's counts after, who stands in goal, and the last counts of the match."""
    events = doc['events']
    at = next(i for i, e in enumerate(events) if e['kind'] == 'returned')
    declared = next(e for e in events if e['kind'] == 'declared')
    side = declared['side']
    charged = [e['player']['id'] for e in events[:at] if e['kind'] == 'charged']
    after = events[at]['after']
    return {'finished': doc['finished'], 'charged': charged, 'D6E0': after['counts']['D6E0'][side], 'D6DE': after['counts']['D6DE'][side],
            'in_goal': after['eleven'][0]['id'], 'natural_in_goal': after['eleven'][0]['natural']}


EXPECTED = {
    # name: (the player charged, the outfield count after, the keeper's slot after)
    'injury-keeper-on-bench': ([BENCH_KEEPER], 2, 1), 'injury-keeper-on-bench-count-0': ([BENCH_KEEPER], 0, 1),
    'injury-no-keeper': ([OUTFIELD], 1, 0), 'injury-no-keeper-count-0': ([OUTFIELD], 255, 0), 'injury-no-keeper-count-0-slot-spent': ([], 0, 1),
    'sending-off-keeper-on-bench': ([BENCH_KEEPER], 2, 1), 'sending-off-no-keeper': ([OUTFIELD], 1, 0), 'sending-off-no-keeper-count-0': ([OUTFIELD], 255, 0),
}


def problems(names=NAMES, expected=EXPECTED, docs=None):
    out = []
    for name in names:
        doc = (docs or {}).get(name) or load(name)
        got = facts(doc)
        charged, left, slot = expected[name]
        if not got['finished']:
            out.append(f'{name}: the week did not finish')
        if (got['charged'], got['D6E0'], got['D6DE']) != (charged, left, slot):
            out.append(f'{name}: {got["charged"], got["D6E0"], got["D6DE"]} is not {charged, left, slot}')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    found = problems()
    for line in found:
        print(line)
    print('T693 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
