#!/usr/bin/env python3
"""T476: three season routines, read as machine code: `01EF:2AB4` (the human managers of the season end: for each, the leaving screen or the manager's screen by the level of his club), `01EF:2CD1` (the
new-season head: the week count and season counter of the state record, the season's steps in order, the working byte +0x38 of every club of the list) and `01EF:2EFA` (the order of the staff list
`DS:D1DA`: the staff of the clubs by the clubs' rank, then the free entries of the group): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee
a stub with scripted answers and effects; `2AB4` runs for real inside `2CD1`).

    python3 runs/T476/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls, the data segment, the regions, the stack) and the record
    python3 runs/T476/check.py --record      write season-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import itertools
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't476_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'season-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 100), (2, 100)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
DS_SEG, START = ORACLE.DS_SEG, ORACLE.START


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, callees=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed, a stubbed callee whose return is not what the stub pops."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    for name, seg, address, at, text in (CALLEES if callees is None else callees):
        body = routine_lines(read(name), address)
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in (body or []) if line.startswith(at + '  ')]
        if found != [text]:
            problems.append(f'{seg}:{address} in {name}: the return {at} is {found}, not {text!r}')
        stub = ORACLE.STUBS.get((int(seg, 16), int(address, 16)))
        m = re.match(r'(retf?)(?: (0x[0-9a-f]+|\d+))?$', text)
        if stub is None or stub[4] != 'stub' or m is None or stub[1] != (int(m.group(2), 0) if m.group(2) else 0) or stub[3] != (m.group(1) == 'retf'):
            problems.append(f'{seg}:{address}: the stub {stub} does not pop what {text!r} pops')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes from the initial data, the junk stack and zero)

BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.initial_data())
    return bytearray(BASE[0])


def regions_of(name):
    return ORACLE.ENTRIES[name][6]


def bp_of(name):
    """The frame pointer of the routine at its entry (the call pushes the return address and `enter`/`push bp` the old bp)."""
    far, nargs = ORACLE.ENTRIES[name][2], ORACLE.ENTRIES[name][3]
    return START - 2 * nargs - (4 if far else 2) - 2


def call(name, args=(), ds=None, ss=None, ax=0xBEEF, script=None, offsets=None, junk=0, **regions):
    """A call: `ds` {address: byte} (whole addresses), `ss` {address: byte} (stack segment addresses; the arguments are pushed after them), regions by name {index: byte}, `offsets` {pointer: the offset its far
    pointer holds}, `ax` the value of AX at the entry, `junk` the seed of the stack's junk."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'ax': ax, 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {})}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def place_args(ss, args):
    """Push the words `args` (in the order pushed) into the stack image from START down (the probe memoizes the oracle's own function, which would then not write into a copy)."""
    sp = START
    for word in args:
        sp -= 2
        ss[sp:sp + 2] = (word & 0xFFFF).to_bytes(2, 'little')
    return sp


def build_state(name, args, spec):
    ds = base_ds()
    for at, v in spec['ds'].items():
        ds[at] = v
    regions = {}
    for key in regions_of(name):
        b = bytearray(ORACLE.REGIONS[key][1])
        for i, v in spec.get(key, {}).items():
            b[i & 0xFFFF] = v
        regions[key] = bytes(b)
    ss = bytearray(ORACLE.junk_stack(spec['junk']))          # (a copy: the probe memoizes the oracle's functions and the case writes into it)
    for at, v in spec['ss'].items():
        ss[at] = v
    place_args(ss, args)
    return {'ds': bytes(ORACLE.with_pointers(ds, spec['offsets'])), 'regions': regions, 'ss': bytes(ss), 'ax': spec['ax'], 'dx': ORACLE.DX0}      # the harness writes the far pointers last


def live(name, args):
    """The stack bytes that are compared: from the bottom of the routine's frame up, but the saved bp and the return address (the callees' calls write below the frame: their return addresses and the words they
    are pushed; `2AB4` inside `2CD1` has its own frame below `2CD1`'s and is dead)."""
    bp = bp_of(name)
    return [(bp - ORACLE.ENTRIES[name][8], bp), (bp + 2 + 2, 0x10000)]


def diff_state(old, new, name, args):
    out = {}
    pairs = [('ds', old['ds'], new['ds'])] + [(k, old['regions'][k], new['regions'][k]) for k in old['regions']]
    for key, a, b in pairs:
        x = (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', x)]
        if d:
            out[key] = d
    d = []
    for lo, hi in live(name, args):
        x = (int.from_bytes(old['ss'][lo:hi], 'little') ^ int.from_bytes(new['ss'][lo:hi], 'little')).to_bytes(hi - lo, 'little')
        d += [(lo + m.start(), new['ss'][lo + m.start()]) for m in re.finditer(rb'[^\x00]', x)]
    if d:
        out['ss'] = d
    return out


HELPERS = []
CACHE = {}


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; 'calls' is None when it does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'], spec['offsets'], st['ax'])
    if got.get('error') == 'did not return':
        CACHE[key] = {'value': None, 'calls': None, 'balanced': None, 'diff': None}
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'ss': bytes(got['ss'])}
        CACHE[key] = {'value': [got['ax'], got['dx']] if ORACLE.ENTRIES[name][7] else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new, name, args)}
    return CACHE[key]


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'ss': bytes(out['ss'])}
    return {'value': list(value) if value is not None else None, 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new, name, args)}


