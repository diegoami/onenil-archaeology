#!/usr/bin/env python3
"""T694 (F689): the records against each other, T660's and T661's records and the finding. Reads tracked files only.

    python3 runs/T694/check.py --check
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
        return read(HERE / f'{name}-r0001.json')

    captures = {t: read(ROOT / f'runs/{t}/run-r0001.json') for t in ('T660', 'T661')}
    for path in sorted(HERE.glob('*-r0001.json')):
        if path.name == 'way-out-r0001.json':
            continue
        r = read(path)
        c = captures[r['capture']]
        need(r['start_image_sha256'] == c['start_image_sha256'] and r['control']['image_sha256'] == c['image_sha256'], f'{path.name}: not the capture')
    for case in ('bench', 'none'):
        nokey = rec(f'keeper-{case}-nokey')
        need(nokey['notice']['draw'] == 90202 and nokey['notice']['state']['D6E2'] == 1, f'{case}: the notice')
        for name in ('escape', 'screen-escape'):
            r = rec(f'keeper-{case}-{name}')
            need(r['stopped'] == nokey['stopped'] and r['image_sha256'] == nokey['image_sha256'] and 'no main menu' in r['stopped'], f'{case}, {name}: passed the screen')
    bench = rec('keeper-bench-change')
    need(bench['change']['in_is_keeper'] and bench['state_at_end']['D6E2'] == 0 and bench['squad_at_end'][0] == bench['change']['in_id'], 'bench: the reserve keeper')
    full = rec('keeper-bench-change-full')
    need(full['stopped'] is None and full['change'] == bench['change'] and full['draws_total'] > bench['draws_total'], 'bench: the week\'s end')
    none = rec('keeper-none-change')
    need(not none['change']['in_is_keeper'] and none['state_at_end']['D6E2'] == 0 and 'no main menu' in none['stopped'], 'none: an outfield swap is enough')
    way = rec('way-out')
    need(way['positions_at_play_game'][0] == 0 and way['squad_at_play_game'][0] == 2590 and way['draws'] > way['draw_at_play_game'], 'the way out')
    need([k for k in way['keys'] if k == 'r'] == ['r', 'r'], 'the way out: two steps')
    for half, draw in (('first', 168450), ('second', 196120)):
        r = rec(f'r-{half}-extra-run')
        (k,) = [k for k in r['keys'] if k['key'] == 'R']
        need(r['stopped'] is None and k['draws_before'] == draw and r['control']['first_different_draw'] == draw, f'R {half}: the press')
        order = [k for k in r['keys'] if k['where'] == 'order']
        need(len(order) == 12 and all(k['taken'] for k in order), f'R {half}: the kick order')
        zero = [m for m in r['marks'] if m[1] == '0AB9:7EF0']
        need(zero and zero[0][2]['D074'] == 0, f'R {half}: the shoot-out watched')
    values = (HERE / 'VALUES.md').read_text()
    finding = (ROOT / 'findings/F689.md').read_text()
    for name, key in (('keeper-bench-change-full', 'image_sha256'), ('r-second-extra-run', 'image_sha256')):
        need(rec(name)[key] in values, f'{name}: VALUES.md')
    need(way['image_sha256'] in values, 'way-out: VALUES.md')
    for words in ('has no goalkeeper', 'Cannot hire youths', 'round 0 to 13', 'the shoot-out is watched again', 'The position is saved'):
        need(words in finding, f'the finding: {words}')
    return out


def main():
    found = problems()
    for p in found:
        print('problem:', p)
    print('T694:', 'ok' if not found else f'{len(found)} problems')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
