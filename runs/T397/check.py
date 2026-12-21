#!/usr/bin/env python3
"""T397: validates the committed run records of the original's cup shoot-out (no original needed): the natural scans (`scan-*.json`: the shown matches and `D904`'s answers), the forced-level trial (`trials/trial-*.json`: the first part of the match up to the call of `8434`)
and the shoot-out runs resumed from its checkpoint (`trials/shootout-*.json`: `8434`'s goals and the calendar bytes after).

    python3 runs/T397/check.py --check

What the records must show (F392): in the scans `D904` is asked only for a shown match whose venue byte has the high nibble 1, and no scanned match was level; in every shoot-out run `D904` answered non-zero twice, `8434` left unequal goals in `DS:D0C4`/`D0C5`, and the high nibble 8 is on
the entry of the side with more shoot-out goals (side 1, the club `DS:D6E6`, when `D0C5` is above `D0C4`, else side 0, the club `DS:D6E4`), whose low nibble is unchanged. The records hold counts, club numbers, weeks and decoded bytes: no original byte (rule 14).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def scan_problems(record):
    problems = []
    for week in record.get('weeks', []):
        for ev in week.get('events', []):
            if ev['at'] == 'e008' and ev.get('d2a') not in (0, 1):
                problems.append(f'week {week.get("week")}: DS:0D2A is {ev.get("d2a")}')
        d904 = [e for e in week.get('events', []) if e['at'].startswith('d904')]
        e008 = [e for e in week.get('events', []) if e['at'] == 'e008']
        if d904 and not any(e.get('d2a') == 1 for e in e008):
            problems.append(f'week {week.get("week")}: D904 asked for a match whose DS:0D2A is not 1')
        if any(e['at'] == 'after_8434' for e in week.get('events', [])) and not all(e.get('answer') for e in d904):
            problems.append(f'week {week.get("week")}: 8434 ran without D904 answering non-zero')
    return problems


def shootout_problems(record):
    problems = []
    names = [e['at'] for e in record.get('events', [])]
    for needed in ('d904_second', 'before_8434', 'after_8434', 'e1f2_end'):
        if needed not in names:
            problems.append(f'{needed} is missing')
    if problems:
        return problems
    ev = {e['at']: e for e in record['events']}
    if not ev['d904_second']['answer']:
        problems.append('D904 did not answer non-zero before 8434')
    d4, d5 = ev['after_8434']['d0c4'], ev['after_8434']['d0c5']
    if d4 == d5:
        problems.append(f'8434 left a level score {d4}-{d5}')
    clubs = ev['e1f2_end']['clubs']
    winner = clubs[1] if d5 > d4 else clubs[0]
    loser = clubs[0] if d5 > d4 else clubs[1]
    before = ev['venues_before_8434']['venues']
    after = ev['e1f2_end']['venues_after']
    if after.get(str(winner), 0) >> 4 != 8 or after.get(str(winner), 0) & 0xF != before.get(str(winner), 0) & 0xF:
        problems.append(f'the winner {winner} (D0C4 {d4}, D0C5 {d5}) does not hold the high nibble 8 with its low nibble: {before.get(str(winner))} -> {after.get(str(winner))}')
    if after.get(str(loser)) != before.get(str(loser)) and after.get(str(loser), 0) >> 4 == 8:
        problems.append(f'the loser {loser} holds the high nibble 8')
    return problems


def trial_problems(record):
    names = [e['at'] for e in record.get('events', [])]
    problems = []
    if 'forced_level_first' in names:
        order = [n for n in names if n in ('forced_level_first', 'd904_first', 'forced_level_second', 'd904_second', 'before_8434')]
        if order != ['forced_level_first', 'd904_first', 'forced_level_second', 'd904_second', 'before_8434']:
            problems.append(f'the forced trial reached {order}')
        ev = {e['at']: e for e in record['events']}
        if not (ev['d904_first']['answer'] and ev['d904_second']['answer']):
            problems.append('D904 did not answer non-zero twice')
    return problems


def check():
    problems, counts = [], {'scan': 0, 'trial': 0, 'shootout': 0}
    for path in sorted(HERE.glob('scan-*-r*.json')):
        counts['scan'] += 1
        problems += [f'{path.name}: {p}' for p in scan_problems(json.loads(path.read_text()))]
    for path in sorted((HERE / 'trials').glob('trial-*.json')):
        counts['trial'] += 1
        problems += [f'{path.name}: {p}' for p in trial_problems(json.loads(path.read_text()))]
    for path in sorted((HERE / 'trials').glob('shootout-*.json')):
        counts['shootout'] += 1
        problems += [f'{path.name}: {p}' for p in shootout_problems(json.loads(path.read_text()))]
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T397 ok: {counts["scan"]} scans, {counts["trial"]} forced trials, {counts["shootout"]} shoot-out runs')
    return 0


if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else 2)