def compare(name, args, spec, model=MODEL):
    """The problem the rule has on a call, or None."""
    want = machine(name, args, spec)
    try:
        got = rule(name, args, spec, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] is None:
        return f'{name}{args}: the routine does not return'
    want = {**want, 'calls': [list(c) for c in want['calls']], 'diff': {k: [list(p) for p in v] for k, v in want['diff'].items()}}
    got = {**got, 'diff': {k: [list(p) for p in v] for k, v in got['diff'].items()}}
    if got != want:
        return f'{name}{args}: the routine answers {want["value"]} calls {want["calls"]} changed {want["diff"]}, the rule answers {got["value"]} calls {got["calls"]} changed {got["diff"]}'
    return None


def random_cases():
    cases = []
    for seed, count in FUZZ:
        rng = random.Random(seed)
        cases += [random_case(rng, name) for name in NAMES for _ in range(count)]
    return cases


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = random_cases() + [n[1:4] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

OFFSETS = [0, 1, 2, 0x80, 0x7FFF, 0x8000, 0xFFC1, 0xFFF0, 0xFFF8, 0xFFFE, 0xFFFF]
EVEN = [0, 2, 0x80, 0x8000, 0xFFC2, 0xFFF0, 0xFFF8, 0xFFFE, 0x7FFE, 0x1234]          # the offsets of the club records `2EFA` reads words from: even, so that no word is read across the end of the region
CLUB62, STATE, STAFFP = 0xD7C2, 0xD7D2, 0xDCC8
MANAGERS, LIST, RANKS, KIND, BASES, COUNT = 0xDCB9, 0xD7D5, 0xD4FB, 0x27F, 0x27E, 0xD686
RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x37, 0x38            # the club record's bytes
LEVEL_BYTES = [0, 1, 2, 3, 4, 5, 6, 0x7F, 0x80, 0xFF]
C62_OFF, REC_OFF, STAFF_OFF = 0x80, 0x200, 0x300            # the offsets the data segment's far pointers hold by default
STUBS_2CD1 = ['06E8:26C3', '26C9:181A', '06E8:0E75', '06E8:2B01', '1B55:4019', '01EF:2142', '1B55:6284', '06E8:32E3', '06E8:0AD1', '01EF:232F', '1B55:2A7C', '01EF:24E4', '01EF:2B18',
              '01EF:291E', '1B55:6F7F']


def put(table, at, value):
    table[at & 0xFFFF] = value & 0xFF


def putw(table, at, value):
    put(table, at, value)
    put(table, at + 1, value >> 8)


def junk(rng, table, at, low, high):
    """Nonzero junk in the bytes `at + low ... at + high - 1` (so that a read or a write at a wrong place shows)."""
    for d in range(low, high):
        put(table, at + d, rng.randrange(1, 256))


def sext8(v):
    return (v & 0xFF) - 0x100 * ((v & 0xFF) > 0x7F)


def record_at(off, club):
    """The offset of the 62-byte record of `club` (the first club is at the pointer `off`)."""
    return (off + 62 * club - 62) & 0xFFFF


def random_offset(rng, even=False):
    return rng.choice(EVEN + [rng.randrange(0, 65536, 2)]) if even else rng.choice(OFFSETS + [rng.randrange(65536)])


def answers(rng, count):
    """The answers of a stub: words, some with an effect (the callee changes a byte of the state: the routine reads it again) given by `effect`."""
    return [rng.choice([0, 1, 0x1234, 0xFFFF, rng.randrange(65536)]) for _ in range(count)]


# ---- 2AB4

def case_2ab4(rng, count=None):
    """`2AB4()`: the human managers 1 ... byte +3 of the state record, their clubs `DS:DCB9 + k`, the levels of the clubs, the answers (and effects) of the two stubs."""
    count = rng.choice([0, 1, 2, 2, 3, 5, 0x10, 0xFF, rng.randrange(256)]) if count is None else count
    off, offs = random_offset(rng), random_offset(rng)
    pool = rng.sample(range(0, 256), rng.randrange(1, 7))
    ds, club62, rec = {}, {}, {}
    for k in range(1, count + 1):
        ds[(MANAGERS + k) & 0xFFFF] = rng.choice(pool + [0])
    for club in pool:
        at = record_at(off, club)
        junk(rng, club62, at, LEVEL - 3, LEVEL + 4)
        put(club62, at + LEVEL, rng.choice(LEVEL_BYTES + [rng.randrange(256)]))
    junk(rng, rec, offs, 0, 5)
    put(rec, offs + 3, count)
    script = {}
    for name in ('01EF:291E', '1B55:6F7F'):
        script[name] = []
        for _ in range(min(count, 8)):
            effect = {}
            if rng.random() < .25:           # the callee changes what the next manager reads (a club of the table, a level, the count: read once, at the start)
                effect = rng.choice([{'ds': {(MANAGERS + rng.randrange(1, 4)) & 0xFFFF: rng.choice(pool + [0])}},
                                     {'regions': {'club62': {(record_at(off, rng.choice(pool)) + LEVEL) & 0xFFFF: rng.choice(LEVEL_BYTES)}}},
                                     {'regions': {'rec': {(offs + 3) & 0xFFFF: rng.randrange(256)}}}])
            script[name].append((rng.choice([0, 1, 0x1234, rng.randrange(65536)]), effect))
    return call('2AB4', (), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'club62': off, 'rec': offs}, script=script, junk=rng.randrange(1000), club62=club62, rec=rec)


# ---- 2CD1

