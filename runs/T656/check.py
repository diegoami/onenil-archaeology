#!/usr/bin/env python3
"""T656 (F651): the record against T619's week record, against itself and against the finding's table. Reads tracked files only.

    python3 runs/T656/check.py --check
"""
import hashlib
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

    r = read(HERE / 'run-r0001.json')
    finding = (ROOT / 'findings/F651.md').read_text()
    start = read(ROOT / 'runs/T619/weeks/week-17-r0001.json')['entry']['image_sha256']
    need((r['week'], r['start_week'], r['start_image_sha256']) == (18, 17, start), 'the start')
    need(r['setting']['want'] == 1 and r['policy'] == 'first-eligible-remaining-v2' and r['resumed_at'] == [], 'setting, policy or a resume')
    need(r['rows_sha256'] == hashlib.sha256(json.dumps(r['rows'], separators=(',', ':')).encode()).hexdigest(), 'rows digest')
    need(sum(r['chain_draws']) == r['draws'] and len(r['chain_draws']) == len(r['chains']), 'the chains do not add up to the draws')
    so = r['shootout']
    steps = [(e['at'], e['draw']) for e in so if e['at'] not in ('set-up', 'shot', 'return')]
    need(steps == [('d904-first', 163492), ('7E73', 163492), ('7EBE', 190194), ('d904-second', 221354), ('8434', 221354), ('shootout-end', 223542)], 'the steps')
    need(r['tail']['from'] == 221354 and [d[0] for d in r['tail']['draws']] == list(range(221354, r['draws'])), 'the draws from 8434')
    setups = [e for e in so if e['at'] == 'set-up']
    returns = [e for e in so if e['at'] == 'return']
    need(len(setups) == len(returns) == 8, 'eight kicks')
    score = [0, 0]
    for n, (s, x) in enumerate(zip(setups, returns), 1):
        gained = [x['D0C4_D0C5'][i] - s['before'][i] for i in (0, 1)]
        need(s['kick'] == x['kick'] == n and s['before'] == score and s['club'] == (130, 103)[s['side']] and gained in ([0, 0], [1, 0] if s['side'] == 0 else [0, 1]), f'kick {n}')
        score = x['D0C4_D0C5']
        shot = [e['draw'] for e in so if e['at'] == 'shot' and e['kick'] == n]
        row = (f"| {n} | {s['club']} | {s['side']} | {s['id']} | {s['draw']:,} | {format(shot[0], ',') if shot else '-'} | {x['draw']:,} | {'in' if any(gained) else 'not in'} | "
               f"{score[0]}-{score[1]} | {sum(q['kick'] == n for q in r['refusals'])} |")
        need(row in finding, f'kick {n} in the table')
    need(score == [0, 2], '103 wins 2-0')
    need([p['at'] for p in r['pitch']] == [f'set-up-of-kick-{n}' for n in range(1, 9)], 'a pitch reading at each set-up')
    last = [g for g in r['goal_lists'] if g['at'] == 'last-tick'][-1]
    need([(s['club'], [e['id'] for e in s['entries']]) for s in last['sides']] == [(130, [2589]), (103, [2048])] and r['result_byte'] == 0x11, 'the score of play')
    need(r['tie_calendar']['103']['before'] == [3, 130, 0x11] and r['tie_calendar']['103']['after'] == [3, 130, 0x81], "the winner's flag")
    need(r['tie_calendar']['130']['before'] == [3, 103, 0x10] and r['tie_calendar']['130']['after'] == [3, 103, 0x40], "the loser's entry")
    need([s[1] for s in r['screens'] if s[0] == 221354] == ['space'] + ['Return'] * 11, 'the keys at the shoot-out')
    return out


if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        sys.exit('usage: check.py --check')
    found = problems()
    print('\n'.join(found) or 'T656: the second watched shoot-out: ok')
    sys.exit(bool(found))
