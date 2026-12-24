#!/usr/bin/env python3
"""T658: the claims of F653 against the records. No original file is read.

    python3 runs/T658/check.py --check

Each claim takes its rule as parameters; tests/static/test_menu_runs.py gives each a wrong rule and expects a refusal.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINANCE = '[DS:DCC4]'          # the managers' finance records, 0x5E bytes each (F490)


def load(name):
    return json.loads((HERE / f'{name}-r0001.json').read_text())


def s32(rows, block, offset, start=0):
    """The signed 32-bit value after the changes `rows` to four bytes that held `start`."""
    old = start.to_bytes(4, 'little', signed=True)
    new = bytearray(old)
    for b, o, was, now in rows:
        if b == block and offset <= o < offset + 4:
            assert was == old[o - offset]
            new[o - offset] = now
    return int.from_bytes(new, 'little', signed=True)


def purchase(rec, units=3, price=500000, weeks=29):
    """Buying writes the finance record only: the seats, the weeks, the funds down and the maintenance and total out up by units x price; it draws nothing."""
    problems = []
    for name in ('buy', 'buy-visits', 'buy-insert'):
        doc = rec['scenarios'][name]
        if any(s['draws'] for s in doc['steps']):
            problems.append(f'{name}: the purchase drew')
        rows = doc['after_visit']['changes']
        if {r[0] for r in rows} != {FINANCE}:
            problems.append(f'{name}: it wrote {sorted({r[0] for r in rows})}')
        got = doc['after_visit']['stadium']
        before = doc['before']
        cost = units * price
        want = (units, weeks, before['funds'] - cost, before['maintenance'] + cost, before['total_out'] + cost, before['capacity'])
        if (got['seats_building'], got['weeks_left'], got['funds'], got['maintenance'], got['total_out'], got['capacity']) != want:
            problems.append(f'{name}: {got}')
        if s32(rows, FINANCE, 0x52, before['funds']) != got['funds']:
            problems.append(f'{name}: the funds bytes')
    return problems


def nothing_written_without_work(rec, written=0):
    """Opening and leaving the statement, or Insert and Escape, with no work in progress: no saved byte changes, and the weeks are the control's."""
    problems = []
    control = [w['image_sha256'] for w in rec['scenarios']['control']['weeks']]
    for name in ('look', 'insert-escape'):
        doc = rec['scenarios'][name]
        if len(doc['after_visit']['changes']) != written:
            problems.append(f'{name}: {len(doc["after_visit"]["changes"])} bytes written')
        got = [w['image_sha256'] for w in doc['weeks']]
        if got != control[:len(got)]:
            problems.append(f'{name}: the weeks differ from the control')
    return problems


def countdown(rec, per_week=1, per_visit=1, built=3):
    """The work falls by one a week, and by one each time the statement is left; at 0 the capacity gains the seats."""
    problems = []
    weeks = rec['scenarios']['buy']['weeks']
    left = [w['stadium']['weeks_left'] for w in weeks]
    if left != [29 - per_week * (k + 1) for k in range(len(weeks))]:
        problems.append(f'buy: weeks left {left}')
    doc = rec['scenarios']['buy-visits']
    visits = doc['visits']
    if [v['weeks_left'] for v in visits] != [29 - per_visit * (k + 1) for k in range(len(visits))] or any(v['draws'] or v['changes'] != 1 for v in visits):
        problems.append('buy-visits: a visit does not take one week off, or writes or draws more')
    end = [(w['stadium']['weeks_left'], w['stadium']['capacity'], w['stadium']['seats_building']) for w in doc['weeks']]
    capacity = doc['before']['capacity']
    if end != [(1, capacity, 3), (0, capacity + built, 0), (0, capacity + built, 0)]:
        problems.append(f'buy-visits: the end {end}')
    insert = rec['scenarios']['buy-insert']['insert_in_progress']
    if insert['stadium']['weeks_left'] != 29 - per_visit or len(insert['changes']) != 1 or any(s['draws'] for s in insert['steps']):
        problems.append('buy-insert: Insert while the work goes on')
    return problems


def draws_against_control(rec, equal_weeks=3):
    """After the purchase the first `equal_weeks` weeks draw as the control's do, the next does not, and every image differs."""
    problems = []
    control, buy = rec['scenarios']['control']['weeks'], rec['scenarios']['buy']['weeks']
    same = [a['draws'] == b['draws'] for a, b in zip(control, buy)]
    if same[:equal_weeks] != [True] * equal_weeks or same[equal_weeks]:
        problems.append(f'buy: the draws equal the control\'s in {same}')
    if any(a['image_sha256'] == b['image_sha256'] or not b['changes_from_control'] for a, b in zip(control, buy)):
        problems.append('buy: an image equals the control\'s')
    return problems


