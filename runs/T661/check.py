#!/usr/bin/env python3
"""T661 (F656): the record against its script, T619's week record and the finding's table. Reads tracked files only.

    python3 runs/T661/check.py --check
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = 'after-goal-sub-view-script.json'


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    r = read(HERE / 'run-r0001.json')
    finding = (ROOT / 'findings/F656.md').read_text()
    start = read(ROOT / 'runs/T619/weeks/week-07-r0001.json')['entry']['image_sha256']
    need((r['task'], r['week'], r['start_week'], r['start_image_sha256']) == ('T661', 8, 7, start), 'the start')
    need(hashlib.sha256((HERE / SCRIPT).read_bytes()).hexdigest() == 'a3b68b5efef546e4dbc739f2c1a639f39e612119c4c6059ce900983cd64b1309', "the script's copy")
    s = r['script_record']
    need(s['script'] == read(HERE / SCRIPT), 'the script run is not the file')
    need([k['entry'] for k in s['keys']] == list(range(len(s['script']))) and all(k['taken'] for k in s['keys']), 'an entry missed or a key not taken')
    for k in s['keys']:
        pt = ' '.join(f'{a} {b}' for a, b in k['at'].items())
        need(f"| {k['entry']} | {pt} | {k['key']} | {k['where']} | {k['poll']:,} | {k['tick']:,} | {k['minutes_left']} | {k['draws_before']:,} | yes |" in finding, f"entry {k['entry']} in the table")
    need(r['rows_sha256'] == hashlib.sha256(json.dumps(r['rows'], separators=(',', ':')).encode()).hexdigest(), 'rows digest')
    need(sum(r['chain_draws']) == r['draws'] and r['resumed_at'] == [], 'the draws or a resume')
    need([d[0] for d in r['tail']['draws']] == list(range(r['tail']['from'], r['draws'])), 'the draws kept')
    last = [g for g in r['goal_lists'] if g['at'] == 'last-tick'][-1]
    need([(x['club'], [e['id'] for e in x['entries']]) for x in last['sides']] == [(143, []), (130, [2591, 2586, 2588])] and r['result_byte'] == 3 and s['goals'] == 3, 'the score')
    swap = s['keys'][24]
    first, then = set(swap['squad_before'][:11]), set(swap['squad_after'][:11])
    need((first - then, then - first, swap['D6E2_before'], swap['D6E2_after']) == ({2591}, {2588}, 1, 0), 'the substitution')
    need([v for _, v in s['view_changes']] == [0, 1, 0] and [d for d, _ in s['view_changes']][1:] == [109579, 134799], 'the views')
    return out


if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        sys.exit('usage: check.py --check')
    found = problems()
    print('\n'.join(found) or 'T661: the scripted match: ok')
    sys.exit(bool(found))