def head_ds(rng, pool, junk_after=5):
    """The club list `DS:D7D5 + position` for the positions 1 ... 0xB0 (and a few after) holding clubs of the pool."""
    return {(LIST + p) & 0xFFFF: rng.choice(pool) for p in range(1, 0xB0 + 1 + junk_after)}


def case_2cd1(rng, season=None):
    """`2CD1()`: the season counter (byte +1 of the state record) before the add, the list of clubs, the managers, the answers and effects of the callees."""
    season = rng.choice([0, 1, 2, 3, 0xFE, 0xFF, rng.randrange(256)]) if season is None else season
    off, offs = random_offset(rng), random_offset(rng)
    pool = rng.sample(range(0, 256), rng.randrange(1, 9))
    ds, club62, rec = head_ds(rng, pool), {}, {}
    count = rng.choice([0, 1, 2, 2, 3])
    for k in range(1, 4):
        ds[(MANAGERS + k) & 0xFFFF] = rng.choice(pool + [0])
    for club in pool:
        at = record_at(off, club)
        junk(rng, club62, at, LEVEL - 3, WORK + 4)
        put(club62, at + WORK, rng.choice([0, 1, 9, 0xB, 0xFF]))
        put(club62, at + LEVEL, rng.choice(LEVEL_BYTES))
    junk(rng, rec, offs, 0, 5)
    put(rec, offs + 1, season)
    put(rec, offs + 3, count)
    script = {name: [] for name in STUBS_2CD1}
    script['01EF:2B18'] = [rng.choice([0, 1, 0x1234, 0xFFFF, rng.randrange(65536)])]
    if rng.random() < .5:            # a callee changes byte +1 of the state record (the routine tests it again at each step), the list or a level
        name = rng.choice(STUBS_2CD1)
        effect = rng.choice([{'regions': {'rec': {(offs + 1) & 0xFFFF: rng.choice([0, 1, 2, 0xFF, rng.randrange(256)])}}}, {'regions': {'rec': {offs & 0xFFFF: rng.randrange(256)}}},
                             {'ds': {(LIST + rng.randrange(1, 0xB1)) & 0xFFFF: rng.choice(pool)}}, {'ds': {(MANAGERS + rng.randrange(1, 4)) & 0xFFFF: rng.choice(pool + [0])}}])
        script[name] = [(rng.choice([0, 7]), effect)] + ([(0, {})] if name == '06E8:0AD1' else [])
    return call('2CD1', (), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'club62': off, 'rec': offs}, script=script, junk=rng.randrange(1000), club62=club62, rec=rec)


# ---- 2EFA

def staff_state(rng, kind, base, ranks=None, fill=True, off=None, offstaff=None, free=0.35, words=None, wordp=0.75, entries=None):
    """The state of a call of `2EFA`: the kind byte `DS:027F`, the word of the group's base at `DS:027E + 2 kind`, the ranks of clubs 1 ... 176 (`ranks` {club: byte}, default a random assignment), the clubs'
    staff words of that kind (`words` {club: word}, default nonzero with the probability `wordp`), the staff entries of the group (`entries` {entry: byte 0}, default free with the probability `free`)."""
    off = random_offset(rng, True) if off is None else off
    offstaff = random_offset(rng) if offstaff is None else offstaff
    s = sext8(kind)
    ds, club62, staff = {}, {}, {}
    putw(ds, BASES + 2 * s, base)
    put(ds, KIND, kind)
    putw(ds, COUNT, rng.choice([0, 0x1234, 0xFFFF, rng.randrange(1, 65536)]))
    for c in range(256):            # the table cells (the fill puts zeros in 0xD4FC ... 0xD5AB; without it they hold junk) and the cells the ranks 0 and 177 ... 255 reach
        ds[(RANKS + c) & 0xFFFF] = rng.randrange(1, 256)
    for c in range(0, 177 if fill else 256):
        at = record_at(off, c)
        junk(rng, club62, at, 0x20, 0x3C)
        w = (words or {}).get(c, rng.randrange(1, 65536) if rng.random() < wordp else 0)
        putw(club62, at + STAFF + 2 * s, w)
        if 1 <= c <= 0xB0:
            put(club62, at + RANK, (ranks or {}).get(c, rng.choice([c, 177 - c, rng.randrange(1, 177), rng.randrange(256), c])))
    start, limit = (base + 1) & 0xFFFF, (base + 0xC8) & 0xFFFF
    if start <= limit:
        for j in range(start, limit + 1):
            junk(rng, staff, offstaff + (j << 2 & 0xFFFF), 0, 4)
            put(staff, offstaff + (j << 2 & 0xFFFF), (entries or {}).get(j, 0 if rng.random() < free else rng.randrange(1, 177)))
    script = {'24BC:0222': [(0, {'fill': True})]} if fill else {}
    return dict(ds=ds, script=script, offsets={'club62': off, 'staff': offstaff}, club62=club62, staff=staff)


def case_2efa(rng, kind=None, base=None, fill=None):
    kind = rng.choice([1, 1, 2, 3, 0, 4, 5, 0x7F, 0x80, 0xFF, 0xFE, rng.randrange(256)]) if kind is None else kind
    base = rng.choice([0, 200, 400, 600, 1, 0xFF37, 0xFF38, 0xFF39, 0xFFFF, 0xFFFE, 0x3FFF, 0x4000, 0x3F38, rng.randrange(65536)]) if base is None else base
    fill = rng.random() < .7 if fill is None else fill
    state = staff_state(rng, kind, base, fill=fill)
    effects = rng.random() < .15          # a callee changes the kind (the routine reads it again for every club)
    if effects:
        state['script']['1B55:453D'] = [(0, {'ds': {KIND: rng.randrange(256)}})]
    return call('2EFA', (rng.choice([0, 1, 0xFFFF, rng.randrange(65536)]),), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **state)


