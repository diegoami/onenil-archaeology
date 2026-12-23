#!/usr/bin/env python3
"""T545 (F540): in each watched match, which club's players stand in which slots, and which club is at home.

    python3 runs/T545/sides.py --record N     sides-r000N.json from the saves the matches started from (private cache)

Per match of the newest watched record: for slots 1-11 and 12-22, the count of players by the club byte of the
player's row in the save (`DS:D7BA`, byte 0); for both clubs, their three calendar bytes (`DS:D7CA`) for that week,
whose third byte's low nibble is 1 for the home side. The T478 weeks have no save of their own: the shipped save is
read, so a player who moved during those weeks counts under the old club.
"""
import argparse
import collections
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
# source path -> (save, week byte; None is the save's own)
STARTS = {'runs/T494/match-league8-r0001.json': ('saves/league8', None),
          'runs/T494/match-league12-cup-qf-r0001.json': ('saves/league12-cup-qf', None),
          'runs/T478/watched-shots-r0005.json': ('One-Nil96', 4),
          'runs/T494/match-interrupted-week-file-r0001.json': ('saves/interrupted-week-file', None),
          'runs/T478/watched-shots-r0006.json': ('One-Nil96', 5),
          'runs/T494/match-cup-winner-r0001.json': ('saves/cup-winner', None)}


def block(raw, name):
    """The bytes of the save's block that the game loads to `name` (`tools/data/save.py`)."""
    import save
    at = 0
    for dest, size in save.BLOCKS:
        if dest == name:
            return raw[at:at + size]
        at += size
    raise KeyError(name)


def build(record):
    out = []
    for match in record['matches']:
        save, week = STARTS[match['path']]
        raw = (ROOT / '.cache' / save / 'SAVE1.1-0').read_bytes()
        week = raw[144042] if week is None else week
        rows, calendar = block(raw, '[DS:D7BA]'), block(raw, '[DS:D7CA]')
        clubs = {'1-11': collections.Counter(), '12-22': collections.Counter()}
        for ident, player in match['data']['players'].items():
            for slot in player['slots']:
                clubs['1-11' if slot < 12 else '12-22'][rows[8 * int(ident)]] += 1
        entries = {}
        for group in clubs:
            club = clubs[group].most_common(1)[0][0]
            entries[group] = {'club': club, 'calendar': list(calendar[174 * (club - 1) + 3 * week:174 * (club - 1) + 3 * week + 3])}
        out.append({'path': match['path'], 'week_byte': week, 'human_club': match['data']['club'],
                    'players_by_club': {k: {str(c): n for c, n in sorted(v.items())} for k, v in clubs.items()},
                    'entries': entries})
    return {'schema': 't545-sides/1', 'matches': out}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', type=int, required=True)
    args = parser.parse_args()
    record = json.loads(sorted(HERE.glob('watched-r*.json'))[-1].read_text())
    with open(HERE / f'sides-r{args.record:04d}.json', 'x') as out:
        json.dump(build(record), out, separators=(',', ':'))
        out.write('\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
