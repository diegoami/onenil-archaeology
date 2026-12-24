#!/usr/bin/env python3
"""T660 (F655): the record against its script, T619's week record and the finding's tables. Reads tracked files only.

    python3 runs/T660/check.py --check
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = 'order-and-own-tactic-script.json'


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    r = read(HERE / 'run-r0001.json')
    finding = (ROOT / 'findings/F655.md').read_text()
    start = read(ROOT / 'runs/T619/weeks/week-40-r0001.json')['entry']['image_sha256']
    need((r['task'], r['week'], r['start_week'], r['start_image_sha256']) == ('T660', 41, 40, start), 'the start')
    need(hashlib.sha256((HERE / SCRIPT).read_bytes()).hexdigest() == '05a48894522b7df0de5ff56e166cb3178401916edaf32e44786b03788fd74dd2', "the script's copy")
    s = r['script_record']
    need(s['script'] == read(HERE / SCRIPT), 'the script run is not the file')
    need([k['entry'] for k in s['keys']] == list(range(len(s['script']))) and all(k['taken'] for k in s['keys']), 'an entry missed or a key not taken')
    for k in s['keys']:
        pt = ' '.join(f'{a} {b}' for a, b in k['at'].items())
        need(f"| {k['entry']} | {pt} | {k['key']} | {k['where']} | {k['poll']:,} | {k['tick']:,} | {k['minutes_left']} | {k['draws_before']:,} | yes |" in finding, f"entry {k['entry']} in the table")
    waits = read(HERE / 'waits-r0001.json')['waits']
    need(waits[0]['inside'] == {'team': 0, 'order': 0} and waits[1]['inside']['order'] == 1 and waits[1]['order_waits_so_far'] == 1 and waits[1]['caller'] == '232A:09A3', 'order 1 is the order screen')
    need(r['rows_sha256'] == hashlib.sha256(json.dumps(r['rows'], separators=(',', ':')).encode()).hexdigest(), 'rows digest')
    need(sum(r['chain_draws']) == r['draws'] and r['resumed_at'] == [], 'the draws or a resume')
    need(r['tail']['from'] == 221203 and [d[0] for d in r['tail']['draws']] == list(range(221203, r['draws'])), 'the draws from 8434')
    so = r['shootout']
    setups = [e for e in so if e['at'] == 'set-up']
    returns = [e for e in so if e['at'] == 'return']
    need(len(setups) == len(returns) == 12, 'twelve kicks')
    score = [0, 0]
    for n, (a, b) in enumerate(zip(setups, returns), 1):
        gained = [b['D0C4_D0C5'][i] - a['before'][i] for i in (0, 1)]
        need(a['kick'] == b['kick'] == n and a['before'] == score and a['club'] == (130, 112)[a['side']] and gained in ([0, 0], [1, 0] if a['side'] == 0 else [0, 1]), f'kick {n}')
        score = b['D0C4_D0C5']
        shot = [e['draw'] for e in so if e['at'] == 'shot' and e['kick'] == n]
        row = (f"| {n} | {a['club']} | {a['id']} | {a['draw']:,} | {format(shot[0], ',') if shot else '-'} | {b['draw']:,} | {'in' if any(gained) else 'not in'} | {score[0]}-{score[1]} | "
               f"{sum(q['kick'] == n for q in r['refusals'])} |")
        need(row in finding, f'kick {n} in the table')
    need(score == [2, 3], '112 wins 3-2')
    run_a = read(ROOT / 'runs/T638/run-A-r0001.json')
    first = [e for e in run_a['shootout'] if e['at'] == 'kick']
    named = [x['shooter']['id'] for x in run_a['rows'] if x['kind'] == 'setup-entry' and x['draw'] >= first[0]['draw']]
    for club in (130, 112):
        x = [i for e, i in zip(first, named) if e['club'] == club]
        y = [e['id'] for e in setups if e['club'] == club]
        for n in range(max(len(x), len(y))):
            row = f"| {club} | {n + 1} | {x[n] if n < len(x) else '-'} | {y[n] if n < len(y) else '-'} |"
            need(row in finding, f'the kickers: {row}')
    last = [g for g in r['goal_lists'] if g['at'] == 'last-tick'][-1]
    need([(x['club'], [e['id'] for e in x['entries']]) for x in last['sides']] == [(130, [2586]), (112, [2228])] and r['result_byte'] == 0x11, 'the score of play')
    need(r['tie_calendar']['112']['before'] == [4, 130, 0x11] and r['tie_calendar']['112']['after'] == [4, 130, 0x81], "the winner's flag")
    return out


if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        sys.exit('usage: check.py --check')
    found = problems()
    print('\n'.join(found) or 'T660: the scripted match: ok')
    sys.exit(bool(found))