CASES = {'2AB4': case_2ab4, '2CD1': case_2cd1, '2EFA': case_2efa}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def managers_state(count, clubs, levels, off=C62_OFF, offs=REC_OFF, script=None, ds=None, rec=None, club62=None):
    """The state of a call of `2AB4()`: byte +3 of the state record, the clubs of the managers 1 ... (`DS:DCB9 + k`), the levels (byte +0x37) of the clubs."""
    ds, rec, club62 = dict(ds or {}), dict(rec or {}), dict(club62 or {})
    for k, club in enumerate(clubs):
        ds[(MANAGERS + 1 + k) & 0xFFFF] = club
    for club, v in levels.items():
        put(club62, record_at(off, club) + LEVEL, v)
    put(rec, offs + 3, count)
    return dict(ds=ds, club62=club62, rec=rec, offsets={'club62': off, 'rec': offs}, script=script or {})


def nm2(claim, count, clubs, levels, **kw):
    nm(claim, '2AB4', (), **managers_state(count, clubs, levels, **kw))


nm2('2AB4: no manager (byte +3 of the state record is 0): nothing is called, AX = 1 (the loop test `1 > 0`), the frame holds the count 0 at [bp-8] and nothing at [bp-2]', 0, [], {})
nm2('2AB4: one manager whose club is at level 3 (a division): `1B55:6F7F(1, 0)` is called, AX = 1', 1, [5], {5: 3})
nm2('2AB4: level 4 is still the manager\'s screen `6F7F` (the compare is `level > 4`)', 1, [5], {5: 4})
nm2('2AB4: level 5 calls the leaving screen `01EF:291E(1)`', 1, [5], {5: 5})
nm2('2AB4: level 6 calls the leaving screen', 1, [5], {5: 6})
nm2('2AB4: level 0 calls `6F7F`', 1, [5], {5: 0})
nm2('2AB4: the level is a signed byte: 0x7F is above 4 (`291E`), 0x80 and 0xFF are not (`6F7F`)', 3, [5, 6, 7], {5: 0x7F, 6: 0x80, 7: 0xFF})
nm2('2AB4: two managers, a division club and a lower one: the calls come in the order of the managers, `6F7F(1, 0)` then `291E(2)`; AX = 2, [bp-2] = 2', 2, [5, 6], {5: 2, 6: 6})
nm2('2AB4: the two managers the other way round: `291E(1)` then `6F7F(2, 0)`', 2, [5, 6], {5: 6, 6: 2})
nm2('2AB4: a manager without a club (the table byte is 0) is skipped and calls nothing; the next one is read', 2, [0, 6], {6: 5})
nm2('2AB4: two managers on the same club: both are called', 2, [5, 5], {5: 6})
nm2('2AB4: a club number is a byte: club 0xFF has its record at the pointer + 62 * 0xFF - 62', 1, [0xFF], {0xFF: 6})
nm2('2AB4: the count is the byte +3 of the state record: three managers read the table at DS:DCBC', 3, [5, 6, 7], {5: 6, 6: 6, 7: 6})
nm2('2AB4: the count is a byte read once: a stub that raises it afterwards (byte +3 := 9 at the first call) does not lengthen the loop', 2, [5, 6], {5: 6, 6: 6},
    script={'01EF:291E': [(0, {'regions': {'rec': {REC_OFF + 3: 9}}})]})
nm2('2AB4: the table is read for each manager: the first call empties the second manager\'s club (DS:DCBB := 0): he is skipped', 2, [5, 6], {5: 6, 6: 6},
    script={'01EF:291E': [(0, {'ds': {MANAGERS + 2: 0}})]})
nm2('2AB4: the level is read for each manager: the first call lowers the second manager\'s level from 6 to 2: `6F7F` is called for him', 2, [5, 6], {5: 6, 6: 6},
    script={'01EF:291E': [(0, {'regions': {'club62': {record_at(C62_OFF, 6) + LEVEL: 2}}})]})
nm2('2AB4: the state record at the pointer 0xFFFE: byte +3 is at offset 1', 2, [5, 6], {5: 6, 6: 3}, offs=0xFFFE)
nm2('2AB4: the club records at the pointer 0xFFF0 wrap in their region', 2, [5, 6], {5: 6, 6: 3}, off=0xFFF0)
nm2('2AB4: sixteen entries: the table runs over DS:DCC8, the staff far pointer, which the harness has set (the bytes are the pointer\'s)', 0x12, list(range(1, 0x13)), {c: 6 for c in range(1, 0x13)})
nm2('2AB4: 255 managers: the count is a byte, the loop and AX end at 255', 0xFF, [1 + k % 3 for k in range(0xFF)], {1: 2, 2: 6, 3: 5})
nm('2AB4: the answers of the callees are not used: AX ends as the position', '2AB4', (), ax=0x1111, **managers_state(2, [5, 6], {5: 6, 6: 3}, script={'01EF:291E': [0x7777], '1B55:6F7F': [0x5555]}))


