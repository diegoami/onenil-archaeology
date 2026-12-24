#!/usr/bin/env python3
"""T692 (F687): the two careers' records.

    python3 runs/T692/check.py --check      without the originals: the records of the careers chain, are T619's where T619 has the week, and reach their ends"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# folder: (first step, last step) of what is a career. Steps 71 on of `a/` are records of an unfinished week and what followed it; a2 takes their place.
CAREERS = {'a': (1, 70), 'a2': (71, 90), 'b': (1, 59)}
CHAINS = {'a': (('a', 1, 70), ('a2', 71, 90)), 'b': (('b', 1, 59),)}
ENDS = {'a': (3, 10), 'b': (2, 1)}                  # the season counter and the week byte after the last step


def load(folder, step):
    return json.loads((HERE / folder / f'step-{step:03d}.json').read_text())


def chain(career):
    return [load(folder, n) for folder, first, last in CHAINS[career] for n in range(first, last + 1)]


def t619(n):
    if n <= 56:
        entry = json.loads((ROOT / f'runs/T619/weeks/week-{n}-r0001.json').read_text())['entry']
        return entry['image_sha256'], entry['oracle_draws']
    files = sorted((ROOT / 'runs/T619/season').glob(f'call-{n - 56:02d}-r????.json'))
    if not files:
        return None
    call = json.loads(files[-1].read_text())
    return call['image_sha256'], call['draws']


def problems(chains=None):
    out = []
    for career, steps in (chains or {c: chain(c) for c in CHAINS}).items():
        for before, after in zip(steps, steps[1:]):
            if after['start_image_sha256'] != before['image_sha256']:
                out.append(f'{career} step {after["step"]}: does not start at the image of the step before')
        for x in steps:
            if x['stopped'] or not x['draws']:
                out.append(f'{career} step {x["step"]}: stopped or empty')
            if career == 'a':
                ref = t619(36 + x['step'])
                if ref and ref != (x['image_sha256'], x['draws']):
                    out.append(f'a step {x["step"]}: not T619\'s')
        last = steps[-1]
        if (last['season_after'], last['week_after']) != ENDS[career]:
            out.append(f'{career}: ends at {last["season_after"], last["week_after"]}')
    yes = json.loads((HERE / 'season-end-yes-r0001.json').read_text())
    if yes['draws'] != yes['with_n']['draws'] or yes['image_sha256'] != yes['with_n']['image_sha256'] or not yes['save_at_draw'] < yes['dismissal_at_draw']:
        out.append('season end with y: not as claimed')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.parse_args()
    found = problems()
    for line in found[:30]:
        print(line)
    print('T692 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
