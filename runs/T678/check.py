#!/usr/bin/env python3
"""T678: the claims of F673 against the records. No original file is read.

    python3 runs/T678/check.py --check

Each claim takes its rule as parameters; tests/static/test_substitution_allowance.py gives each a wrong rule and expects a refusal.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALLOWANCE = {0: 9, 1: 2}          # DS:0D58 by D6DD: a friendly's, any other match's


def load(name):
    return json.loads((HERE / f'{name}-r0001.json').read_text())


def scenario(rec, group, label):
    return rec['groups'][group]['scenarios'][label]


def picks(doc):
    return [p for p in doc['picks'] if 'pick' in p]


def said(doc):
    return [(p.get('said') or p.get('refused_at_first') or []) for p in picks(doc)]


def left(doc):
    return (doc['counts_at_return']['D6E0'][doc_side(doc)], doc['counts_at_return']['D6DE'][doc_side(doc)])


def doc_side(doc):
    return 0      # the human's club is the first side in every interval of these runs (the group's `side`)


def capacity(e0, dd, de):
    return e0 + dd - de


def charge(rec, by='on'):
    """The change is charged to the player brought on: a keeper coming on spends the keeper's slot, anyone else the outfield count, whoever goes off."""
    problems = []
    cases = (('combos', 'keeper-for-keeper-pitch-first'), ('combos', 'keeper-for-keeper-bench-first'), ('combos', 'outfield-for-keeper-pitch-first'),
             ('combos', 'outfield-for-keeper-bench-first'), ('combos', 'outfield-for-outfield-pitch-first'), ('combos', 'outfield-for-outfield-bench-first'),
             ('friendly', 'outfield-for-keeper'))
    for group, label in cases:
        doc = scenario(rec, group, label)
        entry = picks(doc)[0]
        first, second = entry['players']
        on, off = (first, second) if entry['pick'][0] > 11 else (second, first)
        who = on if by == 'on' else off
        keeper = who['natural'] == 0 and entry['counts_before']['D6DD'] == 1
        before, after = entry['counts_before'], entry['counts_after']
        want = (before['D6E0'][0], 1) if keeper else (before['D6E0'][0] - 1, before['D6DE'][0])
        if (after['D6E0'][0], after['D6DE'][0]) != want or doc['charged'][0] != on['id']:
            problems.append(f'{group}-{label}: {after["D6E0"][0]}, {after["D6DE"][0]} charged {doc["charged"][0]}')
    for label in ('keeper-for-outfield-pitch-first', 'keeper-for-outfield-bench-first'):
        if said(scenario(rec, 'combos', label)) != [['two-goalkeepers']]:
            problems.append(f'{label}: not refused')
    return problems


def run_out(rec, third='final-must-be-keeper', taken_off='cannot-play'):
    """With both outfield changes made, an outfield player picked first is refused; a player taken off cannot play again; after the keeper too, nothing is left."""
    problems = []
    for label in ('third-pitch-first', 'third-bench-first', 'third-for-keeper-bench-first'):
        doc = scenario(rec, 'spent', label)
        if said(doc)[2] != [third] or left(doc) != (0, 0):
            problems.append(f'{label}: {said(doc)}')
    for label in ('taken-off-again', 'swap-back'):
        if said(scenario(rec, 'spent', label))[1] != [taken_off]:
            problems.append(f'{label}: {said(scenario(rec, "spent", label))}')
    after = picks(scenario(rec, 'combos', 'keeper-then-two-then-more'))
    last = after[-1]
    if last['counts_before'] != last['counts_after'] or last['moved'] or last['item'] != 'NO MORE SUBS' or after[-2]['item'] != 'NO MORE SUBS':
        problems.append('keeper then two: something was still allowed')
    return problems


def wrap(rec, value=255, shown=256, message='no-goalkeeper'):
    """Keeper picked first, outfield substitute second, at an outfield count of 0: the check passes, the count wraps to `value`, the screen shows `shown`, and with no
    keeper left the screen cannot be left."""
    doc = scenario(rec, 'spent', 'third-for-keeper-pitch-first')
    problems = []
    if left(doc) != (value, 0) or said(doc) != [[], [], []]:
        problems.append(f'wrap: {left(doc)}')
    screen = [p['team_screen'] for p in doc['picks'] if 'team_screen' in p]
    if screen != [{'shown_left': shown, 'item': None}]:
        problems.append(f'wrap: the screen {screen}')
    refused = [p for p in doc['picks'] if 'play_game_refused' in p or 'after_escape' in p]
    if doc['returned'] or [p.get('play_game_refused', p.get('after_escape')) for p in refused] != [[message]] * 3 or not all(p.get('team_screen_stands', True) for p in refused):
        problems.append(f'wrap: {refused}')
    return problems


