#!/usr/bin/env python3
"""T675: the claims of F670 against the records. No original file is read.

    python3 runs/T675/check.py --check

Each claim takes its rule as parameters; tests/static/test_two_settings.py gives each a wrong rule and expects a refusal.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME_TABLES = ('D7AA', 'DCCC', 'DCD4', '[DS:D7AA]', '[DS:DCCC]', '[DS:DCD4]')
SETTING = 0xF5, 0xF6


def load(name):
    return json.loads((HERE / f'{name}-r0001.json').read_text())


def week12(rec, seconds=4, notices=86, end=12):
    """The week ends: with every delay skipped it holds `notices` delays of `seconds` x 1 and reaches the draws of the run that waited them out, one for one."""
    waited, skipped = rec['waited_out'], rec['skipped']
    problems = []
    if not waited or len(waited) >= len(skipped) or [w[0] for w in waited] != [s[0] for s in skipped[:len(waited)]]:
        problems.append('the waited and the skipped delays are not at the same draws')
    if len(skipped) != notices or any(d[1:] != [seconds, 1] for d in waited + skipped) or rec['week_byte_after'] != end:
        problems.append(f'week 12: {len(skipped)} delays, week byte {rec["week_byte_after"]}')
    return problems


def changes(rec, pair):
    return [[tuple(c) for c in week['changes']] for week in rec['pairs'][pair]]


def events(job, kind):
    return [e for e in job['events'] if e['kind'] == kind]


def friendlies(rec, asked_on=1, weeks_ahead=20, human=130):
    """At week 12's end the pairing for week `weeks_ahead` pairs the human's club with one whose week is filled, so nothing is asked and on and off differ by the
    byte alone; with that week emptied the friendly is asked, answered `asked_on` with the setting on and 0 off, and only on books it into both clubs' calendars."""
    jobs, problems = rec['jobs'], []
    for name in ('friendlies-on', 'friendlies-off', 'free-on', 'free-off'):
        pair = events(jobs[name], 'pair-of-the-human')
        if [(p['a'], p['week'], p['calendar'][0]) for p in pair] != [(human, weeks_ahead, 0)] or not pair[0]['calendar'][1]:
            problems.append(f'{name}: {pair}')
    for name in ('friendlies-on', 'friendlies-off'):
        if events(jobs[name], 'friendly-asked'):
            problems.append(f'{name}: asked')
    for name, answer in (('free-on', asked_on), ('free-off', 0)):
        if [e['answer'] for e in events(jobs[name], 'friendly-answer')] != [answer]:
            problems.append(f'{name}: {events(jobs[name], "friendly-answer")}')
    own = ('game', 0, SETTING[0], 1, 0)
    if changes(rec, 'friendlies-on / friendlies-off') != [[own], [own]]:
        problems.append('the natural pair differs by more than the byte')
    other = events(jobs['free-on'], 'declared-free')[0]['club']
    at = 3 * weeks_ahead - 3
    for week in changes(rec, 'free-on / free-off'):
        rows = {(table, row, offset): (on, off) for table, row, offset, on, off in week}
        booked = [rows.get(('D7CA', other - 1, at + 1)), rows.get(('D7CA', human - 1, at + 1))]
        if booked != [(human, 0), (other, 0)] or rows.get(('D7CA', other - 1, at), (0, 0))[0] != 2 or rows.get(('D7CA', human - 1, at), (0, 0))[0] != 2 or len(rows) != 6:
            problems.append(f'booked: {week}')
    return problems


def auto_select(rec, screens_per_week=1, ticks=10, mode=1):
    """The pick routine is entered once a week, for the captain; off, a timed screen stands at it; with no key, or with the screen's own keys, the week is the
    same as with the setting on but for its byte."""
    jobs, problems = rec['jobs'], []
    for name in ('autoselect-on', 'autoselect-off', 'autoselect-off-picks'):
        if [e['mode'] for e in events(jobs[name], 'captain-or-taker')] != [mode, mode]:
            problems.append(f'{name}: the pick routine')
    if events(jobs['autoselect-on'], 'delay'):
        problems.append('on: a screen')
    off = events(jobs['autoselect-off'], 'delay')
    if len(off) != 2 * screens_per_week or any(e['ticks_word'] != ticks for e in off):
        problems.append(f'off: {off}')
    own = ('game', 0, SETTING[1], 1, 0)
    if changes(rec, 'autoselect-on / autoselect-off') != [[own], [own]] or changes(rec, 'autoselect-off / autoselect-off-picks') != [[], []]:
        problems.append('a week differs by more than the byte')
    return problems


def stray_key(rec, offset=23, step=1):
    """One arrow more than the screen takes reaches the match and steps the byte at [DS:DCC0] + 0x17 by one; nothing else in the save moves and the weeks draw as they did."""
    got = changes(rec, 'autoselect-off / autoselect-off-stray')
    want = [[('best', 0, offset, 0, step * week)] for week in (1, 2)]
    written = [e['value'] for e in events(rec['jobs']['autoselect-off-stray'], 'byte-17-written')]
    drawn = [[w['draws'] for w in rec['jobs'][name]['weeks']] for name in ('autoselect-off', 'autoselect-off-stray')]
    return [] if got == want and written == [step, 2 * step] and drawn[0] == drawn[1] else [f'stray: {got} {written} {drawn}']


def no_names(rec):
    """No record gives a value inside a name."""
    bad = [(name, row) for name, weeks in rec['pairs'].items() for week in weeks for row in week['changes'] if row[0] in NAME_TABLES]
    bad += [name for name, job in rec['jobs'].items() for row in job['changes_before_the_week'] if row[0] in NAME_TABLES]
    return [f'values in a name: {bad}'] if bad else []


def all_problems():
    settings, week = load('settings'), load('week12')
    return week12(week) + friendlies(settings) + auto_select(settings) + stray_key(settings) + no_names(settings)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    problems = all_problems()
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T675 ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
