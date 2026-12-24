#!/usr/bin/env python3
"""T678: the interval scenarios (bench.py). Images: week images of runs/T667/config.py's long control run (the shipped career, Watch off).

    python3 runs/T678/scenarios.py --run GROUP [GROUP ...]      private output in .cache/oracle/T678; takes the capture lock
"""
import argparse
import fcntl
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench  # noqa: E402

LEAGUE = bench.IMAGES / 'config-long-control-week08.1-0'        # its week's match is a league match (D6DD = 1); the bench, places 12-14, is all outfield
FRIENDLY = bench.IMAGES / 'config-long-control-week01.1-0'      # its week's match is a friendly (D6DD = 0)
GK, OUT1, OUT2, OUT3, SUB1, SUB2, SUB3 = 1, 10, 9, 8, 12, 13, 14
TWO = [(OUT1, SUB1), (OUT2, SUB2)]                              # both outfield substitutions spent


def both_orders(label, pitch, bench_place):
    return {f'{label}-pitch-first': [(pitch, bench_place)], f'{label}-bench-first': [(bench_place, pitch)]}


GROUPS = {
    # the reserve keeper (place 18) is put at place 14: bench = outfield, outfield, keeper
    'combos': {'image': LEAGUE, 'edits': [('swap', 14, 18)], 'scenarios': {
        **both_orders('keeper-for-keeper', GK, SUB3), **both_orders('outfield-for-keeper', GK, SUB1), **both_orders('keeper-for-outfield', OUT1, SUB3),
        **both_orders('outfield-for-outfield', OUT1, SUB1),
        'outfield-for-keeper-then-keeper': [(GK, SUB1), (8, SUB3)],      # the outfield substitute sorts to place 8; the keeper then comes on for him
        'two-then-keeper': TWO + [(GK, SUB3)], 'two-then-keeper-for-outfield': TWO + [(OUT3, SUB3)], 'keeper-then-two-then-more': [(GK, SUB3), (OUT1, SUB1), (OUT2, SUB2), (OUT3, SUB1)]}},
    # the bench as it stands: three outfield players
    'spent': {'image': LEAGUE, 'edits': [], 'scenarios': {
        'third-pitch-first': TWO + [(OUT3, SUB3)], 'third-bench-first': TWO + [(SUB3, OUT3)],
        'third-for-keeper-pitch-first': TWO + [(GK, SUB3)], 'and-one-more': TWO + [(GK, SUB3), (OUT3, SUB1)], 'third-for-keeper-bench-first': TWO + [(SUB3, GK)],
        'after-that-again': TWO + [(SUB3, GK), (OUT3, SUB1)], 'taken-off-again': [(OUT1, SUB1), (OUT2, SUB1)], 'swap-back': [(OUT1, SUB1), (OUT1, SUB1)],
        'two-bench-players': [(SUB1, SUB2)], 'two-starters': [(OUT1, OUT2)]}},
    # injured (byte +8 = 0) and sent off (bit 0x20 of +0xB), declared in memory at the interval
    # (the screen's re-sort moves a starter who is out to place 11 before the first pick)
    'out': {'image': LEAGUE, 'edits': [], 'scenarios': {
        'bench-injured': [(OUT1, SUB1)], 'starter-injured': [(11, SUB1)], 'bench-sent-off': [(OUT1, SUB1)], 'starter-sent-off': [(11, SUB1)]},
        'pokes': {'bench-injured': [(SUB1, 'fit', 0)], 'starter-injured': [(OUT1, 'fit', 0)], 'bench-sent-off': [(SUB1, 'flags', 0x20)], 'starter-sent-off': [(OUT1, 'flags', 0x20)]}},
    # an unavailable player among the first bench places at kick-off
    'kickoff-one': {'image': LEAGUE, 'edits': [('unfit', 12)], 'scenarios': {'look': []}},
    'kickoff-two': {'image': LEAGUE, 'edits': [('unfit', 12), ('unfit', 13)], 'scenarios': {'look': [], 'outfield': [(OUT1, SUB3)]}},
    'kickoff-third': {'image': LEAGUE, 'edits': [('unfit', 14)], 'scenarios': {'look': []}},
    # a friendly: nine bench places (the two youths' words copied into the empty places 19, 20), nine substitutions, then one more
    'friendly': {'image': FRIENDLY, 'edits': [('copy', 21, 19), ('copy', 22, 20)], 'scenarios': {
        'nine-then-more': [(2 + k, 12 + k) for k in range(6)] + [(GK, 18), (8, 19), (9, 20)] + [(10, 12)],
        'keeper-for-outfield': [(10, 18)], 'outfield-for-keeper': [(1, 12)]}},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', nargs='+', choices=list(GROUPS), required=True)
    a = ap.parse_args()
    lock = open(bench.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    bench.OUT.mkdir(parents=True, exist_ok=True)
    for name in a.run:
        group = GROUPS[name]
        image, declared = bench.edited(group['image'], name, group['edits'])
        (bench.OUT / f'{name}.declared.json').write_text(json.dumps({'from': group['image'].name, 'edits': group['edits'], 'bytes': declared}))
        print('==', name, flush=True)
        bench.run(image, group['scenarios'], name, pokes=group.get('pokes'))


if __name__ == '__main__':
    main()
