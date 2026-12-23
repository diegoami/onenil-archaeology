#!/usr/bin/env python3
"""T549 (F544): the listing lines the finding cites, and the records' own consistency.

    python3 runs/T549/check.py --check

The records come from runs of the original in the oracle (`observe.py`), which need the private cache; this check does
not repeat them. It holds every instruction named, and that the records say what the finding says they say.
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODE = ROOT / 'static/1-0-exe/code'
CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_03.asm', '1AFA', 'cmp byte ptr es:[di + 6], 0x20'),
    ('seg_0AB9_03.asm', '1B2D', 'cmp byte ptr [di - 0x2e32], 0'),
    ('seg_0AB9_03.asm', '1B34', 'add word ptr [bp - 4], 0x20'),
    ('seg_0AB9_02.asm', '14EF', 'call 0x8973'),
    ('seg_0AB9_02.asm', '14FC', 'call 0x1ae2'),
    ('seg_0AB9_02.asm', '1509', 'call 0x1ae2'),
    ('seg_0AB9_14.asm', '8998', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_03.asm', '1B63', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_03.asm', '1BCC', 'mov word ptr [bp - 2], ax'),
    ('seg_24BC_02.asm', '0D12', 'mov word ptr [bp - 2], ax'),
    ('seg_24BC_02.asm', '0D4B', 'push cs'),
    ('seg_0AB9_03.asm', '1F3B', 'push di'),
    ('seg_0AB9_03.asm', '1F3C', 'push cs'),
]
QUICK_WRITERS = {('14FF', '0AB9:8998'), ('150C', '0AB9:1B63'), ('150C', '1998:0004'), ('DC71', '24BC:0D4B'),
                 ('DC7D', '0AB9:1B63')}
WATCHED_WRITERS = {('14FF', '0AB9:8998'), ('150C', '0AB9:1B63'), ('1C00', '24BC:0D12'), ('37BC', '0AB9:1F3B'),
                   ('37D1', '0AB9:1B63'), ('37E5', '0AB9:1BCC'), ('37FA', '0AB9:1B63'), ('41A7', '0AB9:0F94'),
                   ('41F8', '0AB9:1F3C')}


def load(name):
    return json.loads((HERE / name).read_text())


def listing_problems():
    out = []
    for name, address, text in CITED:
        found = [l for l in (CODE / name).read_text().splitlines() if l.startswith(address + '  ')]
        if len(found) != 1 or not found[0].endswith(text):
            out.append(f'{name} {address}: not `{text}`')
    return out


def record_problems(quick, watched, fill):
    out = []
    got = {(w['return'], w['writer']) for w in quick['writers']}
    if got != QUICK_WRITERS:
        out.append(f'the quick week\'s writers: {sorted(got)}')
    got = {(w['return'], w['writer']) for w in watched['writers']}
    if got != WATCHED_WRITERS:
        out.append(f'the watched week\'s writers: {sorted(got)}')
    segments = {v for v in quick['d7c4_at_86E9_by_save'].values() if v is not None}
    firsts = [w for w in quick['writers'] if w['return'] == '14FF']
    if len(segments) != 1 or [v for v, _ in firsts[0]['values']] != list(segments):
        out.append('the first word of 1455 is not D7C4 in every save')
    for label, forced in quick['forced'].items():
        if not forced['picks_that_differ'] or forced['week_image_equal']:
            out.append(f'{label}: the word does not change the week')
    if fill['words_that_differ'] or not fill['week_images_equal'] or fill['reads'][0] != fill['reads'][1]:
        out.append('the stack fill changes the words')
    if sum(w['reads'] for w in quick['writers']) != fill['reads'][0]:
        out.append('the two quick runs read the word a different number of times')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.parse_args()
    problems = listing_problems() + record_problems(load('quick-r0001.json'), load('watched-r0001.json'), load('fill-r0001.json'))
    for problem in problems:
        print(problem)
    print('F544 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
