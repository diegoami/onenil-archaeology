#!/usr/bin/env python3
"""T704 / F697: one season of the original with a manager who acts, weeks 1 to 44. `--check` needs no original: it reads the week records, the first recording, the
replay, the taken-player and stop records and the script."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLUB = 'BLACKBURN R'
NAMES = ('[DS:DCCC]', '[DS:DCD4]', '[DS:D7AA]')

CLAIMS = {
    'script_sha256': 'a54258265053ca63642d17b0e8770f9bff346d183243e00045de537d3998b52d',
    'start_prefix': 'dc70e038',
    'weeks': 44,
    'draws': 782951,
    'club_matches': {'won': 18, 'drawn': 3, 'lost': 15},
    'matches': 36,
    'repairs': 23,
    'rule_p_weeks': [10],
    'rule_q': [[16, 358, 2594], [17, 358, 2590], [26, 358, 2593]],
    # action: week, draws of its keys (boxes: draws into the week when the bid's box asked)
    'main_cost': {1: [1, 15], 2: [2, 0], 4: [3, 0], 7: [4, 2], 8: [5, 0], 9: [6, 0], 10: [7, 0], 11: [8, 1], 12: [9, 11], 13: [10, 0], 15: [12, 0],
                  16: [13, 0], 17: [14, 0], 18: [16, 14], 19: [18, 0], 20: [20, 0], 23: [24, 0], 24: [27, 11], 25: [30, 4], 26: [33, 0], 27: [36, 0],
                  29: [40, 0], 30: [44, 5]},
    'team_cost': {3: [2, 0], 5: [3, 0], 14: [11, 0], 22: [23, 0]},
    'team_not_done': {21: [22, 9]},
    'boxes': {6: [5, 21533], 28: [38, 22897]},
    'under_the_bar': [[3, 2, 2582], [3, 13, 2593], [4, 7, 2588], [8, 3, 2584], [9, None, 0], [12, 15, 2585], [14, 3, 2595], [19, 4, 2595], [20, None, 0],
                      [22, 3, 2582], [22, 6, 2585], [24, 16, 358], [25, 19, 2118], [26, 5, 2585], [27, 6, 2586]],
    'twenty': [[1, [2118], []], [5, [], [2584, 2588]], [16, [358], []], [33, [], [2585]], [38, [], [2590]], [44, [2001], []]],
    'replay_bar': {7: 1, 9: 10, 12: 1, 14: 2, 18: 1, 23: 1, 24: 1},
    'stop_eleven_keepers': [2581, 2001, 358],
    'stop_bench_eligible': [2598, 2118],
    'first_recording_weeks': 9,
}


def load():
    weeks = [json.loads((HERE / f'weeks2/week-{n:02d}.json').read_text()) for n in range(1, len(list((HERE / 'weeks2').glob('week-??.json'))) + 1)]
    first = [json.loads(p.read_text()) for p in sorted((HERE / 'weeks').glob('week-??.json'))]
    replay = [a for name in ('replay-r0001.json', 'replay-r0002.json') for a in json.loads((HERE / name).read_text())['actions']]
    return {'weeks': weeks, 'first': first, 'replay': replay, 'taken': json.loads((HERE / 'taken-r0001.json').read_text()),
            'stop': json.loads((HERE / 'stop-week45-r0001.json').read_text()),
            'script_sha256': hashlib.sha256((HERE / 'script.json').read_bytes()).hexdigest()}


def problems(data, claims=CLAIMS):
    out = []

    def same(name, got, want):
        if got != want:
            out.append(f'{name}: {got!r} is not {want!r}')

    weeks = data['weeks']
    same('script', data['script_sha256'], claims['script_sha256'])
    same('weeks', len(weeks), claims['weeks'])
    same('start', weeks[0]['start_image_sha256'][:8], claims['start_prefix'])
    for a, b in zip(weeks, weeks[1:]):
        if b['start_image_sha256'] != a['image_sha256']:
            out.append(f'week {b["step"]} does not start where week {a["step"]} ends')
    for w in weeks:
        same(f'week {w["step"]} script', w['script_sha256'], claims['script_sha256'])
    same('draws', sum(w['draws'] for w in weeks), claims['draws'])
    tally, matches = {'won': 0, 'drawn': 0, 'lost': 0}, 0
    for w in weeks:
        r = w['result']
        if r and CLUB in r['teams']:
            k = r['teams'].index(CLUB)
            ours, theirs = r['goals'][k], r['goals'][1 - k]
            tally['won' if ours > theirs else 'drawn' if ours == theirs else 'lost'] += 1
            matches += 1
    same('matches', matches, claims['matches'])
    same('results', tally, claims['club_matches'])
    same('repairs', sum(len(w['team_selections']) for w in weeks), claims['repairs'])
    same('rule P', [w['step'] for w in weeks for u in w['rule_p'] if u.get('rule') != 'Q'], claims['rule_p_weeks'])
    same('rule Q', [[w['step'], u['out'][0], u['in'][0]] for w in weeks for u in w['rule_p'] if u.get('rule') == 'Q'], claims['rule_q'])
    main, team, undone, boxes = {}, {}, {}, {}
    for w in weeks:
        for a in w['actions']:
            if a['screen'] != 'team':
                main[a['id']] = [w['step'], sum(k[1] for k in a['keys'])]
            elif a['keys']:
                team[a['id']] = [w['step'], a['keys'][-1][1] - a['keys'][0][1]]
            else:
                undone[a['id']] = [w['step'], a['keys_not_sent']]
        for b in w['boxes']:
            boxes[b['id']] = [w['step'], b['draws_at']]
    same('main costs', main, claims['main_cost'])
    same('team costs', team, claims['team_cost'])
    same('not done', undone, claims['team_not_done'])
    same('boxes', boxes, claims['boxes'])
    same('actions reached', sorted([*main, *team, *undone, *boxes]), list(range(1, 31)))
    same('under the bar', [[r['action'], r['place'], r['id']] for r in data['taken']['under_the_bar']], claims['under_the_bar'])
    same('twenty places', [[m['week'], m['in'], m['out']] for m in data['taken']['twenty_places_changed']], claims['twenty'])
    same('replay bars', {r['action']: r['bar_at_entry'] for r in data['replay']}, claims['replay_bar'])
    for r in data['replay']:
        done = next(a for a in weeks[r['week'] - 1]['actions'] if a['id'] == r['action'])
        if done['screen'] != 'team':
            same(f'replay {r["action"]} bytes', sum(c['length'] for c in r['changes']) >= done['bytes_changed'], True)
        for c in r['changes']:
            if c['block'] in NAMES and ('before' in c or 'after' in c):
                out.append(f'replay {r["action"]}: name table values')
    squad = data['stop']['squad']
    same('keepers', [r['id'] for r in squad[:11] if r['position'] == 0 and r['eligible']], claims['stop_eleven_keepers'])
    same('bench', [r['id'] for r in squad[11:] if r['eligible']], claims['stop_bench_eligible'])
    same('bench is keepers', [r['position'] for r in squad[11:] if r['eligible']], [0, 0])
    same('first recording', len(data['first']), claims['first_recording_weeks'])
    for old, new in zip(data['first'], weeks):
        same(f'first recording week {old["step"]}', [old['image_sha256'], old['draws']], [new['image_sha256'], new['draws']])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', required=True)
    ap.parse_args()
    bad = problems(load())
    print('\n'.join(bad) if bad else 'T704: the records hold what F697 states')
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
