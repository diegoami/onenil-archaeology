#!/usr/bin/env python3
"""T690 (F685): watched weeks after and around stop watching.

    python3 runs/T690/run.py NAME [--lock-held] [--draws N]     NAME: after-first after-second twice-first twice-second; N: stop N draws on (a smoke run)

after-*: one whole week from the week-end image of T677's R run, loaded afresh, Watch as the image has it, match.py's own keys only. twice-*: T661's week 8 from
its kept snapshot, T661's script (runs/T642/keyscript.py) with two R entries added. A snapshot is taken every 15 minutes (runs/T478/snapshot.py) and a restarted
run goes on from it. Private output in .cache/oracle/T690.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(ROOT / 'runs/T642')]
import keyscript  # noqa: E402

OUT = ROOT / '.cache/oracle/T690'
AFTER = {'after-first': ('r-first-run', 'f89290272d4a743c'), 'after-second': ('r-second-run', 'e8f56b7756428d7c')}
TWICE = {'twice-first': ('keep-swap', (20307, 20320)), 'twice-second': ('keep-half', (60783, 60784))}
SCRIPT = 'runs/T661/after-goal-sub-view-script.json'
STATE = {'D074': 0xD074, 'D075': 0xD075, 'D1CC': 0xD1CC, 'D0B8': 0xD0B8, 'goals_0': 0xD0C4, 'goals_1': 0xD0C5}


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


class Enough(Exception):
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name', choices=sorted(AFTER) + sorted(TWICE))
    ap.add_argument('--lock-held', action='store_true')
    ap.add_argument('--draws', type=int)
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    import scorers
    import snapshot
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    name = a.name
    if name in AFTER:
        stem, begins = AFTER[name]
        raw = (ROOT / '.cache/oracle/T677' / f'{stem}.1-0').read_bytes()
        assert sha(raw).startswith(begins), 'not the image named'
    else:
        (image,) = (ROOT / '.cache/oracle/T619/images').glob('week-07-*.1-0')
        raw = image.read_bytes()
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    if name in TWICE:
        cfg.set_watch(o, 1)
    g, w = o.g, o.w
    script = json.loads((ROOT / SCRIPT).read_text()) if name in TWICE else []
    if name in TWICE:
        script += [{'at': {'poll': p}, 'key': 'R'} for p in TWICE[name][1]]
    ks = keyscript.KeyScript(script)
    mine = {'at_keys': [], 'acted': [], 'flags_at_start': None, 'ticks': 0, 'pending': False}

    def state():
        return {k: g.rd(at, 1) for k, at in STATE.items()}

    def draw():
        return w.draws - meta['draws_at_start']

    def on_poll(g_):                                        # after the script's own hook: an R now queued is this poll's
        if ks._queued(g_) and g_.word_at(g_.DS * 16 + keyscript.QUEUE) == keyscript.CODES['R']:
            mine['at_keys'].append({'poll': ks.s['poll'], 'draw': draw(), 'before': state(), 'after_step': None})
            mine['pending'] = True

    def on_step(g_):
        if mine['pending']:
            mine['at_keys'][-1]['after_step'] = state()
            mine['pending'] = False

    def on_statistics(g_):
        mine['acted'].append([draw(), state()])

    def on_tick(g_):
        mine['ticks'] += 1
        if mine['flags_at_start'] is None:
            mine['flags_at_start'] = dict(state(), draw=draw())
    ks.install(w)
    for address, fn in (('0AB9:7916', on_poll), ('0AB9:79EC', on_step), ('1998:045C', on_statistics), ('0AB9:7A02', on_tick)):
        g.code_hook(address, fn)

    def stop(g_):
        if a.draws and draw() - began >= a.draws:
            raise Enough
    g.code_hook('24BC:0CFD', stop)

    own = OUT / f'{name}{"-smoke" if a.draws else ""}.pkl.gz'
    source, resumed = sha(raw), []
    path = own if own.exists() else (ROOT / '.cache/oracle/T661/run' / f'{TWICE[name][0]}.pkl.gz' if name in TWICE else None)
    if path:
        kept = snapshot.restore(o, path)
        assert kept['source'] == source, 'a snapshot of another start'
        meta, selections = kept['meta'], kept['selections']
        ks.box[:] = kept['extra']['script']
        if path == own:
            mine.update(kept['mine'])
            resumed = kept['resumed'] + [w.draws - meta['draws_at_start']]
        head_snapshot = None if path == own else sha(path.read_bytes())
        if path == own:
            head_snapshot = kept['from_snapshot']
    else:
        meta, selections, head_snapshot = {'start': snapshot.reset(o), 'draws_at_start': w.draws}, [], None
    ks.draws = draw
    began = draw()
    taken = snapshot.Snapshots(o, own, lambda: {'meta': meta, 'selections': selections, 'extra': {'script': ks.box}, 'mine': mine, 'resumed': resumed, 'from_snapshot': head_snapshot, 'source': source})
    stopped, info = None, None
    try:
        img, info = snapshot.play_on(o, selections, meta['start'])
    except Enough:
        img, stopped = o.image(), 'limit'
    finally:
        o.g.mu = taken.uc
    week = raw[oracle.WEEK]
    club = scorers.block(raw, 'DS:DCBA')[0]
    result_byte = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week]
    events = w.events[meta['start']:]
    chains, seq, screens = {}, [], []
    for e in events:
        if e['kind'] == 'draw':
            seq.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n'], e['value']])
        elif e['kind'] == 'screen':
            screens.append([len(seq), e.get('action')])
    named = [[list(chain) for chain in chains][c] + [n, v] for c, n, v in seq]
    rows = [ks.s['given'][k] for k in sorted(ks.s['given'], key=int)]
    doc = {'task': 'T690', 'name': name, 'start_image_sha256': source, 'from_snapshot_sha256': head_snapshot, 'week_before': week, 'week_after': img[oracle.WEEK], 'club': club, 'stopped': stopped,
           'script': script, 'keys': rows, 'unreached': [[i, e] for i, e in ks.unreached()], 'polls': ks.s['poll'], 'ticks_hooked': mine['ticks'], 'flags_at_first_tick': mine['flags_at_start'],
           'at_R': mine['at_keys'], 'statistics_drawn': mine['acted'], 'state_at_end': state(), 'draws': len(seq), 'sequence_sha256': sha(json.dumps(named, separators=(',', ':')).encode()),
           'image_sha256': sha(img), 'result_byte': result_byte, 'goals_for': result_byte & 0xF, 'goals_against': result_byte >> 4, 'screens': screens, 'team_selections': selections, 'resumed_at': resumed}
    stem = name + ('-smoke' if a.draws else '')
    (OUT / f'{stem}.1-0').write_bytes(img)
    with gzip.open(OUT / f'{stem}-draws.json.gz', 'wt') as f:
        json.dump(named, f)
    (OUT / f'{stem}.json').write_text(json.dumps(doc) + '\n')
    own.unlink(missing_ok=True)
    print(stem, 'draws', len(seq), 'image', doc['image_sha256'][:8], 'R', len(mine['at_keys']), 'stopped', stopped, flush=True)


if __name__ == '__main__':
    main()
