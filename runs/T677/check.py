#!/usr/bin/env python3
"""T677 (F672): the records of the watched match's stops against each other and against T660's and T661's records. Reads tracked files only.

    python3 runs/T677/check.py --check
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    def rec(name):
        return read(HERE / f'{name}.json')

    finding = (ROOT / 'findings/F672.md').read_text()
    captures = {t: read(ROOT / f'runs/{t}/run-r0001.json') for t in ('T660', 'T661')}
    records = sorted(p.name[:-5] for p in HERE.glob('*-r000?.json') if 'next-week' not in p.name)
    for name in records:
        r = rec(name)
        c = captures[r['capture']]
        need(r['start_image_sha256'] == c['start_image_sha256'], f'{name}: the start image')
        need(r['control']['image_sha256'] == c['image_sha256'] and r['control']['draws_from_snapshot'] == c['draws'] - r['from_draw'], f'{name}: the control is not the capture')
        need(r['draws_total'] == r['from_draw'] + r['draws_from_snapshot'], f'{name}: the draw count')
        need(all(k['taken'] for k in r['keys']), f'{name}: a key not taken')
        need(f"`{r['snapshot_sha256'][:8]}`" in finding, f'{name}: the snapshot digest in the finding')

    def key(r, name):
        return [k for k in r['keys'] if k['key'] == name]

    def table(r, label):
        need(f"| {label} | {r['from_draw']:,} | {r['draws_total']:,} | `{r['image_sha256'][:8]}` |" in finding, f'{label}: its row in the finding')

    for half, state in (('first', 1), ('second', 0)):
        r = rec(f'r-{half}-run-r0001')
        (k,) = key(r, 'R')
        need(r['stopped'] is None and r['state_at_key']['D0B8'] == state and r['state_at_key']['D074'] == 0, f'R {half}: the state at the key')
        need((r['state_at_end']['D074'], r['state_at_end']['D075']) == (1, 1), f'R {half}: D074 and D075')
        acted = [m for m in r['marks'] if m[2]['D074'] == 1][0]
        need(r['control']['first_different_draw'] == acted[0] and acted[2]['D0B8'] == 1, f'R {half}: the draws part where the clock runs and R acts')
        need((r['state_at_key']['goals_0'], r['state_at_key']['goals_1']) == (r['state_at_end']['goals_0'], r['state_at_end']['goals_1']), f'R {half}: the score')
        need(not any(m[1] == '0AB9:E008' for m in r['marks']), f'R {half}: no result screen')
        need((acted[0] == k['draws_before']) == (state == 1), f'R {half}: acts at once only with the clock running')
        n = rec(f'r-{half}-next-week-r0001')
        need(n['after_image_sha256'] == r['image_sha256'] and n['match_ticks'] > 0 and (n['state_at_first_tick']['D074'], n['state_at_first_tick']['D075']) == (0, 0), f'R {half}: the next week is watched')
        table(r, f'R {half} half')
    need(rec('r-first-run-r0001')['ticks_after_key'] == 0, 'R first half: a tick after it')

    base = rec('injury-nokey-r0001')
    need(base['notice']['draw'] == 87861 and base['notice']['state']['D6E2'] == 1 and base['injured_at_snapshot'] == [2583], 'injury: the notice')
    for name in ('escape', 'return-leave'):
        r = rec(f'injury-{name}-r0001')
        need((r['sequence_sha256'], r['image_sha256'], r['squad_at_end']) == (base['sequence_sha256'], base['image_sha256'], base['squad_at_end']), f'injury {name}: not as with no key')
    need([k['key'] for k in rec('injury-escape-r0001')['keys'] if k['where'] == 'notice'] == ['Esc'], 'injury: the Escape')
    opened = lambda r: sum(1 for m in r['marks'] if m[1] == '0AB9:D5D6')
    need(opened(rec('injury-return-leave-r0001')) > opened(rec('injury-escape-r0001')), 'injury: Return opens the team screen, Escape does not')
    s = rec('injury-return-swap-r0001')
    w = s['swap']
    need(w['out_id'] == 2583 and s['squad_at_end'][w['in_place'] - 1] == 2583 and w['in_id'] in s['squad_at_end'][:11] and s['state_at_end']['D6E2'] == 0 and s['state_at_end']['D6E0'] == base['state_at_end']['D6E0'] - 1, 'injury: the swap')
    for name in ('nokey', 'escape', 'return-leave', 'return-swap'):
        table(rec(f'injury-{name}-r0001'), f'notice, {name}')

    for half, at in (('first', 167693), ('second', 195438)):
        r = rec(f'extra-{half}-run-r0001')
        need(r['from_draw'] == at and r['stopped'] is None, f'extra {half}: the start')
        flips = [k for k in r['keys'] if k['where'] == 'team' and k['tactics_before'] != k['tactics_after']]
        need(len(flips) == 1 and (flips[0]['tactics_before'], flips[0]['tactics_after'], flips[0]['draws_before']) == (75, 74, at), f'extra {half}: one tactic')
        need(r['control']['first_different_draw'] > at, f'extra {half}: the draws')
        table(r, f'tactic, {half} half of extra time')

    none = rec('result-none-r0001')
    need(none['control']['first_different_draw'] is None and none['image_sha256'] == captures['T661']['image_sha256'], 'result: no key is the capture')
    space = rec('result-space-r0002')
    need([p[1] for p in space['result_pressed']] == ['Escape'] and (space['sequence_sha256'], space['image_sha256']) == (none['sequence_sha256'], none['image_sha256']), 'result: Space changes nothing')
    ret = rec('result-return-continue-r0001')
    esc = rec('result-return-escape-r0003')
    need([p[1] for p in ret['result_pressed']] == ['Return'] and [p[1] for p in esc['result_pressed']] == ['Escape'], 'result: the second keys')
    need((ret['sequence_sha256'], ret['image_sha256']) == (esc['sequence_sha256'], esc['image_sha256']) and ret['image_sha256'] != none['image_sha256'], 'result: Return then either leaving key')
    a, b = none['squad_at_end'], ret['squad_at_end']
    need((a[9], a[10], b[9], b[10]) == (2589, 2590, 2590, 2589) and ret['injured_at_end'] == [2589], 'result: the injured player moved to place 11')
    for r, label in ((none, 'result, n'), (ret, 'result, Return then Return'), (esc, 'result, Return then Escape'), (space, 'result, Space then Escape')):
        table(r, label)
    return out


def main():
    found = problems()
    for p in found:
        print('problem:', p)
    print('T677:', 'ok' if not found else f'{len(found)} problems')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
