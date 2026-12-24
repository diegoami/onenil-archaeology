#!/usr/bin/env python3
"""T660/T661: a scripted watched week through runs/T642/drive.py, unchanged, keeping also what T656 kept (runs/T656/match.py's hooks, the shots, goal lists and every draw).

    python3 runs/T660/run.py --task T660|T661 [--lock-held] [--draws N]     N: a smoke run

T660 is week 41 from T619's week-40 image with its script, T661 week 8 from the week-7 image with its. drive.py plays the week; this wraps `runs/T478/snapshot.run_week`, which it calls, to install the
observe-only hooks, carry their state over the snapshots, keep a snapshot at half time (the first tick with 45 minutes left), at the first change of the club's squad (T661) and at each entry of
`7E73`, `7EBE` and `8434`, and write .cache/oracle/<task>/match.json.gz (private). drive.py's own result.json and its exit 3 on a script point never reached are unchanged.
"""
import argparse
import gzip
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(ROOT / 'runs/T642')]
TASKS = {'T660': (40, 41, 'runs/T660/order-and-own-tactic-script.json'), 'T661': (7, 8, 'runs/T661/after-goal-sub-view-script.json')}
SQUAD_WATCH = []       # the club's squad words at the start, and which keeps were taken; carried over a snapshot


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(week, t656):
    """Half time and the first squad change ask for a kept snapshot (by T656's DUE list)."""
    g = week.g

    def squad():
        record = g.far(0xD7C2) + 62 * (g.rd(0xDCBA, 1) - 1)
        return [g.word_at(record + 2 * k) for k in range(20)]

    def flags():
        if not SQUAD_WATCH:
            SQUAD_WATCH.append({'start': None, 'half': False, 'swap': False, 'keys': []})
        return SQUAD_WATCH[0]

    def changed(g_):
        f = flags()
        if f['start'] is not None and not f['swap'] and squad() != f['start']:      # 'start' is taken at the first tick: the pre-match selection is not a swap
            f['swap'] = True
            t656.DUE.append('swap')

    def tick(g_):
        f = flags()
        if f['start'] is None:
            f['start'] = squad()
        changed(g_)
        if not f['half'] and g.rd(0xD0AE) <= 45:
            f['half'] = True
            t656.DUE.append('half')

    g.code_hook('0AB9:7A02', tick)
    g.code_hook('24BC:0C17', changed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--task', required=True, choices=sorted(TASKS))
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--draws', type=int)
    a = ap.parse_args()
    start_week, watched, script = TASKS[a.task]
    out = ROOT / '.cache/oracle' / a.task / ('smoke' if a.draws else 'run')
    out.mkdir(parents=True, exist_ok=True)
    (image,) = (ROOT / '.cache/oracle/T619/images').glob(f'week-{start_week:02d}-*.1-0')
    raw = image.read_bytes()
    assert sha(raw) == json.loads((ROOT / f'runs/T619/weeks/week-{start_week:02d}-r0001.json').read_text())['entry']['image_sha256'], 'not the image of the week record'
    import shots
    import scorers
    import snapshot
    t656 = load('t660_t656_match', ROOT / 'runs/T656/match.py')
    goallist = load('t660_goallist', ROOT / 'runs/T494/goallist.py')
    original = snapshot.run_week

    def run_week(o, path, ranges, state, extra=None, every=900, source=None, due=None, after=None, into=None):
        club = scorers.block(raw, 'DS:DCBA')[0]
        base = o.w.draws
        rows = shots.install(o.w, ranges, state)
        goal_lists, last_tick = [], []
        goal_list = goallist.hooks(o.w, club, goal_lists, last_tick)
        flags = t656.tie_hooks(o.w)
        flags()['base'] = base
        install(o.w, t656)
        more = {'goal_lists': goal_lists, 'last_tick': last_tick, 'shootout': t656.SHOOTOUT, 'pitch': t656.PITCH, 'refusals': t656.REFUSALS, 'flags': t656.FLAGS, 'squad': SQUAD_WATCH}
        nxt = [time.monotonic() + 900]
        kept = []

        def is_due():
            return bool(t656.DUE) or time.monotonic() >= nxt[0]

        def keep():
            while t656.DUE:
                name = t656.DUE.pop(0)
                if not (out / f'keep-{name}.pkl.gz').exists():
                    shutil.copy(path, out / f'keep-{name}.pkl.gz')
                    print('kept a snapshot at', name, o.w.draws - base, flush=True)
            nxt[0] = time.monotonic() + 900
            shutil.copy(path, out / 'last-periodic.pkl.gz')

        meta = into if into is not None else {}
        try:
            img, info, got = original(o, path, ranges, state, extra={**(extra or {}), **more}, source=source, due=is_due, after=keep, into=meta)
        except Exception as error:
            if type(error).__name__ != 'Stretch':
                (out / 'stopped.json').write_text(json.dumps({'type': type(error).__name__, 'message': str(error), 'draws': o.w.draws - base, 'screen': o.w.g.screen().text(), 'shootout': t656.SHOOTOUT}))
            raise
        base = got['draws_at_start']
        goal_lists.extend(last_tick)
        goal_list(o.w.g, 'week-end')
        for reading in goal_lists:
            reading['draw'] -= base
            for side in reading['sides']:
                for entry in side['entries']:
                    if 0 < entry['id'] * 8 + 8 <= len(scorers.block(img, '[DS:D7BA]')):
                        entry.update(scorers.player(img, entry['id']))
        chains, draws, screens, delays = {}, [], [], []
        for e in o.w.events[got['start']:]:
            if e['kind'] == 'draw':
                draws.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n'], e['value']])
            elif e['kind'] == 'screen':
                screens.append([len(draws), e.get('action'), e['digest']])
            elif e['kind'] == 'delay':
                delays.append([len(draws), e['digest']])
        week = raw[144042]
        cal = lambda b, c: list(scorers.block(b, '[DS:D7CA]')[174 * (c - 1) + 3 * week:174 * (c - 1) + 3 * week + 3])
        score = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week]
        tie = next((e['clubs'] for e in t656.SHOOTOUT if 'clubs' in e), [])
        files = ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T642/drive.py', 'runs/T642/keyscript.py', 'runs/T660/run.py', script)
        harness = {name: {'commit': subprocess.run(['git', 'log', '-1', '--format=%H', '--', name], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip(),
                          'sha256': hashlib.sha256((ROOT / name).read_bytes()).hexdigest()} for name in files}
        doc = {'task': a.task, 'week': watched, 'start_week': start_week, 'start_image_sha256': sha(raw), 'club': club, 'week_before': week, 'week_after': info['week'], 'calendar_entry': cal(raw, club),
               'tie_calendar': {str(c): {'before': cal(raw, c), 'after': cal(img, c)} for c in tie}, 'eleven': [dict(place=p, id=i, **scorers.player(img, i)) for p, i in scorers.places(img, club)[:11]],
               'draws': len(draws), 'chains': [list(c) for c in chains], 'draw_chain_n_value': draws, 'result_byte': score, 'goals_for': score & 0xF, 'goals_against': score >> 4,
               'image_sha256': info['image_sha256'], 'team_selections': info['team_selections'], 'key_waits': info['key_waits'], 'actions': info['actions'], 'screens': screens, 'delays': delays,
               'goal_lists': goal_lists, 'shootout': t656.SHOOTOUT, 'pitch': t656.PITCH, 'refusals': t656.REFUSALS, 'harness': harness, 'policy': 'first-eligible-remaining-v2',
               'rows': [dict(r, draw=r['draw'] - base) for r in rows], 'range_215D': ranges, 'seconds': got['seconds'], 'resumed_at': got['resumed_at']}
        (out / 'image.1-0').write_bytes(img)
        with gzip.open(out / 'match.json.gz', 'wt') as f:
            json.dump(doc, f)
        print('captured', len(draws), info['image_sha256'], got['seconds'], flush=True)
        return img, info, got

    snapshot.run_week = run_week
    drive = load('t660_drive', ROOT / 'runs/T642/drive.py')
    sys.argv = ['drive.py', '--image', str(image), '--script', str(ROOT / script), '--out', str(out)] + (['--lock-held'] if a.lock_held else []) + (['--draws', str(a.draws)] if a.draws else [])
    drive.main()


if __name__ == '__main__':
    main()
