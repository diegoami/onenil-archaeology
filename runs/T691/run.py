#!/usr/bin/env python3
"""T691 (F686): week 1 of the shipped save watched with R at declared polls, then week 2 in the same session with no key.

    python3 runs/T691/run.py a|b|c [--lock-held] [--draws N]      N: a smoke run, stopped N draws into week 1

The shipped `SAVE1.1-0`, Watch set on through Game configuration (as runs/T478), the script given by runs/T642/keyscript.py, team policy
`first-eligible-remaining-v2`. A snapshot every 15 minutes (runs/T478/snapshot.py), one between the two weeks; a restarted run goes on from the last.
Private output in .cache/oracle/T691; the record is runs/T691/<name>-rNNNN.json (decoded values and digests only).
"""
import argparse
import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(ROOT / 'runs/T642')]
import keyscript  # noqa: E402

OUT = ROOT / '.cache/oracle/T691'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
SAVE_SHA = '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36'
SCRIPTS = {'a': (3000,), 'b': (3000, 3500), 'c': (42000,)}
STATE = {'D0B8': 0xD0B8, 'D074': 0xD074, 'D075': 0xD075, 'D1CC': 0xD1CC, 'goals_0': 0xD0C4, 'goals_1': 0xD0C5}


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def script(name):
    return [{'at': {'poll': p}, 'key': 'R'} for p in SCRIPTS[name]]


class Enough(Exception):
    pass


