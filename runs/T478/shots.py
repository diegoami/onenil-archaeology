#!/usr/bin/env python3
"""T478: who shoots in a watched week. Observe-only code hooks (registers and memory are read, nothing is written; keys, policy and draws are untouched).

    python3 runs/T478/shots.py --prefix-check [--draws 25000]   replay week 1 with the hooks on up to that many draws (takes the capture lock); the draw sequence must equal week-01.json.gz's
    python3 runs/T478/shots.py --record N                       watched-shots-r000N.json from .cache/oracle/T478/week-NN-shots.json.gz (append-only)
    python3 runs/T478/shots.py --check                          derive every watched-shots record again (needs the capture)

The hooked addresses (static/1-0-exe/code/seg_0AB9_09.asm): `54E2` the resolution of a ball at the goal line (the actor is `DS:D09F`), `55EF` the caller that may reach it, `537C` not a goal, `53D7` the goal path,
`54BB` the branch inside 53D7 that takes a goal back, `2CCD` (entry: it can return early with no shot) and `2D4B` (the player is committed to a shot; AL is the goal mark `D1C9`; both T541), `5083` a goal counted (its stack words: x, actor, side). A slot's player is the word +0xE of its scene record `DS:CCEF + 0x19 slot` (F325), a row of `DS:D7BA`; the side is 1 when the
slot is below 12 (`1CD6`), its club the word `DS:D6E4 + 2 side`. `D0AE`/`D0AC`/`D0B0` are the match clock's bytes and words, kept raw.

`215D(rec)` (F260, the shooting range test) is read at its `retf` (21D4, the far pointer argument and AL): it is called often, so it is kept as counts per (side, player): calls, answers of 1, the scene indices and positions p8[6] seen, and the minimum, maximum
and mean of |+0|, |+1| (signed bytes) and +0Bh, +0Dh (raw), for all calls and for the calls answered 1.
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

# every write of DS:D09F in the listings: `mov byte ptr [0xd09f], al`, all in seg_0AB9
ACTOR_WRITES = ('189A', '18C8', '2640', '4759', '4788', '4E7D', '4E98', '4FE3', '57EA', '6E1D', '6F78', '7D99', '7E65', '7EB6', '7EE8', 'DCF8', 'DEEA')


def install(week, ranges=None, state=None):
    """Hook `week` (a match.Week); returns the list the hooks append to. `draw` is the week's draw counter from the Week's start. `ranges` (a dict) collects the 215D counts."""
    # `state` carries the lists over a snapshot (runs/T478/snapshot.py): the rows, the mark being followed and the pending yes row are one object graph
    state = {} if state is None else state
    rows = state.setdefault('rows', [])

    def player(g, slot):
        ident = g.word_at(g.DS * 16 + 0xCCEF + 0x19 * slot + 0xE)
        side = 1 if slot < 12 else 0
        p8 = g.mem(g.far(0xD7BA) + 8 * ident, 8)
        return {'slot': slot, 'side': side, 'club': g.rd(0xD6E4 + 2 * side), 'id': ident, 'p8_5': p8[5], 'p8_6': p8[6], 'p8_7': p8[7]}

    follow = state.setdefault('follow', [])     # the mark row (mark_al 1) whose changes of the actor DS:D09F are being logged, until 54E2, 537C, 53D7, the next 2CCD or 20 changes

    def stop_following(reason):
        if follow:
            follow.pop()['actor_log_end'] = reason

    def actor_written(writer):
        def fn(g):      # before `mov [0xd09f], al`: AL is the new actor, DS:D09F still the old one
            if not follow:
                return
            row, slot = follow[0], g.reg('ax') & 0xFF
            if slot == g.rd(0xD09F, 1):
                return
            who = player(g, slot) if 1 <= slot <= 22 else {'id': None, 'p8_6': None}
            row['actor_log'].append([week.draws - row['draw'], slot, who['id'], who['p8_6'], writer, g.rd(0xD0BB, 1)])   # draws since the mark
            if len(row['actor_log']) >= 20:
                stop_following('20 changes')
        return fn

    def hook(kind):
        def fn(g):
            if kind in ('shot', 'not-goal', 'goal-path'):
                stop_following(kind)
            row = {'kind': kind, 'draw': week.draws, 'd09f': player(g, g.rd(0xD09F, 1)), 'clock': {'D0AC': g.rd(0xD0AC, 1), 'D0AE': g.rd(0xD0AE), 'D0B0': g.rd(0xD0B0)},
                   'flags': {k: g.rd(a, 1) for k, a in (('D0BB', 0xD0BB), ('D1CA', 0xD1CA), ('D1C9', 0xD1C9), ('D0B9', 0xD0B9), ('D6DD', 0xD6DD))}}
            if kind == 'goal':
                row['args'] = {'x': g.stack_word(2), 'actor': g.stack_word(4), 'side': g.stack_word(6)}
                row['scorer'] = player(g, row['args']['actor'] & 0xFF)
            rows.append(row)
        return fn

    pending = state.setdefault('pending', [])    # the yes row whose caller 3EC0 has not yet reached its 3EF9 draw (T545)

    def in_range(g):
        pending.clear()
        caller = f'{g.stack_word(0):04X}'      # the far return address's offset: 3EC0, 42D4, 4CE3, 58E8 or 6042
        at = g.stack_word(6) * 16 + g.stack_word(4)
        rec = g.mem(at, 0x10)
        slot, ident = rec[7], rec[14] | rec[15] << 8
        answer = g.reg('ax') & 0xFF
        row = ranges.setdefault(f'{1 if slot < 12 else 0}:{ident}', {'side': 1 if slot < 12 else 0, 'id': ident, 'slots': [], 'p8_6': [], 'calls': 0, 'yes': 0, 'all': {}, 'when_yes': {}})
        position = g.mem(g.far(0xD7BA) + 8 * ident, 8)[6]
        if slot not in row['slots']:
            row['slots'].append(slot)
        if position not in row['p8_6']:
            row['p8_6'].append(position)
        row['calls'] += 1
        row['yes'] += 1 if answer else 0
        asked = row.setdefault('by_caller', {}).setdefault(caller, {'calls': 0, 'yes': 0})
        asked['calls'] += 1
        asked['yes'] += 1 if answer else 0
        if answer and 10 <= position <= 13:
            rows.append({'kind': '215D-yes', 'draw': week.draws, 'side': row['side'], 'id': ident, 'slot': slot, 'p8_6': position, 'caller': caller,
                         'rec0': rec[0], 'rec1': rec[1], 'CF54': g.rd(0xCF54, 1)})
            if caller == '3EC0':
                pending.append(rows[-1])
        values = {'abs_b0': abs(rec[0] - 256 if rec[0] > 127 else rec[0]), 'abs_b1': abs(rec[1] - 256 if rec[1] > 127 else rec[1]), 'b0B': rec[11], 'b0D': rec[13]}
        for group in ('all', 'when_yes') if answer else ('all',):
            for name, v in values.items():
                m = row[group].setdefault(name, [v, v, 0, 0])   # min, max, sum, count
                m[0], m[1], m[2], m[3] = min(m[0], v), max(m[1], v), m[2] + v, m[3] + 1

    def after_3EF9(g):
        # 3EF9: call 24BC:0D1C with DS:0A81[p8[6]]; AL is its answer. `draws_since` 1: it was the next draw after the yes
        if pending:
            row = pending.pop()
            row['draw_3EF9'] = {'draws_since': week.draws - row['draw'], 'al': g.reg('ax') & 0xFF, 'p_0A81': g.rd(0x0A81 + row['p8_6'], 1)}

    def tick(g):
        # 7A02 is the match tick (F282): one call, one tick, from the match loop (7C3F) and from the pause and shoot-out loops, told apart by the caller.
        # DS:D09F is the actor's scene slot 1..22 (T545). No value of it is known to mean nobody: the state bytes CF53 (the play goes on), CF54 and D0BB are kept in the key.
        slot = g.rd(0xD09F, 1)
        if 1 <= slot <= 22:
            ident = g.word_at(g.DS * 16 + 0xCCEF + 0x19 * slot + 0xE)
            side, position = 1 if slot < 12 else 0, g.mem(g.far(0xD7BA) + 8 * ident, 8)[6]
        else:
            ident, side, position = slot, -1, None
        row = ranges.setdefault(f'{side}:{ident}', {'side': side, 'id': ident, 'slots': [], 'p8_6': [], 'calls': 0, 'yes': 0, 'all': {}, 'when_yes': {}})
        if slot not in row['slots']:
            row['slots'].append(slot)
        if position is not None and position not in row['p8_6']:
            row['p8_6'].append(position)
        row['tick_hook'] = '0AB9:7A02'
        key = f'{g.stack_word(0):04X}:{int(g.rd(0xCF53, 1) != 0)}:{int(g.rd(0xCF54, 1) != 0)}:{g.rd(0xD0BB, 1)}'     # caller:CF53!=0:CF54!=0:D0BB
        counts = row.setdefault('ticks', {})
        counts[key] = counts.get(key, 0) + 1

    def setup(kind):
        # 2CCD (entry, a far routine: its arguments from SP+4) and 2D4B (inside it: from BP+6): the record's far pointer and the shot type (T541)
        def fn(g):
            if kind == 'setup-entry':
                stop_following('next setup')
                off, seg, shot_type = g.stack_word(4), g.stack_word(6), g.stack_word(8)
            else:
                base = g.reg('ss') * 16 + g.reg('bp')
                off, seg, shot_type = g.word_at(base + 6), g.word_at(base + 8), g.word_at(base + 0xA)
            slot = g.mem(seg * 16 + off + 7, 1)[0]
            row = {'kind': kind, 'draw': week.draws, 'shooter': player(g, slot), 'type': shot_type, 'clock': {'D0AC': g.rd(0xD0AC, 1), 'D0AE': g.rd(0xD0AE), 'D0B0': g.rd(0xD0B0)},
                   'flags': {k: g.rd(a, 1) for k, a in (('D0A1', 0xD0A1), ('D0B7', 0xD0B7), ('D0B9', 0xD0B9))}}
            if kind == 'mark':
                row['mark_al'] = g.reg('ax') & 0xFF
                if row['mark_al'] == 1 and ranges is not None:
                    row['actor_log'] = []
                    follow[:] = [row]
            rows.append(row)
        return fn

    def hooked(address, fn):
        # a fault in an observation must lose a row, not the match: it is kept as a 'hook-error' row and printed
        def guarded(g):
            try:
                fn(g)
            except Exception as error:
                print('hook error', address, repr(error), flush=True)
                if sum(r['kind'] == 'hook-error' for r in rows) < 20:
                    rows.append({'kind': 'hook-error', 'draw': week.draws, 'hook': address, 'error': repr(error)[:200]})
        week.g.code_hook(address, guarded)

    hooked('0AB9:2CCD', setup('setup-entry'))
    hooked('0AB9:2D4B', setup('mark'))
    for address, kind in SITES.items():
        hooked(address, hook(kind))
    if ranges is not None:
        hooked('0AB9:21D4', in_range)
        hooked('0AB9:3EFE', after_3EF9)
        hooked('0AB9:7A02', tick)
        for offset in ACTOR_WRITES:
            hooked(f'0AB9:{offset}', actor_written(f'0AB9:{offset}'))
    return rows


def sequence(events):
    return [(tuple(e['callers'][:6]), e['n']) for e in events if e['kind'] == 'draw']


class Enough(Exception):
    pass


def prefix_check(limit, lock_held=False):
    import oracle
    import configuration as cfg
    if not lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    reference = json.load(gzip.open(OUT / 'week-01.json.gz', 'rt'))
    want = [(tuple(reference['chains'][i]), n) for i, n in reference['draw_chain_n']][:limit]
    o = oracle.Oracle((ROOT / '.cache/One-Nil96/SAVE1.1-0').read_bytes(), team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    ranges = {}
    rows = install(o.w, ranges)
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
    club = o.w.g.rd(0xDCBA, 1)
    sides = {side: o.w.g.rd(0xD6E4 + 2 * side) for side in (0, 1)}
    with gzip.open(OUT / 'prefix-shots.json.gz', 'wt') as f:
        json.dump({'limit': limit, 'identical': same, 'club': club, 'clubs_by_side': sides, 'rows': rows, 'range_215D': ranges}, f)
    print('human club', club, 'clubs by side', sides)
    for key, r in sorted(ranges.items(), key=lambda kv: (kv[1]['side'], kv[1]['slots'])):
        stat = lambda group, name: '-' if name not in r[group] else '{0}/{1}/{2:.1f}'.format(r[group][name][0], r[group][name][1], r[group][name][2] / r[group][name][3])
        print(f"side {r['side']} id {r['id']} slots {r['slots']} p8_6 {r['p8_6']} calls {r['calls']} yes {r['yes']} |b0| {stat('all', 'abs_b0')} |b1| {stat('all', 'abs_b1')} b0B {stat('all', 'b0B')} b0D {stat('all', 'b0D')}")
    print(f"prefix {limit}: {len(got)} draws, {'identical' if same else 'DIFFERENT'} to week-01, {len(rows)} hook rows ({sum(r['kind'] == 'shot' for r in rows)} shots, {sum(r['kind'] == 'goal' for r in rows)} goals), {round(time.time() - t)} s")
    for r in rows[:12]:
        print(' ', r['kind'], r['draw'], r.get('d09f') or r.get('shooter'), r.get('clock'))
    return 0 if same else 1


def build(week):
    path = OUT / f'week-{week:02d}-shots.json.gz'
    doc = json.load(gzip.open(path, 'rt'))
    return {'schema': 'watched-shots/1', 'week': week, 'club': doc['club'], 'image_sha256': doc['image_sha256'], 'draws': doc['draws'],
            'range_215D': doc.get('range_215D', {}), 'rows_sha256': hashlib.sha256(json.dumps(doc['rows'], separators=(',', ':')).encode()).hexdigest(), 'rows': doc['rows']}


def record_path(week):
    return HERE / f'watched-shots-r{week:04d}.json'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prefix-check', action='store_true')
    ap.add_argument('--draws', type=int, default=25000)
    ap.add_argument('--record', type=int)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--lock-held', action='store_true', help='the parent (runs/T494/parent.py) holds the capture lock')
    a = ap.parse_args()
    if a.prefix_check:
        return prefix_check(a.draws, a.lock_held)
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