QUIET = ('market-look', 'market-next-league', 'market-browse', 'scout-look', 'scout-search', 'watch-look', 'watch-set-clear', 'teams-look', 'job-refused', 'job-declined')


def quiet_visits(rec, quiet=QUIET):
    """Opening, browsing, searching, undoing a mark, a refused or declined application: no saved byte is left changed and the week is the control's."""
    problems = []
    for name in quiet:
        doc = rec['scenarios'][name]
        if doc['changes'] or doc['week']['changes_from_control'] or doc['week']['image_sha256'] != rec['control_week']['image_sha256'] or not doc['on_main_menu']:
            problems.append(f'{name}: {len(doc["changes"])} bytes, the week {len(doc["week"]["changes_from_control"])} from the control')
    return problems


def abandoned_bids(rec, bytes_changed=2):
    """A bid left before the contract changes the two bytes at DS:DE84 only, costs draws, and the week's image is the control's."""
    problems = []
    for name in ('market-bid-abort', 'market-offer-abort'):
        doc = rec['scenarios'][name]
        if [r[:2] for r in doc['changes']] != [['[DS:DE84]', 0], ['[DS:DE84]', 1]][:bytes_changed] or not sum(s['draws'] for s in doc['steps']) or doc['week']['changes_from_control']:
            problems.append(f'{name}: {doc["changes"]}')
    return problems


def writes(rec, sizes=None):
    """What each action leaves in the saved image, by block."""
    sizes = sizes or {'scout-toggle': {'[DS:D7D2]': 1}, 'watch-set': {'[DS:D7C2]': 2},
                      'market-buy': {'[DS:D7BA]': 7, '[DS:D7BE]': 10, '[DS:D7C2]': 5, '[DS:DE84]': 2, '[DS:DCC0]': 4, '[DS:DCC4]': 5, '[DS:D7AA]': 1, '[DS:DCE2]': 11},
                      'job-taken': {'[DS:D7BA]': 1, '[DS:D7BE]': 26, '[DS:D7C2]': 3, '[DS:D7D2]': 1, 'DS:DCBA': 1, '[DS:DE84]': 2, '[DS:DCC4]': 3, '[DS:DCC8]': 7, '[DS:DCD4]': 2, '[DS:DCCC]': 16, '[DS:DCD0]': 2}}
    problems = []
    for name, want in sizes.items():
        got = {}
        for r in rec['scenarios'][name]['changes']:
            got[r[0]] = got.get(r[0], 0) + 1
        if got != want:
            problems.append(f'{name}: {got}')
        if not rec['scenarios'][name]['week']['changes_from_control']:
            problems.append(f'{name}: the week equals the control')
    return problems


def opening_the_club_browser(rec, while_open=64):
    """Other teams rewrites the order table DS:D7D6 while it is open and puts it back on leaving."""
    steps = rec['scenarios']['teams-look']['steps']
    got = [s['changed_bytes'] for s in steps]
    return [] if got == [while_open, while_open] and not rec['scenarios']['teams-look']['changes'] else [f'teams-look: {got}']


def own_draws(rec, menus, subtract=True):
    """A week's own draws are the record's less the visit's; where the week ends in the control's image they are the control's."""
    problems = []
    control = menus['control_week']
    for name, doc in menus['scenarios'].items():
        week = doc['week']
        visit = sum(s['draws'] for s in doc['steps']) if subtract else 0
        if week['image_sha256'] == control['image_sha256'] and week['draws'] - visit != control['draws']:
            problems.append(f'{name}: {week["draws"] - visit} draws of its own, the control {control["draws"]}')
    base = rec['scenarios']['control']['weeks']
    for name, doc in rec['scenarios'].items():
        for mine, other in zip(doc['weeks'], base):
            if mine['image_sha256'] == other['image_sha256'] and mine['draws'] != other['draws']:
                problems.append(f'{name}: {mine["draws"]} against {other["draws"]} in an image the same')
    return problems


def all_problems():
    rec, menus = load('stadium'), load('menu')
    return (purchase(rec) + nothing_written_without_work(rec) + countdown(rec) + draws_against_control(rec)
            + quiet_visits(menus) + abandoned_bids(menus) + writes(menus) + opening_the_club_browser(menus) + own_draws(rec, menus))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    problems = all_problems()
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T658 ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