def summary(o, img, meta, week_byte, club):
    """The week's decoded values: draws and their digest, the image digest, the result."""
    import oracle
    import scorers
    events = o.w.events[meta['start']:]
    named = [[list(e['callers'][:6]), e['n'], e['value']] for e in events if e['kind'] == 'draw']
    screens, n = [], 0
    for e in events:
        if e['kind'] == 'draw':
            n += 1
        elif e['kind'] == 'screen':
            screens.append([n, e.get('action')])
    byte = scorers.block(img, '[DS:D7CE]')[58 * (club - 1) + week_byte]
    return {'week_before': week_byte, 'week_after': img[oracle.WEEK], 'club': club, 'draws': len(named), 'sequence_sha256': sha(json.dumps(named, separators=(',', ':')).encode()),
            'image_sha256': sha(img), 'result_byte': byte, 'goals_for': byte & 0xF, 'goals_against': byte >> 4, 'screens': screens}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name', choices=sorted(SCRIPTS))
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
    tag = name + ('-smoke' if a.draws or os.environ.get('T691_NOWATCH') else '')
    raw = SAVE.read_bytes()
    assert sha(raw) == SAVE_SHA, 'not the start save'
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    if not os.environ.get('T691_NOWATCH'):         # harness test only: the two-week path without the match
        cfg.set_watch(o, 1)
    g, w = o.g, o.w
    loaded = sha(o.image())
    club = scorers.block(raw, 'DS:DCBA')[0]
    ks = keyscript.KeyScript(script(name))
    mine = {'week': 1, 'at_R': [], 'statistics_drawn': [], 'ticks': [0, 0], 'first_tick': [None, None], 'pending': False, 'base': w.draws, 'weeks': []}

    def state():
        return {**{k: g.rd(at, 1) for k, at in STATE.items()}, 'minutes_left': g.rd(0xD0AE)}

    def draw():
        return w.draws - mine['base']

    def on_poll(g_):                                        # after the script's own hook: an R now queued is this poll's
        if ks._queued(g_) and g_.word_at(g_.DS * 16 + keyscript.QUEUE) == keyscript.CODES['R']:
            mine['at_R'].append({'week': mine['week'], 'poll': ks.s['poll'], 'draw': draw(), 'before': state(), 'after_step': None})
            mine['pending'] = True

    def on_step(g_):
        if mine['pending']:
            mine['at_R'][-1]['after_step'] = state()
            mine['pending'] = False
            (OUT / f'{tag}-at-R.json').write_text(json.dumps(mine['at_R']) + '\n')
            print('R', json.dumps(mine['at_R'][-1]), flush=True)

    def on_statistics(g_):
        mine['statistics_drawn'].append({'week': mine['week'], 'draw': draw(), **state()})

    def on_tick(g_):
        k = mine['week'] - 1
        mine['ticks'][k] += 1
        if mine['first_tick'][k] is None:
            mine['first_tick'][k] = dict(state(), draw=draw())
    ks.install(w)
    ks.draws = draw
    for address, fn in (('0AB9:7916', on_poll), ('0AB9:79EC', on_step), ('1998:045C', on_statistics), ('0AB9:7A02', on_tick)):
        g.code_hook(address, fn)

    def stop(g_):
        if a.draws and draw() >= a.draws:
            raise Enough
    g.code_hook('24BC:0CFD', stop)

    paths = [OUT / f'{tag}-week{k}.pkl.gz' for k in (1, 2)]
    done = OUT / f'{tag}-week1-done.json'

    def extra():
        return {'script': ks.box, 'mine': [mine]}

    def week(k, ex):
        source = f'{SAVE_SHA}:{k}'
        meta = {}
        img, info, _ = snapshot.run_week(o, paths[k - 1], {}, {}, extra=ex, source=source, into=meta)
        return img, info, meta

    in_mine = extra()

    # a restored snapshot replaces the lists' contents, so `mine` and the script's box are read through them
    restore = snapshot.restore

    def restored(o_, path):
        kept = restore(o_, path)
        mine.clear()
        mine.update(kept['extra']['mine'][0])
        kept['extra']['mine'] = [mine]
        return kept
    snapshot.restore = restored
    try:
        if not paths[1].exists():
            img, info, meta = week(1, in_mine)
            first = summary(o, img, meta, raw[oracle.WEEK], club)
            first.update(polls=ks.s['poll'], keys=[ks.s['given'][k] for k in sorted(ks.s['given'], key=int)], unreached=[[i, e] for i, e in ks.unreached()],
                         team_selections=len(info['team_selections']), resumed_at=meta['resumed_at'], state_at_end=state())
            (OUT / f'{tag}-week1.1-0').write_bytes(img)
            done.write_text(json.dumps(first) + '\n')
            print('week 1 draws', first['draws'], 'image', first['image_sha256'][:8], flush=True)
            mine.update(week=2, base=w.draws, weeks=[first])
            ks.script = []                                  # week 2 has no entry
            second_start = snapshot.reset(o)                # before the snapshot: it keeps the Week's flags as they are now
            between = snapshot.Snapshots(o, paths[1], lambda: {'ranges': {}, 'state': {}, 'extra': extra(), 'selections': [], 'source': f'{SAVE_SHA}:2',
                                                               'meta': {'start': second_start, 'first_row': 0, 'draws_at_start': w.draws, 'resumed_at': [], 'seconds': 0}})
            between.write()
            o.g.mu = between.uc
        else:
            ks.script = []
        img, info, meta = week(2, extra())
    except Enough:
        print('smoke stop', draw(), 'ticks', mine['ticks'], 'polls', ks.s['poll'], flush=True)
        return
    second = summary(o, img, meta, mine['weeks'][0]['week_after'], club)
    second.update(polls_of_both_weeks=ks.s['poll'], team_selections=len(info['team_selections']), resumed_at=meta['resumed_at'], state_at_end=state())
    (OUT / f'{tag}-week2.1-0').write_bytes(img)
    record = {'schema': 'onenil-arch/t691-stop-watching/1', 'run': name, 'save_sha256': SAVE_SHA, 'loaded_image_sha256': loaded, 'script_week1': script(name),
              'at_R': mine['at_R'], 'statistics_drawn': mine['statistics_drawn'], 'ticks': mine['ticks'], 'flags_at_first_tick': mine['first_tick'], 'weeks': [mine['weeks'][0], second],
              'harness': {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T642/keyscript.py', 'runs/T478/snapshot.py', 'runs/T691/run.py')}}
    if os.environ.get('T691_NOWATCH'):
        print('harness test: weeks', [w_['draws'] for w_ in record['weeks']], flush=True)
        return
    n = 1
    while (HERE / f'{name}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{name}-r{n:04d}.json', 'x') as handle:
        handle.write(json.dumps(record, separators=(',', ':')) + '\n')
    print('landed', name, flush=True)


if __name__ == '__main__':
    main()
