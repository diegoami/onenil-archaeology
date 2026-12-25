#!/usr/bin/env python3
"""T680 (F675) part 1: the watched week 1 of the shipped save with the saved marker view at 2 (direction arrows), a
whole match, to lay beside T676's week at view 0.

    python3 runs/T680/view.py [--draws N]     hold .cache/capture.lock and run it; N: a short stretch (a smoke run)

As `runs/T676/run.py`: the one declared byte `[DS:DCC0] + 0x17` (save offset 146,374) 0 to 2, Watch match on through
the original's configuration, the loop's own keys, team policy `first-eligible-remaining-v2`, a snapshot every 15
minutes. Private output in `.cache/oracle/T680/view-2/`."""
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
OUT = ROOT / '.cache/oracle/T680'
VIEW_AT = 146374
START = {2: '04c2cadd1c6252fd654c3aeb34b2f610086bd874005300b340497542484dde27'}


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
    files = ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T680/view.py')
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
    ap.add_argument('--draws', type=int)
    a = ap.parse_args()
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    run(2, a.draws)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