def head_state(season, clubs=None, count=2, managers=(5, 6), levels=None, off=C62_OFF, offs=REC_OFF, script=None, ds=None, rec=None, club62=None, work=0x77):
    """The state of a call of `2CD1()`: byte +1 of the state record (the season counter before the add), byte 0 (the week count, 0x3A), the club list (`clubs` for the positions 1 ..., default 1 ... 7
    repeating), the managers' clubs and their levels, the working byte (+0x38) of the clubs."""
    clubs = [1 + k % 7 for k in range(0xB0)] if clubs is None else clubs
    ds, rec, club62 = dict(ds or {}), dict(rec or {}), dict(club62 or {})
    for k, club in enumerate(clubs):
        ds[(LIST + 1 + k) & 0xFFFF] = club
    for k, club in enumerate(managers):
        ds[(MANAGERS + 1 + k) & 0xFFFF] = club
    for club in sorted(set(clubs) | set(managers) | {0}):
        put(club62, record_at(off, club) + WORK, work)
        put(club62, record_at(off, club) + LEVEL, (levels or {}).get(club, 3))
    put(rec, offs, 0x3A)
    put(rec, offs + 1, season)
    put(rec, offs + 2, 0x55)
    put(rec, offs + 3, count)
    put(rec, offs + 4, 0x66)
    return dict(ds=ds, club62=club62, rec=rec, offsets={'club62': off, 'rec': offs}, script=script or {})


def nm3(claim, season, **kw):
    nm(claim, '2CD1', (), **head_state(season, **kw))


def head_effect(name, effect, answer=0):
    return {name: [(answer, effect)]}


nm3('2CD1: the first season (the counter 0 becomes 1): `26C9:181A`, `06E8:0E75`, `1B55:4019`, `01EF:2142`, `1B55:6284`, `06E8:0AD1(8, 3)`, `06E8:0AD1(0x17, 4)`, `01EF:232F`, `01EF:2B18`; byte 0 := 0, '
    'byte +1 := 1; no `2B01`, no `2AB4`, no `32E3`, no `2A7C`, no `24E4`; the working byte of the clubs of the list := 0xA', 0)
nm3('2CD1: the second season (1 becomes 2): `06E8:26C3` instead of `181A`, then `0E75`, `2B01`, `4019`, `2142`, `2AB4` (it runs for real: its calls follow), `32E3` instead of `6284`, the two `0AD1`, `232F`, `2A7C`, `24E4`, `2B18`', 1)
nm3('2CD1: a later season (4 becomes 5), the same calls as the second', 4)
nm3('2CD1: the counter is a byte: 0xFE becomes 0xFF (a later season)', 0xFE)
nm3('2CD1: the counter is a byte: 0xFF wraps to 0, which is not 1: a later season, `2B01` and `2AB4` run', 0xFF)
nm3('2CD1: the season 0x80 becomes 0x81', 0x80)
nm3('2CD1: the season-end head runs `2AB4` for real with no manager (byte +3 = 0): the call of `2AB4` is listed and nothing follows it', 1, count=0)
nm3('2CD1: `2AB4` inside `2CD1` with a manager at level 6 and one at level 2: `291E(1)`, `6F7F(2, 0)` between `2AB4` and `32E3`', 1, count=2, managers=(5, 6), levels={5: 6, 6: 2})
nm3('2CD1: in the first season `2AB4` is not run: the managers are not called', 0, count=2, managers=(5, 6), levels={5: 6, 6: 2})
nm3('2CD1: byte 0 of the state record (the statistics screen\'s gate, F147) is zeroed and the bytes 2, 3, 4 stay (0x55, the count, 0x66)', 3, count=2)
nm3('2CD1: the working byte +0x38 of every club of the list is 0xA, the other bytes of the records stay: clubs 1 ... 7 repeating', 2)
nm3('2CD1: the list holds only club 9 at every position: one record is written', 2, clubs=[9] * 0xB0, managers=(9, 9), levels={9: 5})
nm3('2CD1: club 0 in the list is the record 62 bytes before the pointer', 2, clubs=[0] * 0xB0, managers=(0, 0))
nm3('2CD1: club 0xFF is the record at the pointer + 62 * 0xFF - 62 (a byte)', 2, clubs=[0xFF] * 0xB0, managers=(0xFF, 0xFF))
nm3('2CD1: the position 0xB1 (the club the list holds after the 176th) is not touched: its record keeps its working byte', 2, clubs=[1] * 0xB0, ds={LIST + 0xB1: 20},
    club62={record_at(C62_OFF, 20) + WORK: 0x44}, managers=(1, 1))
nm3('2CD1: the 176th position is the last written (club 30 only there)', 2, clubs=[1] * 0xAF + [30], managers=(1, 1))
nm3('2CD1: the first position is written (club 31 only there)', 2, clubs=[31] + [1] * 0xAF, managers=(1, 1))
nm3('2CD1: the state record at the pointer 0xFFFF: byte 0 is at 0xFFFF, byte +1 at offset 0, +3 at offset 2', 1, offs=0xFFFF)
nm3('2CD1: the state record at the pointer 0xFFFE: byte +1 is at 0xFFFF, +3 at offset 1', 1, offs=0xFFFE)
nm3('2CD1: the club records at the pointer 0xFFF0 wrap in their region', 2, off=0xFFF0)
nm3('2CD1: the answer of `2B18` is the routine\'s AX, DX stays', 2, script={'01EF:2B18': [0x1234]})
nm3('2CD1: the answers of the other callees are not used', 2, script={'06E8:32E3': [0x4444], '1B55:4019': [0x5555], '01EF:232F': [0x6666], '01EF:24E4': [0x7777]})
nm3('2CD1: `06E8:26C3` makes the counter 1 (byte +1 := 1): the later tests read it again: no `2B01`, no `2AB4`, `6284` instead of `32E3`, no `2A7C`, no `24E4`', 1,
    script=head_effect('06E8:26C3', {'regions': {'rec': {REC_OFF + 1: 1}}}))
