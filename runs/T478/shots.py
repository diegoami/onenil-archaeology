#!/usr/bin/env python3
"""T478: who shoots in a watched week. Observe-only code hooks (registers and memory are read, nothing is written; keys, policy and draws are untouched).

    python3 runs/T478/shots.py --prefix-check [--draws 25000]   replay week 1 with the hooks on up to that many draws (takes the capture lock); the draw sequence must equal week-01.json.gz's
    python3 runs/T478/shots.py --record N                       watched-shots-r000N.json from .cache/oracle/T478/week-NN-shots.json.gz (append-only)
    python3 runs/T478/shots.py --check                          derive every watched-shots record again (needs the capture)

The hooked addresses (static/1-0-exe/code/seg_0AB9_09.asm): `54E2` the resolution of a ball at the goal line (the actor is `DS:D09F`), `55EF` the caller that may reach it, `537C` not a goal, `53D7` the goal path,
`54BB` the goal path not counted, `5083` a goal counted (its stack words: x, actor, side). A slot's player is the word +0xE of its scene record `DS:CCEF + 0x19 slot` (F325), a row of `DS:D7BA`; the side is 1 when the
slot is below 12 (`1CD6`), its club the word `DS:D6E4 + 2 side`. `D0AE`/`D0AC`/`D0B0` are the match clock's bytes and words, kept raw.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T478'
SITES = {'0AB9:54E2': 'shot', '0AB9:55EF': 'kick55EF', '0AB9:537C': 'not-goal', '0AB9:53D7': 'goal-path', '0AB9:54BB': 'goal-not-counted', '0AB9:5083': 'goal'}


def install(week):
    """Hook `week` (a match.Week); returns the list the hooks append to. `draw` is the week's draw counter from the Week's start."""
    rows = []

    def player(g, slot):
        ident = g.word_at(g.DS * 16 + 0xCCEF + 0x19 * slot + 0xE)
        side = 1 if slot < 12 else 0
        p8 = g.mem(g.far(0xD7BA) + 8 * ident, 8)
        return {'slot': slot, 'side': side, 'club': g.rd(0xD6E4 + 2 * side), 'id': ident, 'p8_5': p8[5], 'p8_6': p8[6], 'p8_7': p8[7]}

    def hook(kind):
        def fn(g):
            row = {'kind': kind, 'draw': week.draws, 'd09f': player(g, g.rd(0xD09F, 1)), 'clock': {'D0AC': g.rd(0xD0AC, 1), 'D0AE': g.rd(0xD0AE), 'D0B0': g.rd(0xD0B0)},
                   'flags': {k: g.rd(a, 1) for k, a in (('D0BB', 0xD0BB), ('D1CA', 0xD1CA), ('D1C9', 0xD1C9), ('D0B9', 0xD0B9), ('D6DD', 0xD6DD))}}
            if kind == 'goal':
                row['args'] = {'x': g.stack_word(2), 'actor': g.stack_word(4), 'side': g.stack_word(6)}
                row['scorer'] = player(g, row['args']['actor'] & 0xFF)
            rows.append(row)
        return fn

    for address, kind in SITES.items():
        week.g.code_hook(address, hook(kind))
    return rows


def sequence(events):
    return [(tuple(e['callers'][:6]), e['n']) for e in events if e['kind'] == 'draw']


class Enough(Exception):
    pass


def prefix_check(limit):
    import oracle
    import configuration as cfg
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    reference = json.load(gzip.open(OUT / 'week-01.json.gz', 'rt'))
    want = [(tuple(reference['chains'][i]), n) for i, n in reference['draw_chain_n']][:limit]
    o = oracle.Oracle((ROOT / '.cache/One-Nil96/SAVE1.1-0').read_bytes(), team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    rows = install(o.w)
    start = len(o.w.events)

    def stop(g):
        if o.w.draws - o.draws_before >= limit:
            raise Enough
    o.w.g.code_hook('24BC:0CFD', stop)
    t = time.time()
    try:
        o.week()
    except Enough:
        pass
    got = sequence(o.w.events[start:])[:limit]
    same = got == want
    print(f"prefix {limit}: {len(got)} draws, {'identical' if same else 'DIFFERENT'} to week-01, {len(rows)} hook rows ({sum(r['kind'] == 'shot' for r in rows)} shots, {sum(r['kind'] == 'goal' for r in rows)} goals), {round(time.time() - t)} s")
    for r in rows[:12]:
        print(' ', r['kind'], r['draw'], r['d09f'], r['clock'])
    return 0 if same else 1


def build(week):
    path = OUT / f'week-{week:02d}-shots.json.gz'
    doc = json.load(gzip.open(path, 'rt'))
    return {'schema': 'watched-shots/1', 'week': week, 'club': doc['club'], 'image_sha256': doc['image_sha256'], 'draws': doc['draws'],
            'rows_sha256': hashlib.sha256(json.dumps(doc['rows'], separators=(',', ':')).encode()).hexdigest(), 'rows': doc['rows']}


def record_path(week):
    return HERE / f'watched-shots-r{week:04d}.json'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prefix-check', action='store_true')
    ap.add_argument('--draws', type=int, default=25000)
    ap.add_argument('--record', type=int)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.prefix_check:
        return prefix_check(a.draws)
    if a.record:
        if record_path(a.record).exists():
            print(f'{record_path(a.record).name} exists: records are never overwritten (rule 13)')
            return 1
        record_path(a.record).write_text(json.dumps(build(a.record), separators=(',', ':')) + '\n')
        print('wrote', record_path(a.record).name)
        return 0
    if a.check:
        for path in sorted(HERE.glob('watched-shots-r*.json')):
            kept = json.loads(path.read_text())
            if hashlib.sha256(json.dumps(kept['rows'], separators=(',', ':')).encode()).hexdigest() != kept['rows_sha256']:
                print(path.name, 'rows digest differs')
                return 1
            if (OUT / f"week-{kept['week']:02d}-shots.json.gz").exists() and json.loads(json.dumps(build(kept['week']))) != kept:
                print(path.name, 'the capture gives another record')
                return 1
        print('ok')
        return 0
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
