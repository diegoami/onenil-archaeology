#!/usr/bin/env python3
"""T638 (F633): the three records against T619's week records, against themselves and against the finding's table; and `DA41` run on T643's made-up match. Reads tracked files only.

    python3 runs/T638/check.py --check
"""
import hashlib
import importlib.util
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


def pitch_cells_in_set():
    """`88DA` and `DA41` on T643's made-up match (runs/T643/): the cells of the built view's pitch rows r = -9 to 9 whose character is in the set `DS:0D36`, which `6F98` refuses a step on."""
    def load(name, path):
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    oracle = load('t638_t643_oracle', ROOT / 'runs/T643/oracle.py')
    states = load('t638_t643_states', ROOT / 'runs/T643/states.py')
    machine = oracle.Machine()
    ds, regions = states.world(oracle)
    machine.start(ds, regions)
    machine.call('0AB9:88DA', near=True)
    machine.call('0AB9:DA41', near=True)
    view = machine.read(oracle.BACKGROUND, 4000)
    blocked = ds[0x0D36:0x0D56]
    in_set = lambda row: [(row, col) for col in range(80) if blocked[view[160 * row + 2 * col] >> 3] >> (view[160 * row + 2 * col] & 7) & 1]
    return any(blocked), [cell for r in range(-9, 10) for cell in in_set(14 + r)]


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    finding = (ROOT / 'findings/F633.md').read_text()
    has_set, cells = pitch_cells_in_set()
    need(has_set and cells == [], f'a fresh pitch holds cells of the set DS:0D36: {cells[:5]}')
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
        if run == 'A':
            kicks = [e for e in r['shootout'] if e['at'] == 'kick']
            after = [e for e in r['shootout'] if e['at'] == 'kicked']
            need(r['calendar_entry'] == [4, 112, 16] and (home, away) == (112, 130), 'A: the tie')
            need([e['at'] for e in r['shootout'] if e['at'] not in ('kick', 'kicked')] == ['d904-first', '7E73', '7EBE', 'd904-second', 'shootout-start', 'shootout-end'], 'A: the steps')
            need(len(kicks) == len(after) == 9 and r['shootout'][-1]['D0C4_D0C5'] == [2, 4], 'A: nine kicks, 112 wins 4-2')
            takers = [x['shooter']['id'] for x in r['rows'] if x['kind'] == 'setup-entry' and x['draw'] >= kicks[0]['draw']]
            need(takers == [2236, 2581, 2229, 2582, 2228, 2592, 2238, 2594, 2227], 'A: the takers of the set-ups')
            score = [0, 0]
            for n, (k, x) in enumerate(zip(kicks, after), 1):
                gained = [x['D0C4_D0C5'][i] - k['before'][i] for i in (0, 1)]
                need(k['before'] == score and gained in ([0, 0], [1, 0] if k['side'] == 0 else [0, 1]) and k['club'] == (130, 112)[k['side']], f'A: kick {n}')
                score = x['D0C4_D0C5']
                need(f"| {n} | {k['club']} | {k['side']} | {takers[n - 1]} | {'in' if any(gained) else 'not in'} | {score[0]}-{score[1]} | {k['draw']:,} |" in finding, f'A: kick {n} in the table')
            start = kicks[0]['draw']
            need([s[1] for s in r['screens'] if s[0] == start] == ['space'] + ['Return'] * 10, 'A: the keys at the shoot-out')
            need(sum(x['kind'] == 'goal-path' for x in r['rows']) == sum(score), 'A: the goal paths are the kicks in')
        if run == 'A':
            cal = read(HERE / 'calendar-A-r0001.json')
            need(cal['image_sha256'] == r['image_sha256'] and cal['clubs']['112']['calendar_before'] == [4, 130, 0x11] and cal['clubs']['112']['calendar_after'] == [4, 130, 0x81], 'A: the winner\'s flag')
            need(cal['clubs']['130']['calendar_before'] == r['calendar_entry'] and cal['clubs']['130']['calendar_after'] == [4, 112, 0x40], 'A: the loser\'s entry')
        if run == 'A':
            cut = read(HERE / 'draws-A-r0001.json')
            need(cut['draw_sequence_sha256'] == r['draw_sequence_sha256'] and cut['draws_in_run'] == r['draws'], 'A: the draw slice is not of this run')
            need([d[0] for d in cut['draws']] == list(range(cut['from'], cut['to'] + 1)) and all(0 <= d[2] < len(cut['chains']) for d in cut['draws']), 'A: the draw slice')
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
