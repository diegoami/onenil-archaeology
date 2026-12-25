#!/usr/bin/env python3
"""T703 (F696): the ways off the preparation screen of c1b's stop, one try each, beside the standing records.

    python3 runs/T703/ways.py

c1b's step 089 is replayed from step 088's image to PLAY GAME's refusal (the stop's screen; its image is checked against the stop
record's), and each case presses its own keys from there. Writes `runs/T703/ways-r0001.json` (never overwritten). Keys, squad
words, positions, digests and counts only; a place is [place, id, current position, can play, contract status]. Needs the private cache."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import guest  # noqa: E402
import oracle  # noqa: E402
import configuration as cfg  # noqa: E402
import team_selection as ts  # noqa: E402

for key, scan, char in (('h', 0x23, 'h'), ('s', 0x1F, 's'), ('f', 0x21, 'f')):
    guest.SCAN[key], guest.KEYS[key] = scan, scan * 256 + ord(char)
IMAGE = ROOT / '.cache/oracle/T703/c1b/step-088.1-0'
LINES = (' has insufficient players', ' has an ineligible player', ' has too many ', ' has no goalkeeper')
THREE = ['Down', 'Down', 'Return', 'Return']                                  # WHICH POSITION: centre back; the trial's default length
HIRE = ['space', 'h', *THREE]
INTO_THE_ELEVEN = ['Return', 'Left', *['Down'] * 7, 'Return', 'Down', 'Return', *['Down'] * 3, 'Return', 'Up', 'Up', 'Return',
                   *['Down'] * 3, 'Return', 'Up', 'Up', 'Return', *['Down'] * 3, 'Return', 'Escape', 'Return']
TO_PLACE_8 = ['space', *['Down'] * 7]
CASES = {
    'hire, into the eleven, PLAY GAME': HIRE + INTO_THE_ELEVEN,
    'hire, PLAY GAME at once': HIRE + ['Escape', 'Return'],
    'Escape': ['Escape', 'Escape', 'Escape'],
    'the first item': ['Up', 'Up', 'Return', 'Escape'],
    'match statistics': ['Up', 'Return', 'Return', 'Escape'],
    'change tactics': ['Down', 'Return', 'Escape', 'Escape'],
    'release a suspended man (F)': TO_PLACE_8 + ['f', 'y', 'y', 'space', 'Escape', 'Return'],
    'put a suspended man on the market (S)': TO_PLACE_8 + ['s', 'y', 'space', 'Escape', 'Return'],
}


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def case(keys):
    o = oracle.Oracle(IMAGE.read_bytes())
    g = o.w.g
    g.code_hook('24BC:19A6', lambda g: g.put(g.reg('ss') * 16 + ((g.reg('sp') + 4) & 0xFFFF), b'\0\0'))
    cfg.set_watch(o, 0)
    try:
        o.week()
        raise SystemExit('PLAY GAME was not refused')
    except oracle.NeedsInput:
        pass
    assert g.run(max_steps=400_000_000)
    club = g.rd(0xDCBA, 1)

    def places(ids):
        values = ts.player_values(g, ids)
        return [[n, i, g.mem(g.far(0xD7BA) + 8 * i + 6, 1)[0], int(not values[i]['reasons']), g.mem(g.far(0xD7BE) + 15 * i + 13, 1)[0]] for n, i in enumerate(ids, 1) if i]

    def reserves():
        manager = g.mem(g.far(0xD7D2) + 4, 1)[0]
        return places([g.word_at(g.far(0xD7D2) + 0x28 * manager + 0x30 + 2 * k) for k in range(20)])

    def squad():
        return {'club': places(ts.roster(g, club)), 'second_list': reserves()}
    out = {'at_stop_image_sha256': sha(o.image()), 'before': squad(), 'keys': []}
    draws = o.w.draws
    for key in keys:
        g.press(key)
        assert g.run(max_steps=400_000_000), key
        text = g.screen().text()
        line = next((s for s in LINES if s in text), None)
        out['keys'].append([key, g.screen().digest()[:12], line.strip() if line else None, int('PLAY GAME' in text),
                            int('GAME NAME' in text and 'PLAY NEXT GAME' in text), o.w.draws - draws])
    out['after'] = squad()
    if 'spacebar-commentary' in g.screen().text():                            # the match was accepted: play it to the menu
        o.w.started, o.w.finished, o.w.screen_i = True, False, 0
        o.w.play(max_screens=600)
        out['played'] = {'menu_reached': o.w.finished, 'week': o.image()[144042], 'draws': o.w.draws - draws,
                         'image_sha256': sha(o.image()), 'after': squad()}
    return out


if __name__ == '__main__':
    record = {'from_image_sha256': sha(IMAGE.read_bytes()), 'cases': {}}
    for name, keys in CASES.items():
        record['cases'][name] = case(keys)
        print(name, [k[2] for k in record['cases'][name]['keys'] if k[2]][-1:], flush=True)
    with open(HERE / 'ways-r0001.json', 'x') as out:
        out.write(json.dumps(record, separators=(',', ':')) + '\n')
