#!/usr/bin/env python3
"""T699 (F694) part 1: the shipped career's week 2 watched after loading its week-1 image, and in one session.

    python3 runs/T699/run.py load|one [--lock-held]

load: a new oracle from the week-1 image (F160, f3aa2e4f), Watch set on as runs/T478, week 2 with no key.
one:  the shipped save, week 1 then week 2 in the same session (the control; it also gives the three words at the end of week 1).
Every read of DS:D142+2m by the week's pass (01EF:0099, 01EF:021C) and every write of D142/D144/D146 is kept with its draw. Team policy
`first-eligible-remaining-v2`; a snapshot every 15 minutes (runs/T478/snapshot.py). Private output in .cache/oracle/T699; the record is
runs/T699/<mode>-rNNNN.json (decoded values and digests only).
"""
import argparse
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(ROOT / 'runs/T403')]
OUT = ROOT / '.cache/oracle/T699'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
SAVE_SHA = '6ef61bcf78af17a78cbbdc50b68839be169552464b4f2ee9eec5ea9b3740bc36'
WEEK1 = ROOT / '.cache/oracle/6ef61bcf78af17a7/week-01-01.1-0'
WEEK1_SHA = 'f3aa2e4f076891fca47ca686664502a0f69ed79bdd67de0910bf0ed932225e29'
WORDS = {'D142': 0xD142, 'D144': 0xD144, 'D146': 0xD146}
READS = ('01EF:0099', '01EF:021C')
AFTER_WRITES = {'0AB9:B4B4': 'after B4B1', '0AB9:B52A': 'after B42E', '0AB9:EAC7': 'after EAC4', '0AB9:E2C7': 'after E2C4'}


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('load', 'one'))
    ap.add_argument('--lock-held', action='store_true')
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    import snapshot
    import derive
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    mode = a.mode
    raw = SAVE.read_bytes() if mode == 'one' else WEEK1.read_bytes()
    assert sha(raw) == (SAVE_SHA if mode == 'one' else WEEK1_SHA), 'not the start image'
    o = oracle.Oracle(raw, team_policy='first-eligible-remaining-v2')
    g, w = o.g, o.w

    def words():
        return {k: g.rd(at) for k, at in WORDS.items()}
    after_load = words()
    print('words after load', json.dumps(after_load), flush=True)
    cfg.set_watch(o, 1)
    weeks, events = [], []
    now = {'week': 1 if mode == 'one' else 2}
    current = {}                                        # the running week's snapshot meta: its draws_at_start survives a restart
    first = OUT / f'{mode}-first-read.json'

    def note(at, extra=None):
        row = {'week': now['week'], 'at': at, 'draw': w.draws - current['draws_at_start'], **words(), **(extra or {})}
        events.append(row)
        return row

    def reader(at):
        def hook(g_):
            m = g.reg('di') >> 1
            row = note(at, {'m': m, 'address': f'DS:{0xD142 + 2 * m:04X}', 'value': g.rd(0xD142 + 2 * m)})
            if now['week'] == 2 and at == '01EF:021C' and not first.exists():
                first.write_text(json.dumps(row) + '\n')
                print('first market read', json.dumps(row), flush=True)
        return hook
    for at in READS:
        g.code_hook(at, reader(at))
    for at, label in AFTER_WRITES.items():
        g.code_hook(at, lambda g_, label=label: note(label))

    def week(k):
        meta = current
        meta.clear()
        img, info, _ = snapshot.run_week(o, OUT / f'{mode}-week{k}.pkl.gz', {}, {}, extra={'events': events, 'weeks': weeks},
                                         source=f'{sha(raw)}:{mode}:{k}', into=meta)
        named = w.events[meta['start']:]
        chains, draws, marks = {}, [], []
        for e in named:
            if e['kind'] == 'draw':
                draws.append([chains.setdefault(tuple(e['callers'][:6]), len(chains)), e['n']])
            else:
                marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
        doc = {'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks}
        (OUT / f'{mode}-week{k}-draws.json').write_text(json.dumps(doc, separators=(',', ':')) + '\n')
        (OUT / f'{mode}-week{k}.1-0').write_bytes(img)
        out = {'week': k, 'draws': len(draws), 'sequence_sha256': derive.census(doc)['sequence_sha256'], 'image_sha256': info['image_sha256'],
               'team_selections': len(info['team_selections']), 'resumed_at': meta['resumed_at'], 'words_at_end': words()}
        print('week', k, len(draws), info['image_sha256'][:8], json.dumps(out['words_at_end']), flush=True)
        return out

    def land():
        record = {'schema': 'onenil-arch/t699-fresh-load/1', 'mode': mode, 'start_sha256': sha(raw), 'words_after_load': after_load,
                  'weeks': weeks, 'events': events,
                  'harness': {p: sha((ROOT / p).read_bytes()) for p in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py', 'runs/T478/snapshot.py', 'runs/T699/run.py')}}
        n = 1
        while (HERE / f'{mode}-r{n:04d}.json').exists():
            n += 1
        with open(HERE / f'{mode}-r{n:04d}.json', 'x') as handle:
            handle.write(json.dumps(record, separators=(',', ':')) + '\n')
        print('landed', mode, flush=True)

    second = OUT / f'{mode}-week2.pkl.gz'
    if mode == 'one' and not second.exists():
        weeks.append(week(1))
        now['week'] = 2
        start = snapshot.reset(o)                       # before the between-weeks snapshot: it keeps the Week's flags
        between = snapshot.Snapshots(o, second, lambda: {'ranges': {}, 'state': {}, 'extra': {'events': events, 'weeks': weeks}, 'selections': [], 'source': f'{sha(raw)}:{mode}:2',
                                                         'meta': {'start': start, 'first_row': 0, 'draws_at_start': w.draws, 'resumed_at': [], 'seconds': 0}})
        between.write()
        o.g.mu = between.uc
    else:
        now['week'] = 2
    weeks.append(week(2))
    land()


if __name__ == '__main__':
    main()
