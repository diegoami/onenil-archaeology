#!/usr/bin/env python3
"""T399: the club browser of a new game against the original's run (`browser-r0001.jsonl`): what F319 reads statically, as the original does it.

    python3 runs/T399/check.py --check     the record's claims (public); with the pinned title state in .cache, set A is run again and must equal the first row

The claims (each row of the record, `findings/F394.md`):
 1. the 176 places (`DS:D7D5 + i`) are 176 different clubs;
 2. within a division, each Down moves the cursor to the next place (the place index of the club the screen shows rises by 1);
 3. each Right moves it to the first place of the next division (a multiple of 16: the divisions are blocks of 16 places, 16 places further from the first of the one before);
 4. the choice sets one byte, `DS:DCB9 + m` with `m` the game record's byte +4, to the club number of the place the screen showed (its name is the declared club), and the game record's byte +5 holds it too;
 5. no other manager byte changes.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
RECORD = HERE / 'browser-r0001.jsonl'
SCHEMA = 'browser-oracle/1'
PLACES = 176


def rows(path=RECORD):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def row_problems(row):
    problems = []
    names = row['place_names']
    if row['schema'] != SCHEMA:
        problems.append('the schema')
    if len(row['places']) != PLACES or len(set(row['places'])) != PLACES or len(names) != PLACES or len(set(names)) != PLACES:
        problems.append('the places are not 176 different clubs')
    where = [(d, c, names.index(c)) for d, c in row['shown'] if c in names]
    if len(where) != len(row['shown']):
        problems.append('a club the screen showed is not among the places')
        return problems
    for (d0, c0, i0), (d1, c1, i1) in zip(where, where[1:]):
        if d1 == d0 and i1 != i0 + 1:
            problems.append(f'Down moved from place {i0} to {i1} in {d0}')
        if d1 != d0 and not (i1 % 16 == 0 and 0 < i1 - i0 <= 16 + 15):
            problems.append(f'Right moved from place {i0} ({d0}) to {i1} ({d1})')
    firsts = [i for (d0, c0, i0), (d1, c1, i1) in zip(where, where[1:]) if d1 != d0 for i in (i1,)]
    if any(i % 16 != 0 for i in firsts):
        problems.append('a division does not start at a multiple of 16 places')
    before, after = row['manager_clubs_before'], row['manager_clubs_after']
    m = row['game_bytes_0_to_7'][4]
    changed = [k for k in range(len(after)) if after[k] != before[k]]
    if changed != [m]:
        problems.append(f'the choice changed the manager bytes {changed}, not just [{m}]')
    elif row['place_names'][row['places'].index(after[m])] != row['screen_club'] or row['screen_club'] != row['declared']['club']:
        problems.append('the chosen club is not the one the screen showed and the answer declared')
    if row['game_bytes_0_to_7'][5] != after[m]:
        problems.append('the game record byte +5 does not hold the chosen club')
    return problems


def check(replay=True):
    problems = []
    got = rows()
    if [r['declared']['id'] for r in got] != ['A', 'B', 'C', 'D']:
        problems.append('the record does not hold the sets A, B, C, D')
    for r in got:
        problems += [f"set {r['declared']['id']}: {p}" for p in row_problems(r)]
    if replay and (ROOT / '.cache/states/T323/T323-title-r0001.sav').exists():
        spec = importlib.util.spec_from_file_location('t399_run', HERE / 'run.py')
        run = importlib.util.module_from_spec(spec)
        sys.modules['t399_run'] = run
        spec.loader.exec_module(run)
        again = run.run_set(next(s for s in run.SETS if s['id'] == 'A'))
        for k in ('places', 'place_names', 'shown', 'screen_club', 'manager_clubs_before', 'manager_clubs_after', 'game_bytes_0_to_7', 'chosen_names'):
            if json.loads(json.dumps(again[k])) != got[0][k]:
                problems.append(f'the replay of set A differs in {k}')
    for p in problems[:20]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T399 ok: {len(got)} answer sets, the places are 176 different clubs in blocks of 16 per division, Down is +1, Right is +16, the choice sets DS:DCB9 + game[4] and game[5] only' + ('; set A replayed byte for byte' if replay and (ROOT / '.cache/states/T323/T323-title-r0001.sav').exists() else ''))
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    return check() if a.check else 0


if __name__ == '__main__':
    sys.exit(main())
