#!/usr/bin/env python3
"""T527: seven routines holding draw sites of the season end, a transfer offer and the player record search: `01EF:24E4`, `25FD`, `2B18`, `06E8:3123`, `35FB`, `1B55:54A6`, `5B7E`, run as machine code against plain models (F522)."""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't527_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


LIB = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'draws-r0001.json'
ORACLE = LIB
COUNT = 120
SEED = 1
ROUTINES = ['01EF:24E4', '01EF:25FD', '01EF:2B18', '06E8:3123', '06E8:35FB', '1B55:54A6', '1B55:5B7E']


# ---- the listing -----------------------------------------------------------------------------------------------------------------------------------------------------

def routine_lines(routine):
    seg = routine.split(':')[0]
    for path in sorted(CODE.glob(f'seg_{seg}_*.asm')):
        lines = path.read_text().splitlines()
        heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
        for k, i in enumerate(heads):
            if re.match(rf'; ---- routine {routine}\b', lines[i]):
                end = heads[k + 1] if k + 1 < len(heads) else len(lines)
                return path.name, [line for line in lines[i + 1:end] if line.strip()]
    return None, None


def pins_now():
    out = {}
    for r in ROUTINES:
        name, body = routine_lines(r)
        out[r] = [len(body), hashlib.sha256('\n'.join(body).encode()).hexdigest()]
    return out


# ---- the cases ------------------------------------------------------------------------------------------------------------------------------------------------------

W16 = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
BLANK = bytes(0x10000)


