#!/usr/bin/env python3
"""T619 (F614): the records against each other, against F426's and against the finding's tables. Reads tracked files only; no emulator.

    python3 runs/T619/check.py --check
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DELAY_WEEKS = [12, 21, 32, 38, 41]
CHAIN_CALLS = ['call-01-r0001', 'call-02-r0001', 'call-03-r0002', 'call-04-r0001', 'call-05-r0001', 'call-06-r0001']
SEASON = [(56, 57), (57, 0), (0, 1), (1, 2), (2, 3), (3, 4)]


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    before = read(ROOT / 'runs/T431/census-r0001.json')['weeks']
    finding = (ROOT / 'findings/F614.md').read_text()
    weeks = [read(HERE / 'weeks' / f'week-{w:02d}-r0001.json') for w in range(1, 57)]
    for w, r in enumerate(weeks, 1):
        e, old = r['entry'], before[str(w)]
        equal = (e['draws'], e['image_sha256']) == (old['draws'], old['image_sha256'])
        need(r['week'] == w and r['f426'] == [old['draws'], old['image_sha256']], f'week {w}: not F426\'s week')
        need(r['equals_f426'] == equal == (w <= 11), f'week {w}: equality with F426')
        need((r['delay_stops'] > 0) == (w in DELAY_WEEKS), f'week {w}: delay stops')
        row = f"| {w} | {e['draws']:,} | `{e['image_sha256'][:8]}` | {r['delay_stops']} | {r['seconds']:,} | {old['draws']:,} | `{old['image_sha256'][:8]}` | {'yes' if equal else 'no'} |"
        need(row in finding, f'week {w}: table row')
    need(f"{sum(r['entry']['draws'] for r in weeks):,} draws in all" in finding, 'the total')

    chain = read(HERE / 'chain-r0001.json')['weeks']
    need([c['week'] for c in chain] == list(range(1, 57)), 'chain: the weeks')
    need(all(c['end_sha256'] == r['entry']['image_sha256'] for c, r in zip(chain, weeks)), 'chain: the ends')
    need(all(a['end_sha256'] == b['start_sha256'] for a, b in zip(chain, chain[1:])), 'chain: a link')
    need([c['week'] for c in chain if c['start_from'].startswith('measured')] == [1, 41], 'chain: the measured starts')

    calls = [read(HERE / 'season' / f'{name}.json') for name in CHAIN_CALLS]
    need([(c['week_before'], c['week_after']) for c in calls] == SEASON, 'season: the weeks')
    need(calls[0]['start_image_sha256'] == chain[-1]['end_sha256'], 'season: not from week 56')
    need(all(a['image_sha256'] == b['start_image_sha256'] for a, b in zip(calls, calls[1:])), 'season: a link')
    need(all(c['stopped'] is None and c['delay_stops'] == 0 for c in calls), 'season: a stop or a delay')
    for n, c in enumerate(calls, 1):
        need(f"| {n} | {c['week_before']} to {c['week_after']} | {c['draws']:,} | `{c['image_sha256'][:8]}` |" in finding, f'call {n}: table row')
    stopped = read(HERE / 'season/call-03-r0001.json')
    need(stopped['stopped'] and 'no main menu' in stopped['stopped']['message'] and stopped['image_sha256'] == calls[1]['image_sha256'], 'call 3, first try')
    need([c['end_sha256'] for c in read(HERE / 'chain-r0002.json')['calls']] == [c['image_sha256'] for c in calls], 'chain: the calls')

    dismissed = read(HERE / 'dismissals-r0001.json')['dismissals']
    need(dismissed == [{'week': 58, 'slot': 1, 'person': 130, 'address': 'DS:DD3B', 'byte': 76, 'draws': 9962, 'entry': 76, 'byte2_before': 127, 'byte2_after': 64}], 'the dismissal')
    need(read(HERE / 'dismissals-r0002.json')['dismissals'] == [], 'a second dismissal')

    d = dismissed[0]
    need(d['address'] == f"DS:{0xDCB9 + d['person']:04X}" and d['entry'] == d['byte'] and d['byte2_after'] == d['byte2_before'] // 2 + 1, 'the dismissal\'s arithmetic (F629)')
    second = read(HERE / 'offer-r0002.json')
    need((second['slot'], second['person'], second['offer_byte'], second['offer_byte_after_call_4']) == (d['slot'], d['person'], 121, 0), 'the offer')
    need(second['image_sha256'] == calls[2]['image_sha256'] and [(s['call'], s['key']) for s in second['screens']] == [(3, 'Escape'), (4, 'n')], 'the offer\'s image and keys')
    offer = read(HERE / 'offer-r0001.json')['calls']
    need([(c['call'], c['key'], len(c['at']), c['equals_call_record']) for c in offer] == [(3, 'Escape', 1, True), (4, 'n', 1, True)], 'the offer\'s keys')
    need([c['at'][0]['words'] for c in offer] == [['wants you to manage', 'Press ESC'], ['Do you want to join', '(Y/N)']], 'the offer\'s words')
    return out


if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        sys.exit('usage: check.py --check')
    found = problems()
    print('\n'.join(found) or 'T619: 56 weeks, 6 calls: ok')
    sys.exit(bool(found))
