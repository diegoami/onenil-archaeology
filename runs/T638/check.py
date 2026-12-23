#!/usr/bin/env python3
"""T638 (F633): the three records against T619's week records, against themselves and against the finding's table. Reads tracked files only.

    python3 runs/T638/check.py --check
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNS = {'A': (40, 41), 'B': (36, 37), 'C': (23, 24)}


def j(path):
    return json.loads(Path(path).read_text())


def shown(record):
    """(home club, away club, home goals, away goals) from the last goal list of the shown match; side 1 is the home club."""
    readings = [g for g in record['goal_lists'] if g['at'] == 'last-tick'] or [g for g in record['goal_lists'] if g['at'] == 'week-end']
    away, home = readings[-1]['sides']
    return home['club'], away['club'], home['count'], away['count']


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    finding = (ROOT / 'findings/F633.md').read_text()
    for run, (start, week) in RUNS.items():
        r = read(HERE / f'run-{run}-r0001.json')
        before = read(ROOT / f'runs/T619/weeks/week-{start:02d}-r0001.json')['entry']
        need((r['run'], r['start_week'], r['week'], r['week_before']) == (run, start, week, start), f'{run}: the weeks')
        need(r['start_image_sha256'] == before['image_sha256'], f'{run}: not T619\'s image')
        need(r['setting']['want'] == 1 and r['policy'] == 'first-eligible-remaining-v2', f'{run}: setting or policy')
        need(r['rows_sha256'] == hashlib.sha256(json.dumps(r['rows'], separators=(',', ':')).encode()).hexdigest(), f'{run}: rows digest')
        need(sum(r['chain_draws']) == r['draws'] and len(r['chain_draws']) == len(r['chains']), f'{run}: the chains do not add up to the draws')
        need(not any(x['kind'] == 'hook-error' for x in r['rows']), f'{run}: a hook error')
        need(sum('ticks' in v for v in r['range_215D'].values()) > 0 and r['screens'] and r['actions'][-1].startswith('main menu'), f'{run}: ticks, screens or the end')
        home, away, hg, ag = shown(r)
        row = (f"| {run} | {week} | `{r['start_image_sha256'][:8]}` | {home} v {away} | {hg}-{ag} | {r['draws']:,} | `{r['image_sha256'][:8]}` | {len(r['delays'])} | "
               f"{len(r['team_selections'])} | {len(r['resumed_at'])} | {r['seconds']:,} |")
        need(row in finding, f'{run}: table row {row}')
        counted = sum(x['kind'] == 'goal' for x in r['rows'])
        need(counted == hg + ag or r['shootout'], f'{run}: {counted} goal rows, score {hg}-{ag}')
        if run == 'B':
            need(r['calendar_entry'] == [3, 0, 0] and r['result_byte'] == 0, 'B: club 130 plays after all')
        if run == 'C':
            entries = [e for g in r['goal_lists'] if g['at'] == 'last-tick' for s in g['sides'] for e in s['entries']]
            need([(e['id'], e['flag'], e['x']) for e in entries] == [(1962, 1, 43), (2593, 0, 63)], 'C: the goal list')
            need([(x['kind'], x['d09f']['id']) for x in r['rows'] if x['kind'] == 'goal-not-counted'] == [('goal-not-counted', 1976)], 'C: the goal not counted')
            need(any(x['kind'] == 'setup-entry' and x['shooter']['id'] == 1976 and x['flags']['D0A1'] == 10 for x in r['rows']), 'C: the set-up of 1976')
    return out


if __name__ == '__main__':
    if sys.argv[1:] != ['--check']:
        sys.exit('usage: check.py --check')
    found = problems()
    print('\n'.join(found) or 'T638: three watched weeks: ok')
    sys.exit(bool(found))
