#!/usr/bin/env python3
"""T703 (F696): the careers of a manager who accepts a job, and the ways off the stop's screen.

    python3 runs/T703/check.py --check      without the originals: the records chain, stop where F696 says and hold what it states"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHAINS = {'c1': (('c1', 71, 76),), 'c1b': (('c1', 71, 76), ('c1b', 77, 88)), 'c2': (('c2', 24, 34),)}
STOPS = {('c1', 77): 'GuestError', ('c1b', 89): 'ChoiceError'}
DRAWS = {'c1b': 321100, 'c2': 205472}


def load(folder, step, stop=False):
    return json.loads((HERE / folder / f'step-{step:03d}{".stop-1" if stop else ""}.json').read_text())


def chain(career):
    return [load(folder, n) for folder, first, last in CHAINS[career] for n in range(first, last + 1)]


def ways():
    return json.loads((HERE / 'ways-r0001.json').read_text())


def problems(chains=None, offers=None):
    out = []
    chains = chains or {c: chain(c) for c in CHAINS}
    for career, steps in chains.items():
        for before, after in zip(steps, steps[1:]):
            if after['start_image_sha256'] != before['image_sha256']:
                out.append(f'{career} step {after["step"]}: does not start at the image of the step before')
        for x in steps:
            if x['stopped'] or not x['draws'] or x['questions_over_the_main_menu']:
                out.append(f'{career} step {x["step"]}: stopped, empty or a question left over the menu')
        yes = [x['step'] for x in steps if x['job_accepted']]
        if yes != [steps[0]['step']]:
            out.append(f'{career}: `y` at {yes}')
        if career in DRAWS and sum(x['draws'] for x in steps) != DRAWS[career]:
            out.append(f'{career}: the draws are not F696\'s')
    for (career, step), kind in STOPS.items():
        stop = load(career, step, True)
        if stop['stopped']['type'] != kind or stop['start_image_sha256'] != chains[career][-1]['image_sha256']:
            out.append(f'{career} step {step}: not the stop F696 states')
    scripted = [(x['step'], x['scripted']) for x in chains['c1b'] if x.get('scripted')]
    if [(n, s['keys'].count('r'), s['bar_at_r']) for n, s in scripted] != [(77, 1, [3, 2292, 2])]:
        out.append('c1b: not the one declared key')
    record = offers or ways()
    cases = record['cases']
    stop = load('c1b', 89, True)['image_sha256']
    if any(c['at_stop_image_sha256'] != stop for c in cases.values()):
        out.append('ways: not from the stop')
    last = {name: c['keys'][-1][2] for name, c in cases.items()}
    if any(k[4] for c in cases.values() for k in c['keys']):
        out.append('ways: a key reached the main menu')
    hire = cases['hire, into the eleven, PLAY GAME']
    if not hire.get('played', {}).get('menu_reached') or last['hire, into the eleven, PLAY GAME']:
        out.append('ways: the hire does not get the week played')
    for name, line in (('hire, PLAY GAME at once', 'has an ineligible player'), ('release a suspended man (F)', 'has insufficient players'),
                       ('put a suspended man on the market (S)', 'has an ineligible player')):
        if last[name] != line:
            out.append(f'ways: {name}: {last[name]}')
    youth = json.loads((HERE / 'youth-r0001.json').read_text())
    boxes = [e for e in youth['after_the_match'] if 'TRIAL PERIOD' in e[3]]
    if youth['bar_037E_at_H'] != 1 or youth['youth_page']['wage'] != 40 or [e[2] for e in boxes] != ['Escape'] or youth['end']['youth']['second_list_places']:
        out.append('youth: not as F696 states')
    if youth['end']['image_sha256'] != hire.get('played', {}).get('image_sha256') or youth['keys'][4][1] - youth['draws_to_the_refusal'] != 51:
        out.append('youth: not the same week as ways, or other draws at the hire')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', required=True)
    ap.parse_args()
    found = problems()
    print('T703 check:', '; '.join(found) or 'ok')
    sys.exit(bool(found))


if __name__ == '__main__':
    main()
