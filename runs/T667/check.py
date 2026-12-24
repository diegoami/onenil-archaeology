#!/usr/bin/env python3
"""T667: the claims of F662 against the records. No original file is read.

    python3 runs/T667/check.py --check

Each claim takes its rule as parameters; tests/static/test_quiet_screens.py gives each a wrong rule and expects a refusal.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER, SEED, CLUBS, GAME = 'DS:D7D6', '[DS:DE84]', '[DS:D7C2]', '[DS:D7D2]'
QUIET = ('next-opponents', 'league-tables', 'league-results', 'cup-results', 'fixture-list', 'statistics', 'history', 'seasonal')
BROWSERS = ('next-opponents', 'fixture-list', 'history')
SETTINGS = ('watch', 'sacking', 'autosave', 'friendlies', 'autoselect')      # box rows 1 ... 5, bytes +0xF2 ... +0xF6
GAME_STATE, COUNTER = 144042, 0x1C          # the game record's place in the image; manager 1's board counter (0x18 + 3 + 1, F320)


def load(name):
    return json.loads((HERE / f'{name}-r0001.json').read_text())


def quiet_rows(rec, rows=QUIET):
    """Opening, turning pages and leaving: no draw, no saved byte, no file, and the second opening shows the first screen again."""
    problems = []
    visits = [(f'{state}-{name}', s['scenarios'][name]) for state, s in rec['states'].items() for name in rows]
    visits.append(('league-results in a league week', rec['league_week']['scenario']))
    for name, doc in visits:
        if doc['changes'] or doc['files_changed'] or any(s['draws'] for s in doc['steps']) or not doc['on_main_menu'] or not doc.get('reopened_as_first') or 'week' in doc:
            problems.append(f'{name}: {len(doc["changes"])} bytes, reopened {doc.get("reopened_as_first")}')
    return problems


def order_table(rec, size=64, rows=BROWSERS):
    """The rows that show the club browser rewrite `size` bytes of the order table while it is open and put them back on leaving."""
    problems = []
    for state, s in rec['states'].items():
        for name in QUIET:
            seen = {n for step in s['scenarios'][name]['steps'] for b, n in step['changed'].items() if b == ORDER}
            other = {b for step in s['scenarios'][name]['steps'] for b in step['changed']} - {ORDER}
            if seen != ({size} if name in rows else set()) or other:
                problems.append(f'{state}-{name}: {seen} {other}')
    return problems


def acting_keys(rec, seed_bytes=2, marks=2):
    """The keys of these screens that act: a bid from the squad screen writes the seed (or is turned down at the gate, writing nothing); Return on a fixture list
    of another club sets the watch mark of two clubs, and the week then differs."""
    problems = []
    early, later = rec['states']['early']['scenarios'], rec['states']['later']['scenarios']
    bid = early['next-opponents-bid']
    if [r[0] for r in bid['changes']] != [SEED] * seed_bytes or bid['week']['unlike_control'] or not sum(s['draws'] for s in bid['steps']):
        problems.append(f'the bid: {bid["changes"]}')
    gate = later['next-opponents-bid']
    if gate['changes'] or any(s['draws'] for s in gate['steps']):
        problems.append('the gate wrote or drew')
    watch = later['fixture-list-watch']
    if [r[0] for r in watch['changes']] != [CLUBS] * marks or not watch['week']['unlike_control'] or early['fixture-list-watch']['changes']:
        problems.append(f'the watch: {watch["changes"]}')
    if early['history-squad']['changes'] or later['history-squad']['changes']:
        problems.append('the history squad wrote')
    return problems


def toggles(rec, first=0xF2):
    """Return on a setting turns its byte over at that key; every other key writes nothing; twice is none; neither Continue nor Escape writes."""
    problems = []
    keys = rec['keys']
    for k, name in enumerate(SETTINGS):
        at = GAME_STATE + first + k
        for leave in ('continue', 'escape'):
            doc = keys[f'{name}-{leave}']
            old = doc['before'][k]
            want = [[at, old, 1 - old]]
            returns = [i for i, s in enumerate(doc['steps']) if s['key'] == 'Return']
            toggle = returns[1]        # the first Return opens the box
            if doc['changes'] != want or any(s['changes'] for s in doc['steps'][:toggle]) or any(s['changes'] != want for s in doc['steps'][toggle:]):
                problems.append(f'{name}-{leave}: {doc["changes"]}')
        twice = keys[f'{name}-twice']
        if twice['changes']:
            problems.append(f'{name}-twice: {twice["changes"]}')
    other = keys['other-keys']
    if other['changes'] or any(s['changes'] for s in other['steps']):
        problems.append('another key wrote')
    if any(s['draws'] for doc in keys.values() for s in doc['steps']):
        problems.append('the box drew')
    return problems


def weeks_of_settings(rec, weeks=8, counter_per_week=1):
    """Turned off for `weeks` weeks: the draws are the control's and the images differ by the setting's own byte; with Sacking off the board's counter stays at 0
    where the control's rises by one a week; with Auto save off no file is written, otherwise the game's file holds the week's state."""
    problems = []
    control = rec['weeks']['control']['weeks']
    for k, name in enumerate(SETTINGS[1:], 1):
        doc = rec['weeks'][name]
        if len(doc['weeks']) != weeks:
            problems.append(f'{name}: {len(doc["weeks"])} weeks')
        for base, week in zip(control, doc['weeks']):
            want = [[GAME, 0xF2 + k, 1, 0]]
            if name == 'sacking':
                want.insert(0, [GAME, COUNTER, week['week'] * counter_per_week, 0])
            got = week['unlike_control']
            if week['draws'] != base['draws'] or got != want:
                problems.append(f'{name} week {week["week"]}: {got}')
            saved = [] if name == 'autosave' else ['SAVE1.1-0']
            if week['files_written'] != saved or week['files_holding_the_state'] != saved:
                problems.append(f'{name} week {week["week"]}: files {week["files_written"]}')
    return problems


