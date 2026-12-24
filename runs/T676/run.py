#!/usr/bin/env python3
"""T676 (F671): the watched week 1 of the shipped save with the saved marker view at 1, and beside it at 0.

    python3 runs/T676/run.py --both              hold .cache/capture.lock and run the two views side by side
    python3 runs/T676/run.py --view 0|1 [--lock-held] [--draws N]       one of them; N: a short stretch (a smoke run)

The view is the byte `[DS:DCC0] + 0x17`, save offset 146,374. View 1 is the shipped save with that one byte set to 1
(a declared change); view 0 is the shipped save, the run T478 made (`runs/T478/census-r0001.json`), made again here so
that the two draw sequences can be laid side by side. As `runs/T642/drive.py` with an empty script: Watch match on
through the original's configuration, the week to the main menu with the loop's own keys, team policy
`first-eligible-remaining-v2`, a snapshot every 15 minutes (`runs/T478/snapshot.py`) from which a restart goes on.
Private output in `.cache/oracle/T676/view-N/`: every draw (range, value, call chain), the rows, the goal lists, the
view byte at the start, at every write of it and at each entry of `0AB9:86E9`, and the week's image."""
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
sys.path[:0] = [str(ROOT / p) for p in ('runtime/emul', 'runtime/driver', 'tools/data', 'runs/T478', 'runs/T494')]
sys.dont_write_bytecode = True

POLICY = 'first-eligible-remaining-v2'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
OUT = ROOT / '.cache/oracle/T676'
VIEW_AT = 146374
START = {0: '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36',
         1: '91b8936ea7f9d1067a01cc6d6229b5d6cdf864aa514a546016d574ad49ab34f5'}


def sha(data):
    return hashlib.sha256(bytes(data)).hexdigest()


class Stretch(Exception):
    pass


def draws_of(events, first):
    """(the call chains met, one [chain, n, value] a draw) from the week's first event."""
    chains, rows = {}, []
    for e in events[first:]:
        if e['kind'] == 'draw':
            rows.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n'], e['value']])
    return [list(c) for c in chains], rows


def keep(path, data):
    temp = path.with_suffix('.tmp')
    with gzip.open(temp, 'wt') as f:
        json.dump(data, f)
    temp.replace(path)


def run(view, limit):
    import oracle
    import configuration as cfg
    import shots
    import scorers
    import goallist
    import snapshot
    raw = SAVE.read_bytes()
    if view:
        assert raw[VIEW_AT] == 0
        raw = raw[:VIEW_AT] + bytes([view]) + raw[VIEW_AT + 1:]
    assert sha(raw) == START[view], f'the start image is {sha(raw)}'
    out = OUT / (f'view-{view}' if not limit else f'smoke-{view}')
    out.mkdir(parents=True, exist_ok=True)
    files = ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T676/run.py')
    harness = {name: {'commit': subprocess.run(['git', 'log', '-1', '--format=%H', '--', name], cwd=ROOT,
                                               capture_output=True, text=True, check=True).stdout.strip(),
                      'sha256': sha((ROOT / name).read_bytes())} for name in files}
    o = oracle.Oracle(raw, team_policy=POLICY)
    setting = cfg.set_watch(o, 1)
    g = o.w.g
    address = g.far(0xDCC0) + 0x17
    at_start = g.mem(address, 1)[0]
    ranges, state, goal_lists, last_tick, writes, kickoffs = {}, {}, [], [], [], []
    shots.install(o.w, ranges, state)
    club = scorers.block(raw, 'DS:DCBA')[0]
    goal_list = goallist.hooks(o.w, club, goal_lists, last_tick)
    base = {}

    def written(uc, access, at, size, value, data):
        writes.append([o.w.draws - base['draws'], value if size == 1 else (value >> 8 * (address - at)) & 0xFF,
                       g.where(), at - address, size])

    from unicorn import UC_HOOK_MEM_WRITE
    g.mu.hook_add(UC_HOOK_MEM_WRITE, written, None, address - 1, address)

    def kickoff(g):
        kickoffs.append([o.w.draws - base['draws'], g.mem(address, 1)[0]])

    g.code_hook('0AB9:86E9', kickoff)
    if limit:
        def stop(g):
            if o.w.draws - base['draws'] >= limit:
                raise Stretch
        g.code_hook('24BC:0CFD', stop)
    meta = {}
    base['draws'] = o.w.draws

    def progress():
        chains, rows = draws_of(o.w.events, meta['start'])
        keep(out / 'progress.json.gz', {'chains': chains, 'draws': rows, 'view_writes': writes, 'kickoffs': kickoffs})
        print(time.strftime('%H:%M:%S'), 'view', view, 'draws', len(rows), flush=True)

    try:
        img, info, _ = snapshot.run_week(o, out / 'snapshot.pkl.gz', ranges, state,
                                         extra={'goal_lists': goal_lists, 'last_tick': last_tick, 'writes': writes,
                                                'kickoffs': kickoffs}, source=sha(raw), after=progress, into=meta)
    except Stretch:
        chains, rows = draws_of(o.w.events, meta['start'])
        print('smoke ok: view', view, 'draws', len(rows), 'byte', at_start, '->', g.mem(address, 1)[0], 'writes', writes,
              'kickoffs', kickoffs, 'shot rows', len(state.get('rows', [])), flush=True)
        (out / 'snapshot.pkl.gz').unlink(missing_ok=True)
        return
    goal_lists.extend(last_tick)
    goal_list(o.w.g, 'week-end')
    chains, rows = draws_of(o.w.events, meta['start'])
    screens = [e for e in o.w.events[meta['start']:] if e['kind'] == 'screen']
    keep(out / 'match.json.gz', {
        'view': view, 'start_image_sha256': sha(raw), 'setting': {k: setting[k] for k in ('setting', 'want', 'before')},
        'view_at_start': at_start, 'view_writes': writes, 'kickoffs': kickoffs, 'view_at_end': g.mem(address, 1)[0],
        'view_in_image': img[VIEW_AT], 'image_sha256': sha(img), 'week': info['week'], 'result': info['result'],
        'team_selections': len(info['team_selections']), 'key_waits': info['key_waits'], 'actions': info['actions'],
        'screens': [e.get('digest') for e in screens], 'chains': chains, 'draws': rows,
        'rows': [dict(r, draw=r['draw'] - meta['draws_at_start']) for r in state.get('rows', [])],
        'goal_lists': goal_lists, 'harness': harness, 'seconds': meta['seconds'], 'resumed_at': meta['resumed_at']})
    (out / 'image.1-0').write_bytes(img)
    print('done view', view, 'draws', len(rows), 'image', sha(img)[:8], 'seconds', meta['seconds'], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--both', action='store_true')
    ap.add_argument('--view', type=int, choices=(0, 1))
    ap.add_argument('--draws', type=int)
    ap.add_argument('--lock-held', action='store_true')
    a = ap.parse_args()
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    if a.both:
        OUT.mkdir(parents=True, exist_ok=True)
        children = [subprocess.Popen([sys.executable, '-B', __file__, '--view', str(v), '--lock-held']
                                     + (['--draws', str(a.draws)] if a.draws else []),
                                     stdout=open(OUT / f'view-{v}.log', 'a'), stderr=subprocess.STDOUT) for v in (1, 0)]
        return max(child.wait() for child in children)
    run(a.view, a.draws)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