def keeper_taken_off(rec, message='no-goalkeeper'):
    """An outfield player may come on for the keeper, but the screen is not left until a keeper is among the eleven."""
    problems = []
    doc = scenario(rec, 'combos', 'outfield-for-keeper-pitch-first')
    if doc['returned'] or [p['play_game_refused'] for p in doc['picks'] if 'play_game_refused' in p] != [[message]]:
        problems.append('outfield for keeper: left')
    cured = scenario(rec, 'combos', 'outfield-for-keeper-then-keeper')
    if not cured['returned'] or left(cured) != (1, 1):
        problems.append(f'then the keeper: {left(cured)}')
    return problems


def unable(rec, messages=None):
    """Who cannot be picked: an injured or sent-off substitute cannot play; a sent-off starter cannot be replaced; an injured starter can."""
    messages = messages or {'bench-injured': ['cannot-play'], 'bench-sent-off': ['cannot-play'], 'starter-sent-off': ['nice-try'], 'starter-injured': []}
    return [f'{label}: {said(scenario(rec, "out", label))}' for label, want in messages.items() if said(scenario(rec, 'out', label)) != [want]]


def kickoff(rec, per_unfit=1, window=None, rec_computer=None):
    """Each unable player on the first places of the bench, as many places as the allowance, takes one off the outfield count at the kick-off."""
    problems = []
    window = window or ALLOWANCE[1]
    for group, unfit_places in (('kickoff-one', [12]), ('kickoff-two', [12, 13]), ('kickoff-third', [14])):
        want = ALLOWANCE[1] - per_unfit * sum(1 for p in unfit_places if p < 12 + window)
        got = next(iter(rec['groups'][group]['scenarios'].values()))['counts_at_start']['D6E0'][0]
        if got != want:
            problems.append(f'{group}: {got} against {want}')
    empty = [e['D6E0'] for e in rec_computer['jobs']['friendly']['events'] if e['kind'] == 'kickoff'] if rec_computer else []
    if rec_computer and empty != [ALLOWANCE[0] - 2 * per_unfit] * 2:      # places 19 and 20 of both sides are empty
        problems.append(f'friendly, two empty places: {empty}')
    return problems


def friendly(rec, changes=9):
    """A friendly allows `changes`, the keeper counted among them; then nothing."""
    doc = scenario(rec, 'friendly', 'nine-then-more')
    made = [p for p in picks(doc) if p.get('moved')]
    last = picks(doc)[-1]
    ok = len(made) == changes and left(doc) == (0, 0) and last['moved'] == [] and last['item'] == 'NO MORE SUBS'
    return [] if ok else [f'friendly: {len(made)} changes, {left(doc)}']


def computer(rec, stops_at=0):
    """The computer changes only while its outfield count is above 0, is charged as the human is, and starts from the same count with the same reduction."""
    problems = []
    for name, job in rec['jobs'].items():
        counts = {}
        for e in job['events']:
            if e['kind'] == 'kickoff':
                counts[e['side']] = e['D6E0']
                if e['D6E0'] > ALLOWANCE[e['D6DD']]:
                    problems.append(f'{name}: {e["D6E0"]} at the kick-off')
            elif e['kind'] == 'charged':
                if e['human'] or e['D6E0'] <= stops_at or e['D6E0'] != counts[e['side']] or e['player']['natural'] == 0:
                    problems.append(f'{name}: a change at {e["D6E0"]}')
                counts[e['side']] -= 1
    by = {name: sum(e['kind'] == 'charged' for e in job['events']) for name, job in rec['jobs'].items()}
    if by != {'friendly': 6, 'league': 2, 'league-second': 2, 'league-bench-out': 0}:
        problems.append(f'changes made: {by}')
    out = rec['jobs']['league-bench-out']
    if not out['declared_unfit'] or [e['D6E0'] for e in out['events'] if e['kind'] == 'kickoff' and not e['human']] != [0]:
        problems.append('the bench made unfit')
    return problems


def all_problems():
    b, c = load('bench'), load('computer')
    return charge(b) + run_out(b) + wrap(b) + keeper_taken_off(b) + unable(b) + kickoff(b, rec_computer=c) + friendly(b) + computer(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    problems = all_problems()
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T678 ok')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