nm3('2CD1: `26C9:181A` (the first season) makes the counter 5: the later tests see a later season: `2B01`, `2AB4`, `32E3`, `2A7C`, `24E4` run', 0,
    script=head_effect('26C9:181A', {'regions': {'rec': {REC_OFF + 1: 5}}}))
nm3('2CD1: `06E8:0E75` makes the counter 1 in a later season: the test after it (`2B01`) and all the later ones see 1', 2, script=head_effect('06E8:0E75', {'regions': {'rec': {REC_OFF + 1: 1}}}))
nm3('2CD1: `06E8:2B01` makes the counter 1: `2AB4` is not run (the test after `4019` and `2142` reads it again)', 2, script=head_effect('06E8:2B01', {'regions': {'rec': {REC_OFF + 1: 1}}}))
nm3('2CD1: `01EF:2142` makes the counter 1: no `2AB4`, `6284` runs', 2, script=head_effect('01EF:2142', {'regions': {'rec': {REC_OFF + 1: 1}}}))
nm3('2CD1: `1B55:6284` makes the counter 9: the test after the loop (before `2A7C`) reads it again', 0, script=head_effect('1B55:6284', {'regions': {'rec': {REC_OFF + 1: 9}}}))
nm3('2CD1: `06E8:32E3` makes the counter 1: no `2A7C` and no `24E4`', 2, script=head_effect('06E8:32E3', {'regions': {'rec': {REC_OFF + 1: 1}}}))
nm3('2CD1: `01EF:232F` makes the counter 1 (the test after the loop reads it again)', 2, script=head_effect('01EF:232F', {'regions': {'rec': {REC_OFF + 1: 1}}}))
nm3('2CD1: `01EF:2142` moves the state record\'s far pointer (DS:D7D2) to the offset 0x400: byte +1 is read from the new place (0, so a later season) and byte 0 of the old record stays zeroed', 0,
    script=head_effect('01EF:2142', {'ds': {STATE: 0, STATE + 1: 4}}), rec={0x401: 0, 0x403: 1})
nm3('2CD1: `2142` empties the managers\' table: the manager of `2AB4` is skipped', 1, count=1, script=head_effect('01EF:2142', {'ds': {MANAGERS + 1: 0}}))
nm3('2CD1: `2142` moves the club table\'s far pointer (DS:D7C2) to the offset 0x1000: the loop writes the records there', 2, script=head_effect('01EF:2142', {'ds': {CLUB62: 0, CLUB62 + 1: 0x10}}),
    club62={record_at(0x1000, c) + WORK: 0x33 for c in range(1, 8)})
nm3('2CD1: the club list is read for each position: `0AD1` (the second call) changes position 1 to club 40, so its record is written, not club 1\'s', 2, clubs=[1] * 0xB0, managers=(1, 1),
    script={'06E8:0AD1': [0, (0, {'ds': {LIST + 1: 40}})]})


# ---- 2EFA

def efa(claim, kind=1, base=None, ranks=None, words=None, entries=None, fill=True, off=C62_OFF, offstaff=STAFF_OFF, arg=0x1234, script=None, rng_seed=5, free=0.35, wordp=1.0):
    """A call of `2EFA(arg)`: the kind byte, the group's base word (default the data's 200 * kind), the ranks (default: club c has rank 177 - c ...), the staff words of the clubs (default 200 kind + club for clubs 1 ... 176), the
    group's entries (default the new game's: club n for the entry 200 kind + n with n <= 176, else free)."""
    s = sext8(kind)
    rng = random.Random(rng_seed)
    base = 200 * s if base is None else base
    words = {c: (200 * s + c) & 0xFFFF if 1 <= c <= 176 else 0 for c in range(256)} if words is None else words
    ranks = {c: 177 - c for c in range(1, 177)} if ranks is None else ranks
    start, limit = (base + 1) & 0xFFFF, (base + 0xC8) & 0xFFFF
    if entries is None:
        entries = {j: (j - base if j - base <= 176 else 0) for j in range(start, limit + 1)} if start <= limit else {}
    state = staff_state(rng, kind, base, ranks=ranks, fill=fill, off=off, offstaff=offstaff, words=words, entries=entries, free=free, wordp=wordp)
    for key, value in (script or {}).items():
        state['script'][key] = value
    return call('2EFA', (arg,), **state)


def named_efa(claim, **kw):
    named(claim, *efa(claim, **kw))


named_efa('2EFA: the new game\'s state, kind 1 (assistants): the ranks reverse the club numbers (rank 177 - club), the staff words are 200 + club and the group\'s entries 201 ... 376 are the clubs\', 377 ... 400 free: '
          '`232A:0085`, the fill `24BC:0222(DS, 0xD4FC, 0xB0, 0)`, then `1B55:453D` of the staff words of the clubs from rank 1 (club 176) to rank 176 (club 1), then of the free entries 377 ... 400; AX = 400, DX = 0xDEB0')
