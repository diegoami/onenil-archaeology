#!/usr/bin/env python3
"""T638: ONE watched week from a T619 image, with T268's observe-only hooks (runs/T478/shots.py, runs/T494/goallist.py), its snapshot (runs/T478/snapshot.py) and the shoot-out's hooks. A child of runs/T638/parent.py, which holds the capture lock.

    python3 runs/T638/match.py --run A|B|C [--lock-held] [--draws N]     N: stop after N draws (a smoke run: no output kept, its own snapshot)

Writes .cache/oracle/T638/<run>/match.json.gz and image.1-0 (private); a snapshot every 15 minutes, from which a restarted run goes on.
Keys: the loop's (`runtime/emul/match.py`: none in a timed delay, Return at the team screen, N at a Y/N question, Return at the kick order). The one key added, inside a shoot-out only, is F392's:
Escape on the human side's squad screen, which leads to the kick order. Any other unknown screen stops the run.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478')]
import importlib.util  # noqa: E402

POLICY = 'first-eligible-remaining-v2'
RUNS = {'A': (40, 41), 'B': (36, 37), 'C': (23, 24)}       # the image at the end of the first week; the watched week
SHOOTOUT = []       # the events of the shoot-out and of the tie, in order; carried over a snapshot
SITES = {'0AB9:E0AC': 'd904-first', '0AB9:7E73': '7E73', '0AB9:7EBE': '7EBE', '0AB9:E0F7': 'd904-second', '0AB9:8434': 'shootout-start', '0AB9:E101': 'shootout-end'}


def squad_screen(text):
    """F392 item 6: the squad list whose bottom line offers MAKE SUBSTITUTION and Esc-exit."""
    return 'MAKE SUBSTITUTION' in text.upper() and 'ESC' in text.upper()


def screen_keys(sc, text, highlighted):
    started = any(e['at'] == 'shootout-start' for e in SHOOTOUT) and not any(e['at'] == 'shootout-end' for e in SHOOTOUT)
    return ['Escape'] if started and squad_screen(text) else None


def shootout_hooks(week):
    def counts(g):
        return [g.rd(0xD0C4, 1), g.rd(0xD0C5, 1)]

    def site(name):
        def fn(g):
            SHOOTOUT.append({'at': name, 'draw': week.draws, 'D0C4_D0C5': counts(g), 'al': g.reg('ax') & 0xFF, 'clubs': [g.rd(0xD6E4), g.rd(0xD6E6)]})
        return fn

    def kick(g):            # 0AB9:83FB: 8354 has its taker (seg_0AB9_14.asm 8358-83F9); the frame of the caller is [BP+4]
        frame = g.reg('ss') * 16
        link = g.word_at(frame + ((g.reg('bp') + 4) & 0xFFFF))
        byte = lambda off: g.mem(frame + ((link + off) & 0xFFFF), 1)[0]
        side = byte(-0x1F)
        turn = byte(-0x1E + side)
        slot = byte(-0x1A + 12 * side + turn)
        record = g.DS * 16 + 0xCCEF + 0x19 * slot
        SHOOTOUT.append({'at': 'kick', 'draw': week.draws, 'side': side, 'turn': turn, 'slot': slot, 'id': g.word_at(record + 0xE), 'club': g.rd(0xD6E4 + 2 * side), 'before': counts(g)})

    def kicked(g):          # 0AB9:841E: the kick is over
        SHOOTOUT.append({'at': 'kicked', 'draw': week.draws, 'D0C4_D0C5': counts(g)})

    for address, name in SITES.items():
        week.g.code_hook(address, site(name))
    week.g.code_hook('0AB9:83FB', kick)
    week.g.code_hook('0AB9:841E', kicked)


def t619_record(week):
    return json.loads((ROOT / f'runs/T619/weeks/week-{week:02d}-r0001.json').read_text())['entry']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True, choices=sorted(RUNS))
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--draws', type=int)
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    import shots
    import scorers
    import snapshot
    spec = importlib.util.spec_from_file_location('t638_goallist', ROOT / 'runs/T494/goallist.py')
    goallist = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(goallist)
    files = ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T638/match.py')
    harness = {name: {'commit': subprocess.run(['git', 'log', '-1', '--format=%H', '--', name], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip(),
                      'sha256': hashlib.sha256((ROOT / name).read_bytes()).hexdigest()} for name in files}
    start_week, watched = RUNS[a.run]
    out = ROOT / '.cache/oracle/T638' / (a.run if not a.draws else f'smoke-{a.run}')
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    out.mkdir(parents=True, exist_ok=True)
    (image,) = (ROOT / '.cache/oracle/T619/images').glob(f'week-{start_week:02d}-*.1-0')
    raw = image.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == t619_record(start_week)['image_sha256'], 'not the image of the week record'
    club = scorers.block(raw, 'DS:DCBA')[0]
    week = raw[144042]
    o = oracle.Oracle(raw, team_policy=POLICY)
    setting = cfg.set_watch(o, 1)
    ranges, state = {}, {}
    rows = shots.install(o.w, ranges, state)
    goal_lists, last_tick = [], []
    goal_list = goallist.hooks(o.w, club, goal_lists, last_tick)
    shootout_hooks(o.w)
    o.w.screen_keys = screen_keys
    if a.draws:
        class Enough(Exception):
            pass

        def stop(g):
            if o.w.draws - o.draws_before >= a.draws:
                raise Enough
        o.w.g.code_hook('24BC:0CFD', stop)
    try:
        img, info, meta = snapshot.run_week(o, out / 'snapshot.pkl.gz', ranges, state, extra={'goal_lists': goal_lists, 'last_tick': last_tick, 'shootout': SHOOTOUT},
                                            source=hashlib.sha256(raw).hexdigest())
    except Exception as error:
        if a.draws and type(error).__name__ == 'Enough':
            print(a.run, 'smoke ok:', o.w.draws - o.draws_before, 'draws,', len(rows), 'rows,', sum('ticks' in r for r in ranges.values()), 'players ticked', flush=True)
            return
        print('STOPPED', type(error).__name__, error, 'at draw', o.w.draws, flush=True)
        print(o.w.g.screen().text(), flush=True)
        (out / 'stopped.json').write_text(json.dumps({'type': type(error).__name__, 'message': str(error), 'draws': o.w.draws, 'screen': o.w.g.screen().text(), 'shootout': SHOOTOUT}))
        raise
    start, draws_at_start = meta['start'], meta['draws_at_start']
    goal_lists.extend(last_tick)
    goal_list(o.w.g, 'week-end')
    for reading in goal_lists:
        reading['draw'] -= draws_at_start
        for side in reading['sides']:
            for entry in side['entries']:
                if 0 < entry['id'] * 8 + 8 <= len(scorers.block(img, '[DS:D7BA]')):
                    entry.update(scorers.player(img, entry['id']))
    chains, draws, screens, delays = {}, [], [], []
    for e in o.w.events[start:]:
        if e['kind'] == 'draw':
            draws.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n']])
        elif e['kind'] == 'screen':
            screens.append([len(draws), e.get('action'), e['digest']])
        elif e['kind'] == 'delay':
            delays.append([len(draws), e['digest']])
    score = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week]
    calendar = list(scorers.block(raw, '[DS:D7CA]')[174 * (club - 1) + 3 * week:174 * (club - 1) + 3 * week + 3])
    eleven = [dict(place=p, id=i, **scorers.player(img, i)) for p, i in scorers.places(img, club)[:11]]
    doc = {'run': a.run, 'week': watched, 'start_week': start_week, 'start_image_sha256': hashlib.sha256(raw).hexdigest(), 'club': club, 'week_before': week, 'week_after': info['week'],
           'calendar_entry': calendar, 'eleven': eleven, 'draws': len(draws), 'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'result_byte': score, 'goals_for': score & 0xF,
           'goals_against': score >> 4, 'image_sha256': info['image_sha256'], 'team_selections': info['team_selections'], 'key_waits': info['key_waits'], 'actions': info['actions'],
           'screens': screens, 'delays': delays, 'goal_lists': goal_lists, 'shootout': [dict(e, draw=e['draw'] - draws_at_start) for e in SHOOTOUT], 'harness': harness,
           'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'before_sha256')}, 'policy': POLICY, 'rows': [dict(r, draw=r['draw'] - draws_at_start) for r in rows],
           'range_215D': ranges, 'seconds': meta['seconds'], 'resumed_at': meta['resumed_at']}
    (out / 'image.1-0').write_bytes(img)
    with gzip.open(out / 'match.json.gz', 'wt') as f:
        json.dump(doc, f)
    print(a.run, 'done', len(draws), info['image_sha256'][:8], doc['seconds'], flush=True)


if __name__ == '__main__':
    main()
