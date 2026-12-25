#!/usr/bin/env python3
"""T711 / F703: a new contract on the proposed terms. `--check` needs no original: it reads this task's records."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = ('a-r0001', 'b-r0001', 'b-r0002', 'c-r0001', 'c-r0002', 'scan-week43-r0001', 'scan-week44-r0001')
ACCEPTED, CHAIRMAN, REFUSED = 'CONTRACT ACCEPTED', "Your chairman won't release the money", 'REJECTED: not enough money offered'
CLAIMS = {
    'starts': {43: '003d5be6', 44: 'ea6952b0'},
    'parts': {'a-r0001': [43, 1, 2581, ACCEPTED], 'b-r0002': [44, 17, 2597, REFUSED], 'c-r0002': [43, 1, 2581, ACCEPTED]},
    'menu_draws': 4,
    'a_record_byte': [38727, '66', '74'],
    'week': {'week_before': 43, 'week_after': 44, 'draws': 22037, 'goals': [2, 2], 'team_selections': 1, 'image': 'eb1ebd864338cf5d'},
    'refused_week': ['too many goalkeepers', 258],
    'scan': {43: {ACCEPTED: [*range(1, 13), 16, 17, 18, 19], CHAIRMAN: [], REFUSED: [], None: [13, 14, 15, 20]},
             44: {ACCEPTED: [1, 3, 6, 7, 9, 12, 13, 16, 18, 19], CHAIRMAN: [2, 4, 5, 8, 10, 11], REFUSED: [17], None: [14, 15, 20]}},
}


def load():
    return {name: json.loads((HERE / f'{name}.json').read_text()) for name in RECORDS}


def answer(text):
    return text and text.split(' : ')[0]


def problems(data, claims=CLAIMS):
    out = []

    def same(name, got, want):
        if got != want:
            out.append(f'{name}: {got!r} is not {want!r}')

    for week in (43, 44):
        scan = data[f'scan-week{week}-r0001']
        same(f'start {week}', scan['start_sha256'][:8], claims['starts'][week])
        for kind, places in claims['scan'][week].items():
            same(f'scan {week} {kind}', [r['place'] for r in scan['places'] if answer(r['answer']) == kind], places)
    for name, (week, place, player, said) in claims['parts'].items():
        rec = data[name]
        same(f'{name} start', rec['start_sha256'][:8], claims['starts'][week])
        same(f'{name} man', [rec['place'], rec['player'], answer(rec['answer'])], [place, player, said])
        same(f'{name} menu draws', [rec['menu_draws'], [k['draws'] for k in rec['keys'] if k['key'] == 'n']], [claims['menu_draws']] * 1 + [[claims['menu_draws']]])
        same(f'{name} scan agrees', answer(data[f'scan-week{week}-r0001']['places'][place - 1]['answer']), said)
    a, b, c = data['a-r0001'], data['b-r0002'], data['c-r0002']
    same('a changes', [x['block'] for x in a['changes']], ['[DS:D7BE]', '[DS:DE84]'])
    same('a byte', [a['changes'][0]['at'], a['changes'][0]['before'], a['changes'][0]['after']], claims['a_record_byte'])
    same('b changes', [x['block'] for x in b['changes']], ['[DS:DE84]'])
    same('c keys as a', [c['image_sha256'], c['changes']], [a['image_sha256'], a['changes']])
    w = c['week']
    same('week', {'week_before': w['week_before'], 'week_after': w['week_after'], 'draws': w['draws'], 'goals': w['result']['goals'],
                  'team_selections': w['team_selections'], 'image': w['image_sha256'][:16]}, claims['week'])
    refused = data['c-r0001']['week']
    same('refused week', [refused['refused'].split(' : ')[0], refused['draws_before_the_refusal']], claims['refused_week'])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', required=True)
    ap.parse_args()
    bad = problems(load())
    print('\n'.join(bad) if bad else 'T711: the records hold what F703 states')
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