def rbytes(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def put16(buf, off, v):
    buf[off:off + 2] = W16(v)


def scripted_rand(seed):
    def make():
        rng = random.Random(seed)

        def answer(words):
            return {'ax': 1 + rng.randrange(max(1, words[0]))}
        return answer
    return make


def constant(make):
    return make


def perm_list(rng):
    order = list(range(1, 177))
    rng.shuffle(order)
    return order


def base(routine, rng, **kw):
    case = {'routine': routine, 'args': [], 'near': True, 'frame': {}, 'mem': {}, 'ds': {}, 'script': {}, 'fill': rng.choice([0, 0, 1])}
    case.update(kw)
    return case


def clubs_region(rng, country=None):
    clubs = bytearray(rbytes(rng, 0x10000))          # past the 176 records too, so that a 177th is not zeros
    return clubs


def ages_case(rng):
    clubs = clubs_region(rng)
    for k in range(1, 177):
        put16(clubs, MODEL.club(k) + 0x30, 0 if rng.random() < 0.3 else rng.randrange(1, 1001))
    staff = bytearray(rbytes(rng, 0x1000)) + bytearray(0x10000 - 0x1000)
    order = perm_list(rng)
    seed = rng.randrange(1 << 30)

    def clamp_make():
        r = random.Random(seed + 1)
        return lambda words: {'ax': r.randrange(256) | r.randrange(256) << 8}
    return base('01EF:24E4', rng, mem={'clubs': bytes(clubs), 'staff': bytes(staff)}, ds={0xD7D6: bytes(order)}, script={'rand': scripted_rand(seed), 'clamp': clamp_make},
                model=lambda w, M: M.ages(w))


def scores_case(rng):
    clubs = clubs_region(rng)
    for k in range(1, 177):
        clubs[MODEL.club(k) + 0x34] = rng.choice([0, 0, 100, 0xF0, 0xFF, rng.randrange(256)])
    country = bytearray(rng.randrange(1, 40) for _ in range(176)) + bytearray(0x10000 - 176)
    home = {c for c in range(1, 177) if rng.random() < 0.3}
    order = perm_list(rng)
    seed = rng.randrange(1 << 30)

    def weight_make():
        r = random.Random(seed + 2)
        return lambda words: {'ax': r.choice([r.randrange(0, 200), 0xFF00 | r.randrange(256)])}

    def home_make():
        return lambda words: {'ax': 0x100 | 1 if words[0] in home else 0x100}
    return base('01EF:25FD', rng, mem={'clubs': bytes(clubs), 'country': bytes(country)}, ds={0xD7D6: bytes(order)}, script={'rand': scripted_rand(seed), 'weight': weight_make, 'home': home_make},
                model=lambda w, M: M.scores(w))


def entries_case(rng):
    clubs = clubs_region(rng)
    # the routine's frame holds 20 rows of 128 for the other countries (a 21st club of one country would write past them) and 100 places for the home clubs (the 101st would share a byte with the first row)
    home_country = rng.randrange(1, 4)
    n_home = rng.choice([1, 20, 60, 96, 100])
    others = [g for g in range(1, 41) if g != home_country]
    slots = [g for g in others for _ in range(rng.choice([20, 20, 5]))]
    rng.shuffle(slots)
    slots = slots[:176 - n_home]
    picks = [home_country] * n_home + slots
    rng.shuffle(picks)
    country = bytearray(picks) + bytearray(0x10000 - 176)
    home = {k for k in range(1, 177) if country[k - 1] == home_country}
    seed = rng.randrange(1 << 30)

    def home_make():
        return lambda words: {'ax': 1 if words[0] in home else 0}
    return base('01EF:2B18', rng, mem={'clubs': bytes(clubs), 'country': bytes(country)}, script={'rand': scripted_rand(seed), 'home': home_make}, model=lambda w, M: M.place_entries(w))


def player_regions(rng):
    p8 = bytearray(rbytes(rng, 0x10000))
    p15 = bytearray(rbytes(rng, 0x10000))
    return p8, p15


def squad_case(rng):
    p8, p15 = player_regions(rng)
    clubs = clubs_region(rng)
    ids = [0 if rng.random() < 0.2 else rng.randrange(1, 3920) for _ in range(20)]
    for p in ids:
        if p:
            limit = rng.randrange(20, 36)
            p8[p * 8] = rng.randrange(1, 177)
            p8[p * 8 + 1] = rng.choice([limit + 4, limit + 5, limit + 6, limit + 7, rng.randrange(16, 45), 17, 18, 0xFF])
            p8[p * 8 + 2] = limit
            p15[p * 15 + 13] = rng.choice([0, 1, 2])
    list_off, list_seg, parent = 0x100, 0x3900, 0x7000
    flag = rng.choice([0, 1])
    listing = bytearray(0x200)
    for k, p in enumerate(ids):
        put16(listing, 0x100 + 2 * k - 0x100, p)
    seed = rng.randrange(1 << 30)
    frame = {parent - 3: bytes([flag])}
    return base('06E8:3123', rng, args=[list_seg, list_off, parent], frame=frame, mem={'p8': bytes(p8), 'p15': bytes(p15), 'clubs': bytes(clubs)}, extra={list_seg * 16 + list_off: bytes(listing[:40])},
                script={'rand': scripted_rand(seed)}, model=lambda w, M: M.season_squad(w, list_seg, list_off, flag, ids))


def offer_case(rng):
    p8, p15 = player_regions(rng)
    player = rng.randrange(1, 3920)
    flag = rng.choice([0, 0, 1])
    parent = 0x7000
    value = rng.choice([rng.randrange(0, 1 << 20), rng.randrange(0, 1 << 32), 0, 10, 0x7FFFFFFF, 0x80000001])
    mark = rng.randrange(0x10000)
    seg, off, colour = 0x3900, 0x40, rng.randrange(256) | rng.randrange(256) << 8
    seed = rng.randrange(1 << 30)
    frame = {parent + 6: W16(player), parent - 2: bytes([flag]), parent - 8: bytes(4)}

    def value_make():
        return lambda words: {'ax': value & 0xFFFF, 'dx': value >> 16}

    def mark_make():
        return lambda words: {'ax': mark}
    return base('06E8:35FB', rng, args=[seg, off, colour, parent], frame=frame, mem={'p8': bytes(p8)}, script={'rand': scripted_rand(seed), 'value': value_make, 'mark': mark_make},
                model=lambda w, M: M.offer(w, player, flag, colour & 0xFF, seg, off, parent), parent=parent)


def rest_case(rng):
    p8, p15 = player_regions(rng)
    p = rng.randrange(0, 3920)
    limit = rng.randrange(0, 256)
    p8[p * 8 + 2] = limit
    p8[p * 8 + 1] = (limit + rng.choice([3, 4, 5, 6, rng.randrange(256)])) & 0xFF
    seed = rng.randrange(1 << 30)
    return base('1B55:54A6', rng, args=[p], near=False, mem={'p8': bytes(p8), 'p15': bytes(p15)}, script={'rand': scripted_rand(seed)}, model=lambda w, M: M.rest(w, p))


def free_slot_case(rng):
    p8 = bytearray(0x10000)
    clubs = clubs_region(rng)
    c = rng.randrange(1, 177)
    ids = [rng.choice([rng.randrange(1, 197), rng.randrange(1, 197), 0]) for _ in range(3)]
    for i, v in enumerate(ids):
        clubs[MODEL.club(c) + 0x3B + i] = v
    for i in range(8192):
        p8[i * 8] = rng.choice([1, 1, 2, 5]) if rng.random() < 0.995 else 0
    mode = rng.random()
    for v in ids:
        block = (v - 1) * 20 & 0xFFFF
        for j in range(1, 21):
            p8[(block + j) * 8 & 0xFFFF] = 1
        if mode < 0.55 and rng.random() < 0.6:
            p8[(block + rng.randrange(1, 21)) * 8 & 0xFFFF] = 0
    seed = rng.randrange(1 << 30)
    return base('1B55:5B7E', rng, args=[c], mem={'p8': bytes(p8), 'clubs': bytes(clubs)}, script={'rand': scripted_rand(seed)}, model=lambda w, M: M.free_slot(w, c))


KINDS = {'ages': ages_case, 'scores': scores_case, 'entries': entries_case, 'squad': squad_case, 'offer': offer_case, 'rest': rest_case, 'free_slot': free_slot_case}


def cases_of(kind, count, seed=0):
    return [KINDS[kind](random.Random(seed * 100003 + n)) for n in range(count)]


def fresh_script(case):
    return {k: v() for k, v in case['script'].items()}


def run_machine(case):
    seg, off = (int(x, 16) for x in case['routine'].split(':'))
    regions = dict(case['mem'])
    out = LIB.call(drop_of(case['routine']), seg=seg, off=off, near=case['near'], args=case['args'], frame=case['frame'], mem=regions, ds=case['ds'], script=fresh_script(case), fill=case['fill'], extra=case.get('extra'))
    return out


def drop_of(routine):
    """the stubs left out: the routine being run is not stubbed"""
    return {'1B55:54A6': ('reset',)}.get(routine, ())


def initial_ds(case):
    ds = bytearray(LIB.data())
    ds[0xA52A] = 2
    for name, (ptr, seg) in LIB.REGIONS.items():
        ds[ptr:ptr + 4] = W16(0) + W16(seg)
    for a, raw in case['ds'].items():
        ds[a:a + len(raw)] = raw
    return ds


def run_model(case, model=MODEL):
    mem = {name: bytearray(case['mem'].get(name, BLANK)) for name in LIB.REGIONS}
    w = model.World(initial_ds(case), mem, fresh_script(case))
    return w, case['model'](w, model)


def compare(label, out, case, model=MODEL):
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        w, result = run_model(case, model)
    except Exception as e:
        return [f'{label}: the model failed: {e!r}']
    problems = []
    got = list(out['events'])
    mine = w.events
    if len(got) != len(mine):
        problems.append(f'{label}: {len(got)} events, the model says {len(mine)}')
    for k, (a, b) in enumerate(zip(got, mine)):
        if a[0] == 'message':
            a = (a[0], (a[1][0], a[1][1], a[1][2] & 0xFF, a[1][3]))
        if a != b:
            problems.append(f'{label}: event {k} is {a}, the model says {b}')
            break
    if case['routine'] == '06E8:35FB' and not problems:
        value, mark = result
        stored = int.from_bytes(out['ss'][case['parent'] - 8:case['parent'] - 4], 'little')
        sent = [e for e in out['events'] if e[0] == 'message'][0][1][6]
        if (stored, sent) != (value, mark):
            problems.append(f'{label}: the value and mark are {(stored, sent)}, the model says {(value, mark)}')
    if case['routine'] == '1B55:5B7E' and out['ax'] != result:
        problems.append(f'{label}: AX is {out["ax"]:04X}, the model says {result:04X}')
    for name in LIB.REGIONS:
        if out[name] != bytes(w.mem[name]):
            a = next(i for i in range(0x10000) if out[name][i] != w.mem[name][i])
            problems.append(f'{label}: {name} byte {a:04X} is {out[name][a]:02x}, the model says {w.mem[name][a]:02x}')
    if out['ds'] != bytes(w.ds):
        a = next(i for i in range(0x10000) if out['ds'][i] != w.ds[i])
        problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {w.ds[a]:02x}')
    return problems


_OUT = {}


def all_problems(model=MODEL, cases=None, kinds=None, count=COUNT, seed=SEED, first=False):
    problems = []
    for kind in (kinds or KINDS):
        for n, case in enumerate(cases_of(kind, count, seed)):
            key = (kind, n, count, seed)
            if key not in _OUT:
                _OUT[key] = run_machine(case)
            problems += compare(f'{kind} case {n}', _OUT[key], case, model)
            if first and problems:
                return problems
    return problems


# ---- the instructions the findings cite, the call sites ---------------------------------------------------------------------------------------------------------------

OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')
HEAD = re.compile(r'^; ---- routine (\w+:\w+)\b')


def cited_now():
    out = []
    for r in ROUTINES:
        name, body = routine_lines(r)
        for line in body:
            m = OPERAND.match(line)
            if m:
                out.append([f'{r}:{m.group(1)}', m.group(2).strip()])
    return out


def call_sites():
    """{routine: ['file ADDR in seg:routine', ...]}: the direct calls to each routine in the whole listing (far calls by `call far SEG:ADDR`, near ones in the segment's own files by `call 0xADDR`, the offset taken modulo 64K)"""
    sites = {r: [] for r in ROUTINES}
    for path in sorted(CODE.glob('seg_*.asm')):
        here = None
        for line in path.read_text().splitlines():
            h = HEAD.match(line)
            if h:
                here = h.group(1)
                continue
            m = OPERAND.match(line)
            if not m:
                continue
            for r in ROUTINES:
                seg, off = r.split(':')
                near = re.fullmatch(r'call 0x([0-9a-f]+)', m.group(2).strip())
                if re.search(rf'\bcall far {r}\b', m.group(2)) or (near and path.name.startswith(f'seg_{seg}_') and int(near.group(1), 16) & 0xFFFF == int(off, 16)):
                    sites[r].append(f'{path.name} {m.group(1)} in {here}')
    return sites


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    problems = []
    now = pins_now()
    for r, v in record['pins'].items():
        if now.get(r) != v:
            problems.append(f'{r} changed in the listing')
    if cited_now() != record['cited']:
        problems.append('a cited instruction changed')
    sites = call_sites()
    if sites != record['call_sites']:
        problems.append('the call sites changed: ' + ', '.join(r for r in ROUTINES if sites[r] != record['call_sites'].get(r)))
    return problems


def probe_problems(model=MODEL, cases=None):
    """the mutation probe's comparison: 30 cases a kind (the check's own 120 are too slow for one run per mutant)"""
    return all_problems(model, count=30, first=True)


# ---- the named claims ------------------------------------------------------------------------------------------------------------------------------------------------

def claim_problems(model=MODEL):
    problems = []

    def need(ok, text):
        if not ok:
            problems.append(text)

    def run(case, label):
        out = run_machine(case)
        problems.extend(compare(label, out, case, model))
        return out

    def fixed(answers):
        def make():
            q = list(answers)
            return lambda words: {'ax': q.pop(0)}
        return make
    # 54A6: 25 only when the age is more than the limit plus 4
    for age, n in ((24, 32), (25, 25)):
        p8 = bytearray(0x10000)
        p8[5 * 8 + 1], p8[5 * 8 + 2] = age, 20
        out = run(base('1B55:54A6', random.Random(1), args=[5], near=False, mem={'p8': bytes(p8)}, script={'rand': fixed([7])}, model=lambda w, M: M.rest(w, 5)), f'rest {age}')
        need(out['events'] == [('rand', (n,))] and out['p15'][5 * 15 + 7:5 * 15 + 9] == bytes([7, 7]), f'54A6 of age {age} and limit 20 does not draw random({n})')
    # 24E4: one club with a staff member of value 10 at its byte +2, the club's +0x33 zero, draws 1 and 32: (10*3 + 3 + 0xB1) / 4 + 32 - 1 = 83
    clubs = bytearray(0x10000)
    put16(clubs, MODEL.club(3) + 0x30, 9)
    staff = bytearray(0x10000)
    staff[9 * 4 + 2] = 10
    out = run(base('01EF:24E4', random.Random(1), mem={'clubs': bytes(clubs), 'staff': bytes(staff)}, script={'rand': fixed([1, 32]), 'clamp': fixed([0x42])}, model=lambda w, M: M.ages(w)), 'ages')
    need(out['staff'][9 * 4 + 2] == 0x42 and [e for e in out['events'] if e[0] == 'clamp'] == [('clamp', (83, 0, 1, 0))], '24E4 does not clamp 83 into the staff byte')
    # 25FD: the club byte +0x34 saturates at 255 and is cleared at the end
    case = scores_case(random.Random(7))
    out = run(case, 'scores')
    need(all(out['clubs'][MODEL.club(k) + 0x34] == 0 for k in range(1, 177)), '25FD does not clear the byte +0x34 of every club')
    # 3123: a slot of 0 draws nothing
    case = squad_case(random.Random(3))
    out = run(case, 'squad')
    need([e[0] for e in out['events']].count('rand') == sum(1 for e in out['events'] if e[0] == 'reset'), '3123 does not draw random(32) once per filled slot')
    # 35FB: with no contract flag the value is value * DS:[0379 + n] / 10
    data = LIB.data()
    p8 = bytearray(0x10000)
    frame = {0x7000 + 6: W16(5), 0x7000 - 2: bytes([0]), 0x7000 - 8: bytes(4)}
    out = run(base('06E8:35FB', random.Random(1), args=[0x3900, 0x40, 0, 0x7000], frame=frame, mem={'p8': bytes(p8)},
                   script={'rand': fixed([2]), 'value': lambda: (lambda words: {'ax': 1000, 'dx': 0}), 'mark': fixed([1])}, model=lambda w, M: M.offer(w, 5, 0, 0, 0x3900, 0x40, 0x7000), parent=0x7000), 'offer')
    need(int.from_bytes(out['ss'][0x6FF8:0x6FFC], 'little') == 1000 * data[0x379 + 2] // 10, '35FB does not take the value times DS:[0379 + n] over 10')
    # 5B7E: the first empty record of the second block when the first is full
    p8 = bytearray([1]) * 0x10000
    clubs = bytearray(0x10000)
    clubs[MODEL.club(3) + 0x3B], clubs[MODEL.club(3) + 0x3C], clubs[MODEL.club(3) + 0x3D] = 1, 2, 3
    p8[25 * 8] = 0
    out = run(base('1B55:5B7E', random.Random(1), args=[3], mem={'p8': bytes(p8), 'clubs': bytes(clubs)}, model=lambda w, M: M.free_slot(w, 3)), 'free slot')
    need(out['ax'] == 25 and not out['events'], '5B7E does not find the free record 25 of the second block')
    p8 = bytearray([1]) * 0x10000
    p8[61 * 8] = 0
    p8[3521 * 8] = 0                  # past the last record of the search: never reached
    out = run(base('1B55:5B7E', random.Random(1), args=[3], mem={'p8': bytes(p8), 'clubs': bytes(clubs)}, script={'rand': fixed([3520])}, model=lambda w, M: M.free_slot(w, 3)), 'free slot search')
    need(out['ax'] == 61 and out['events'] == [('rand', (3520,))], '5B7E does not search upwards from random(3520) - 1, wrapping past 3520 to 1')
    p8 = bytearray([1]) * 0x10000
    p8[3518 * 8] = 0                  # below the search's start (random(3520) - 1 = 3519)
    p8[3520 * 8] = 0
    out = run(base('1B55:5B7E', random.Random(1), args=[3], mem={'p8': bytes(p8), 'clubs': bytes(clubs)}, script={'rand': fixed([3520])}, model=lambda w, M: M.free_slot(w, 3)), 'free slot at 3520')
    need(out['ax'] == 3520, '5B7E does not take the free record 3520 itself')
    ids = bytearray(0x10000)
    ids[MODEL.club(3) + 0x3B], ids[MODEL.club(3) + 0x3C], ids[MODEL.club(3) + 0x3D] = 2, 3, 4
    p8 = bytearray([1]) * 0x10000
    p8[1 * 8] = 0                     # outside the club's blocks (21 .. 80)
    out = run(base('1B55:5B7E', random.Random(1), args=[3], mem={'p8': bytes(p8), 'clubs': bytes(ids)}, script={'rand': fixed([3520])}, model=lambda w, M: M.free_slot(w, 3)), 'free slot wraps to 1')
    need(out['ax'] == 1, '5B7E does not wrap from 3520 to 1')
    p8 = bytearray([1]) * 0x10000
    p8[1 * 8] = 0                     # the first record of the first block
    out = run(base('1B55:5B7E', random.Random(1), args=[3], mem={'p8': bytes(p8), 'clubs': bytes(clubs)}, model=lambda w, M: M.free_slot(w, 3)), 'free slot first')
    need(out['ax'] == 1 and not out['events'], '5B7E does not take the first record of the first block')
    # 3123: a human club's player aged 17 is left alone, one aged 18 with the byte +13 = 1 is kept (30CB)
    for age, names in ((17, []), (18, ['keep'])):
        p8, p15 = bytearray(0x10000), bytearray(0x10000)
        p8[7 * 8], p8[7 * 8 + 1], p8[7 * 8 + 2] = 4, age - 1, 30
        p15[7 * 15 + 13] = 1
        listing = bytearray(40)
        put16(listing, 0, 7)
        case = base('06E8:3123', random.Random(1), args=[0x3900, 0x100, 0x7000], frame={0x7000 - 3: bytes([1])}, mem={'p8': bytes(p8), 'p15': bytes(p15)}, extra={0x3900 * 16 + 0x100: bytes(listing)},
                    script={'rand': fixed([1])}, model=lambda w, M: M.season_squad(w, 0x3900, 0x100, 1, [7] + [0] * 19))
        out = run(case, f'squad {age}')
        need([e[0] for e in out['events'] if e[0] == 'keep'] == names, f'3123 of age {age} calls {[e[0] for e in out["events"]]}')
    return problems


# ---- the record ------------------------------------------------------------------------------------------------------------------------------------------------------


def build_record():
    MODEL.HIT.clear()
    for kind in KINDS:
        for case in cases_of(kind, COUNT, SEED):
            run_model(case)
    return {'schema': 'draw-routines/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': list(ROUTINES),
            'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(), 'cases': {'per kind': COUNT, 'kinds': list(KINDS), 'seed': SEED}, 'reached': dict(sorted(MODEL.HIT.items()))}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + all_problems(count=COUNT, seed=SEED) + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T527 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T527 ok: {len(ROUTINES)} routines pinned, {len(rec["cited"])} instructions cited, the call sites as recorded, {len(KINDS)} kinds of {COUNT} random cases against the machine code, the named claims, branches reached {len(rec["reached"])}')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    p.add_argument('--try', nargs='*')
    a = p.parse_args()
    if a.__dict__['try'] is not None:
        ps = all_problems(kinds=a.__dict__['try'] or None, count=40)
        print(len(ps), 'problems')
        print('\n'.join(ps[:12]))
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