def friendlies_long(rec, weeks=11):
    """Through `weeks` weeks Friendlies off draws as the control and differs by its own byte only."""
    got = rec['long_friendlies']
    bad = [w['week'] for w in got if w['draws'] != w['control_draws'] or w['unlike_control'] != [[GAME, 0xF5, 1, 0]]]
    return [] if len(got) == weeks and not bad else [f'friendlies long: {len(got)} weeks, {bad}']


def seasonal_history(rec, written='SAVE1.95', loaded='[DS:D7BA]'):
    """With a season completed the list writes nothing; the viewer puts the old season over the running game while it is open (`loaded` among the blocks that
    differ) and leaves no saved byte changed; the season's file is the one the yes wrote."""
    season = rec['season']
    problems = []
    if season['start']['asked'] != 1 or written not in season['start']['files_written']:
        problems.append(f'season: {season["start"]["files_written"]}')
    for name in ('list', 'viewer'):
        doc = season[name]
        if doc['changes'] or not doc['on_main_menu'] or any(s['draws'] or s['files_written'] for s in doc['steps']):
            problems.append(f'season {name}: {len(doc["changes"])} bytes')
    if any(s['changed'] for s in season['list']['steps']):
        problems.append('the list wrote')
    inside = [s for s in season['viewer']['steps'] if s['changed']]
    if not inside or any(loaded not in s['changed'] for s in inside) or season['viewer']['steps'][-1]['changed']:
        problems.append('the viewer')
    return problems


def all_problems():
    screens, config = load('screens'), load('config')
    return quiet_rows(screens) + order_table(screens) + acting_keys(screens) + seasonal_history(screens) + toggles(config) + weeks_of_settings(config) + friendlies_long(config)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    problems = all_problems()
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T667 ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