named_efa('2EFA: kind 2 (physios): the group\'s base is 400 (the word at DS:0282), the staff words 400 + club, the free entries 577 ... 600', kind=2)
named_efa('2EFA: kind 3 (scouts): base 600, the words 600 + club, the free entries 777 ... 800', kind=3)
named_efa('2EFA: the clubs\' order is the ranks\': rank = club (rank 1 is club 1), the list starts with club 1\'s staff', ranks={c: c for c in range(1, 177)})
named_efa('2EFA: a permutation of the ranks (rank = 5 club mod 177, a different order)', ranks={c: (5 * c) % 177 or 177 for c in range(1, 177)})
named_efa('2EFA: two clubs with the same rank: the one with the higher number takes the cell (the loop goes up), the other\'s staff is not offered; the cell of the rank nobody has is 0 (the fill): club 0\'s staff word is read there',
          ranks={**{c: c for c in range(1, 177)}, 3: 7, 7: 7}, words={**{c: 201 + c for c in range(1, 177)}, 0: 0x4D})
named_efa('2EFA: without the fill (the stub does not zero the table: junk in the cells nobody ranks) the cells hold the junk, whatever it names', ranks={c: c for c in range(1, 177)}, fill=False, off=0x80)
named_efa('2EFA: a club of rank 0 writes the cell DS:D4FB, one before the table, and rank 255 the cell DS:D5FA; neither is read by the second loop (it reads the cells 1 ... 176)',
          ranks={**{c: c for c in range(1, 177)}, 10: 0, 11: 255}, words={**{c: 200 + c for c in range(1, 177)}, 0: 0x7777})
