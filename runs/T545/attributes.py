#!/usr/bin/env python3
"""T545: the values of the club's centre forwards and strikers in the saves the watched matches start from
(decoded values only, rule 14). Needs the private cache.

    python3 runs/T545/attributes.py --record N    write attributes-r000N.json (append-only)
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVES = {'shipped': '.cache/One-Nil96/SAVE1.1-0', 'league8': '.cache/saves/league8/SAVE1.1-0',
         'cup-winner': '.cache/saves/cup-winner/SAVE1.1-0', 'league12-cup-qf': '.cache/saves/league12-cup-qf/SAVE1.1-0'}
PLAYERS = (2590, 2593, 2594, 2596)


def values(raw):
    club = raw[144577]
    ids = struct.unpack_from('<20H', raw, 90186 + 62 * (club - 1))
    out = []
    for player in PLAYERS:
        p8, p15 = 3 + 8 * player, 31371 + 15 * player
        out.append({'id': player, 'place': ids.index(player) + 1 if player in ids else 0, 'rating_p8_4': raw[p8 + 4],
                    'second_p8_5': raw[p8 + 5], 'position_p8_6': raw[p8 + 6], 'first_p8_7': raw[p8 + 7],
                    'confidence_p15_6': raw[p15 + 6], 'p15_7': raw[p15 + 7], 'energy_p15_8': raw[p15 + 8]})
    return {'club': club, 'players': out}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', required=True, type=int)
    args = parser.parse_args()
    out = {'schema': 't545-attributes/1', 'saves': {}}
    for name, path in SAVES.items():
        raw = (ROOT / path).read_bytes()
        out['saves'][name] = {'sha256': hashlib.sha256(raw).hexdigest(), **values(raw)}
    with open(HERE / f'attributes-r{args.record:04d}.json', 'x') as f:
        json.dump(out, f, separators=(',', ':'))
        f.write('\n')


if __name__ == '__main__':
    main()