named_efa('2EFA: a club whose staff word of the kind is 0 is not offered (no call): clubs 5 and 6 have none', words={**{c: 200 + c for c in range(1, 177)}, 5: 0, 6: 0})
named_efa('2EFA: a staff word is the whole word: 0x0100 is nonzero (the high byte alone)', words={**{c: 200 + c for c in range(1, 177)}, 5: 0x100, 6: 0x1})
named_efa('2EFA: every club without staff: only the free entries are offered', words={c: 0 for c in range(256)})
named_efa('2EFA: every entry of the group is a club\'s: nothing free is offered (AX = 400 all the same)', entries={j: 1 for j in range(201, 401)})
named_efa('2EFA: every entry is free: all 200 are offered, in order', entries={j: 0 for j in range(201, 401)})
named_efa('2EFA: only byte 0 of an entry counts: the other three bytes are junk', entries={j: (0 if j % 2 else 9) for j in range(201, 401)})
named_efa('2EFA: the kind byte DS:027F is signed: 0x80 (-128) reads the base at DS:027E - 256 = DS:017E and the staff word at +0x28 - 256 of the record', kind=0x80, base=300)
named_efa('2EFA: kind 0xFF (-1): the base word at DS:027C, the staff word at +0x26', kind=0xFF, base=500)
named_efa('2EFA: kind 0x7F (127): the base word at DS:037C, the staff word at +0x126', kind=0x7F, base=1000)
named_efa('2EFA: kind 0: the base word is DS:027E itself (its high byte is the kind byte, 0), the staff word at +0x28', kind=0, base=0x7B)
named_efa('2EFA: kind 5: the staff word at +0x32 overlaps the rank byte +0x33', kind=5, base=1000)
named_efa('2EFA: base 0xFF38: the first entry 0xFF39 is above the last 0xFF38 + 0xC8 = 0x10000 -> 0 (16 bits): no entry is run, AX = 0xFF39, [bp-4] = 0', base=0xFF38)
named_efa('2EFA: base 0xFF37: the entries 0xFF38 ... 0xFFFF (200 of them; their offsets 4 j wrap at 16 bits)', base=0xFF37)
named_efa('2EFA: base 0xFFFF: the entries 0 ... 0xC7 (the first at the pointer itself)', base=0xFFFF)
named_efa('2EFA: base 0x3FFF: the entries 0x4000 ... 0x40C7: the offset 4 j wraps to 0 ... 0x31C (the entry number is a word, shifted left by two in 16 bits)', base=0x3FFF)
named_efa('2EFA: base 0: the entries 1 ... 200 (the data\'s kind 0 group)', base=0)
named_efa('2EFA: the argument pushed is not used: 0 and 0xFFFF give the same run', arg=0)
named_efa('2EFA: the argument 0xFFFF (not used)', arg=0xFFFF)
named_efa('2EFA: the club records at the pointer 0xFFC2 (even) wrap in their region', off=0xFFC2)
named_efa('2EFA: the staff entries at the pointer 0xFFF0 wrap in their region', offstaff=0xFFF0)
named_efa('2EFA: the staff entries at the pointer 0xFFFE', offstaff=0xFFFE)
named_efa('2EFA: the club records at the pointer 0 (club 0 is 62 bytes below)', off=0)
named_efa('2EFA: `453D` changes the kind byte at its first call (0x02): the clubs after it read their staff word of kind 2, and the base is read from the new kind', script={'1B55:453D': [(0, {'ds': {KIND: 2}})]})
named_efa('2EFA: `453D` changes the kind byte back to 1 after the first call of kind 3', kind=3, script={'1B55:453D': [(0, {'ds': {KIND: 1}})]})
named_efa('2EFA: the answers of `232A:0085` and `453D` are not used', script={'232A:0085': [0x4444], '1B55:453D': [0x5555, 0x6666]})
named_efa('2EFA: `232A:0085` (the first call) changes the kind byte to 3 before the loops: the new kind rules everywhere', script={'232A:0085': [(0, {'ds': {KIND: 3}})]})
named_efa('2EFA: the count of the list DS:D686 is zeroed (a word), and the fill is `24BC:0222(DS, 0xD4FC, 0xB0, 0)`', rng_seed=11)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 2AB4: every count against the levels
    for count, level in itertools.product((0, 1, 2, 3, 0xFE, 0xFF), LEVEL_BYTES):
        cases.append(call('2AB4', (), **managers_state(count, [1 + k % 3 for k in range(count)], {1: level, 2: level ^ 1, 3: 5}), junk=count))
    for off, offs in itertools.product((0, 0x80, 0xFFC1, 0xFFC2, 0xFFFF), (0, 0xFFFC, 0xFFFD, 0xFFFE, 0xFFFF, 0x200)):
        cases.append(call('2AB4', (), **managers_state(2, [3, 4], {3: 6, 4: 1}, off=off, offs=offs), junk=1))
    for club in (0, 1, 2, 0x7F, 0x80, 0xFE, 0xFF):
        cases.append(call('2AB4', (), **managers_state(1, [club], {club: 5}), junk=club))
    for _ in range(40):
        cases.append(case_2ab4(rng))
    # 2CD1: every season counter against the offsets of the state record
    for season, offs in itertools.product((0, 1, 2, 0x7F, 0x80, 0xFE, 0xFF), (0x200, 0xFFFC, 0xFFFD, 0xFFFE, 0xFFFF, 0)):
        cases.append(call('2CD1', (), **head_state(season, offs=offs), junk=season))
    for off in (0, 0x80, 0xFFC1, 0xFFC2, 0xFFF0, 0xFFFF):
        cases.append(call('2CD1', (), **head_state(2, off=off, clubs=[(k * 29) % 256 for k in range(0xB0)], managers=(5, 250)), junk=1))
    for effect_stub, value in itertools.product(['06E8:26C3', '26C9:181A', '06E8:0E75', '06E8:2B01', '1B55:4019', '01EF:2142', '1B55:6284', '06E8:32E3', '06E8:0AD1', '01EF:232F', '1B55:2A7C',
                                                 '01EF:24E4', '01EF:291E', '1B55:6F7F'], (0, 1, 2, 0xFF)):
        for season in (0, 1, 2):
            cases.append(call('2CD1', (), **head_state(season, count=2, managers=(5, 6), levels={5: 6, 6: 2}, script=head_effect(effect_stub, {'regions': {'rec': {REC_OFF + 1: value}}})), junk=value))
    for _ in range(40):
        cases.append(case_2cd1(rng))
    # 2EFA: every kind against the base words and the fill
    for kind, fill in itertools.product((0, 1, 2, 3, 4, 5, 0x7F, 0x80, 0xFE, 0xFF), (True, False)):
        cases.append(efa('', kind=kind, fill=fill, rng_seed=kind))
    for base in (0, 1, 199, 200, 0x3FFF, 0x4000, 0x7FFF, 0x8000, 0xFE37, 0xFF36, 0xFF37, 0xFF38, 0xFF39, 0xFFC8, 0xFFFE, 0xFFFF):
        cases.append(efa('', kind=1, base=base, rng_seed=base & 0xFF))
    for off, offstaff in itertools.product((0, 2, 0x80, 0x7FFE, 0xFFC2, 0xFFFE), (0, 1, 0x300, 0xFFFC, 0xFFFD, 0xFFFE, 0xFFFF)):
        cases.append(efa('', off=off, offstaff=offstaff, rng_seed=off & 0xFF))
    for rank_shape in ('same', 'zero', 'high', 'reverse', 'step', 'few'):
        shape = {'same': lambda c: 9, 'zero': lambda c: 0, 'high': lambda c: 255 - c % 3, 'reverse': lambda c: 177 - c, 'step': lambda c: (c * 3) % 256, 'few': lambda c: c % 4 + 1}[rank_shape]
        for fill in (True, False):
            cases.append(efa('', ranks={c: shape(c) for c in range(1, 177)}, fill=fill, rng_seed=len(rank_shape)))
    for _ in range(40):
        cases.append(case_2efa(rng))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, spec in (NAMED if named_ is None else named_):
        p = compare(routine, args, spec, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def counts():
    return {'named': len(NAMED), 'random': sum(c for _, c in FUZZ) * len(NAMES), 'boundary': len(boundary_cases())}


def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': ' '.join(':'.join([c[0]] + [hex(w) for w in c[1:]]) for c in want['calls']),
                    'balanced': want['balanced'], 'changed': {k: [list(p) for p in v] for k, v in want['diff'].items()}})
    return {'task': 'T476', 'what': 'the answer (AX and DX), the calls to the stubbed callees and to the real callee (names and the words read, in order) and the bytes written (data segment, regions, '
                                    'the routine\'s frame) by 01EF:2AB4, 01EF:2CD1 and 01EF:2EFA run as machine code from the listing bytes',
            'counts': counts(), 'cases': out}


def write_record(record):
    return '{\n "task": %s,\n "what": %s,\n "counts": %s,\n "cases": [\n%s\n ]\n}\n' % (json.dumps(record['task']), json.dumps(record['what']), json.dumps(record['counts']),
                                                                                       ',\n'.join('  ' + json.dumps(c, separators=(',', ':')) for c in record['cases']))


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["value"]} {old["calls"]} {old["changed"]}, the routine gives {new["value"]} {new["calls"]} {new["changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    if record.get('counts') != want['counts']:
        problems.append(f'the record counts {record.get("counts")}, the generators {want["counts"]}')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    c = counts()
    print(f'T476 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(write_record(build_record()))
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
