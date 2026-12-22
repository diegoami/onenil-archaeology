#!/usr/bin/env python3
"""T484: four finance routines of segment 06E8, read as machine code: `06E8:021A` (the sum of the cost per game of the four staff of the manager's club: the weekly staff salaries of F129),
`06E8:2B23` (does the club have room for another player of a position: F190), `06E8:2D45` (does the club need a goalkeeper: F189) and `06E8:3B6B` (the young player's contract screen: F207, F326), with
`06E8:01DF` (the cost per game of one staff entry) which `021A` runs for real: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee of `3B6B`
a stub with scripted answers and effects).

    python3 runs/T484/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls, the data segment, the regions, the stack) and the record
    python3 runs/T484/check.py --record      write finance-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't484_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'finance-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 120), (2, 120)]       # (seed, calls of each routine)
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
    are pushed; `01DF` inside `021A` has its own frame below `021A`'s and is dead)."""
    bp = bp_of(name)
    return [(bp - ORACLE.ENTRIES[name][8], bp), (bp + 2 + (4 if ORACLE.ENTRIES[name][2] else 2), 0x10000)]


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
EVEN = [0, 2, 0x80, 0x8000, 0xFFC2, 0xFFF0, 0xFFF8, 0xFFFE, 0x7FFE, 0x1234]          # the offsets of the club records, whose words are read: even, so that no word is read across the end of the region
CLUB62, REC, STAFFP, ROWS8P, ROWS15P = 0xD7C2, 0xD7D2, 0xDCC8, 0xD7BA, 0xD7BE
MANAGERS, ROLES, QUOTA, KEEPERS, KEY, FLAG, STRINGS = 0xDCB9, 0x2DC, 0x362, 0x370, 0xDE88, 0x9A2A, 0xDD58
STAFF, SIZE, LEVEL = 0x28, 0x32, 0x37            # the club record's bytes
C62_OFF, REC_OFF, STAFF_OFF, ROWS8_OFF, ROWS15_OFF = 0x80, 0x200, 0x300, 0x40, 0x60            # the offsets the data segment's far pointers hold by default
BYTES = [0, 1, 2, 3, 4, 5, 0x14, 0x7F, 0x80, 0xFF]
ANSWERS = [0, 1, 0x14, 0xFF, 0x100, 0x1234, 0xFF01, 0x7F80, 0xFFFF]
IDS = [0, 1, 2, 3, 0x10, 0x3FFF, 0x4000, 0x4001, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF, 0x2000, 0x1112]
YOUNG = ORACLE.YOUNG_STUBS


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


def role_table(rng, ds):
    """The role table `DS:02DC + role` (the role byte is signed: 256 cells) with nonzero junk."""
    for r in range(-128, 128):
        put(ds, ROLES + r, rng.randrange(1, 256))


# ---- 01DF

def staff_entry(rng, staff, off, ident, mult, role):
    at = (off + (ident << 2)) & 0xFFFF
    junk(rng, staff, at, 0, 4)
    put(staff, at + 2, mult)
    put(staff, at + 3, role)


def case_01df(rng):
    """`01DF(id)`: the entry `id` of the staff table (4 bytes), its role byte (signed) and multiplier byte."""
    ident = rng.choice(IDS + [rng.randrange(65536)])
    off = random_offset(rng)
    ds, staff = {}, {}
    role_table(rng, ds)
    staff_entry(rng, staff, off, ident, rng.choice(BYTES + [rng.randrange(256)]), rng.choice(BYTES + [rng.randrange(256)]))
    return call('01DF', (ident,), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'staff': off}, junk=rng.randrange(1000), staff=staff)


# ---- 021A

def salaries_state(rng, manager, club, words, entries, off=C62_OFF, offs=REC_OFF, offstaff=STAFF_OFF, table=True):
    """The state of a call of `021A()`: byte +4 of the state record (the manager shown), his club in `DS:DCB9 + k`, the four staff words of the club's record (`words`, kinds 1 ... 4), the staff entries
    `entries` {id: (multiplier, role)} and the role table."""
    ds, club62, rec, staff = {}, {}, {}, {}
    junk(rng, rec, offs, 0, 6)
    put(rec, offs + 4, manager)
    put(ds, MANAGERS + manager, club)
    for k in range(0xFF):
        if (MANAGERS + k) & 0xFFFF != (MANAGERS + manager) & 0xFFFF:
            put(ds, MANAGERS + k, rng.choice([0, 1, 2, 3, 5, 9]))
    at = record_at(off, club)
    junk(rng, club62, at, 0x20, 0x3C)
    for kind, w in enumerate(words, 1):
        putw(club62, at + STAFF + 2 * kind, w)
    for ident, (mult, role) in entries.items():
        staff_entry(rng, staff, offstaff, ident, mult, role)
    if table:
        role_table(rng, ds)
    return dict(ds=ds, club62=club62, rec=rec, staff=staff, offsets={'club62': off, 'rec': offs, 'staff': offstaff})


def case_021a(rng):
    manager = rng.choice([0, 1, 2, 3, 4, 0x14, 0x15, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    club = rng.choice([0, 1, 2, 5, 0xB0, 0xFF, rng.randrange(256)])
    pool = rng.sample(IDS, rng.randrange(1, 5))
    words = [rng.choice(pool + [0]) for _ in range(4)]
    entries = {i: (rng.choice(BYTES + [rng.randrange(256)]), rng.choice(BYTES + [rng.randrange(256)])) for i in pool + [0]}
    state = salaries_state(rng, manager, club, words, entries, off=random_offset(rng, True), offs=random_offset(rng), offstaff=random_offset(rng))
    return call('021A', (), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **state)


# ---- 2B23 and 2D45

def squad_state(rng, club, slots, rows, off=C62_OFF, offr=ROWS8_OFF, size=None, level=None):
    """The club record of `club` (slot words from +0, the size byte +0x32, the level +0x37) and the rows `rows` {player: byte +7} of the player table."""
    club62, rows8 = {}, {}
    at = record_at(off, club)
    junk(rng, club62, at, -2, 0x3C)          # (the word before the record too: a loop that starts one slot early reads it)
    for k, w in enumerate(list(slots) + [0] * (25 - len(slots))):          # the slot words (none beyond `slots`: zero up to the byte +0x31)
        putw(club62, at + 2 * k, w)
    if size is not None:
        put(club62, at + SIZE, size)
    if level is not None:
        put(club62, at + LEVEL, level)
    for player, v in rows.items():
        base = (offr + (player << 3)) & 0xFFFF
        junk(rng, rows8, base, 0, 8)
        put(rows8, base + 7, v)
    return dict(club62=club62, rows8=rows8, offsets={'club62': off, 'rows8': offr})


def case_2b23(rng):
    """`2B23(club, position)`: the squad's first `size` slots, the rows' byte +7 (the position), the quota `DS:0362 + position`."""
    club = rng.choice([0, 1, 2, 5, 0xB0, 0xFF, 0x100, 0x3FFF, 0x4000, rng.randrange(65536)])
    position = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 0xFF, 0x100, 0x1FF, 0x8000, 0xFFFF, rng.randrange(65536)])
    size = rng.choice([0, 1, 2, 3, 5, 10, 14, 0x14, 0x15, 0x30, 0xFF, rng.randrange(256)])
    pool = rng.sample(IDS + [4, 5, 6, 7, 8], rng.randrange(1, 7))
    slots = [rng.choice(pool + [0]) for _ in range(256)]
    rows = {p: rng.choice([position & 0xFF, position & 0xFF, (position + 1) & 0xFF, 0, rng.randrange(256)]) for p in pool + [0]}
    off, offr = random_offset(rng, True), random_offset(rng)
    state = squad_state(rng, club, slots, rows, off, offr, size=size)
    count = sum(1 for k in range(size) if rows[slots[k]] == position)
    ds = {}
    for d in range(-3, 4):
        put(ds, QUOTA + position + d, rng.randrange(256))
    put(ds, QUOTA + position, max(0, min(255, count + rng.choice([-2, -1, 0, 0, 1, 2]))))
    return call('2B23', (club, position), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **state)


def case_2d45(rng):
    """`2D45(club)`: the 20 slot words of the club, the keepers among them (the rows' byte +7 is 0), the level (signed byte +0x37) and `DS:0370 + level`."""
    club = rng.choice([0, 1, 2, 5, 0xB0, 0xFF, 0x100, 0x3FFF, 0x4000, rng.randrange(65536)])
    level = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    pool = rng.sample(IDS + [4, 5, 6, 7, 8], rng.randrange(1, 7))
    slots = [rng.choice(pool + [0, 0]) for _ in range(20)] + [rng.choice(pool) for _ in range(5)]
    rows = {p: rng.choice([0, 0, 1, 2, 5, rng.randrange(256)]) for p in pool + [0]}
    off, offr = random_offset(rng, True), random_offset(rng)
    state = squad_state(rng, club, slots, rows, off, offr, level=level)
    count = sum(1 for k in range(20) if slots[k] and rows[slots[k]] == 0)
    ds = {}
    for d in range(-3, 4):
        put(ds, KEEPERS + sext8(level) + d, rng.randrange(256))
    put(ds, KEEPERS + sext8(level), max(0, min(255, count + rng.choice([-2, -1, 0, 0, 1, 2]))))
    return call('2D45', (club,), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **state)


# ---- 3B6B

def young_script(plan, pre=None, post=None):
    """The script of a call of `3B6B`: `pre` {'49D7': answer, '052F': answer} (before the loop), then one dict of `plan` for each pass of the loop: 'key' (the byte DS:DE88 `099B` leaves), 'poke' (the byte
    `0EC4` steps), 'key2' (the byte `0EC4` leaves in DS:DE88), 'ask' (the answer of `0098`), 'ans' {callee: answer} (and 'dx' the DX `483C` leaves); `post` {callee: answer} for the calls after the accept."""
    q = {name: [] for name in YOUNG}
    pre, post = pre or {}, post or {}
    q['1B55:49D7'].append(pre.get('49D7', 0))
    q['232A:052F'].append(pre.get('052F', 0))
    for p in plan:
        x = p.get('ans', {})
        q['0AB9:95B3'].append(x.get('95B3', 0))
        q['232A:052F'].append(x.get('052F', 0))
        q['1B55:724A'].append(x.get('724A', 0))
        q['1B55:44DC'].append(x.get('44DC', 0))
        q['232A:041B'].append(x.get('041B', 0))
        q['1B55:483C'].append((x.get('483C', 0), {'dx': p['dx']} if 'dx' in p else {}))
        q['232A:07C9'].append(x.get('07C9', 0))
        q['232A:041B'].append(x.get('041B2', 0))
        q['26C9:0A12'].append(x.get('0A12', 0))
        q['232A:099B'].append((x.get('099B', 0), {'ds': {KEY: p['key']}} if p['key'] is not None else {}))
        if p['key'] != 1:
            effects = {}
            if p.get('poke') is not None:
                effects['poke'] = p['poke']
            if p.get('key2') is not None:
                effects['ds'] = {KEY: p['key2']}
            q['232A:0EC4'].append((x.get('0EC4', 0), effects))
            if p.get('key2', p['key']) == 2:
                q['232A:0098'].append(p.get('ask', 0))
    q['232A:052F'] += [post.get('052F1', 0), post.get('052F2', 0)]
    q['232A:099B'].append(post.get('099B', 0))
    return q


def young_state(rng, player, row4, off8=ROWS8_OFF, off15=ROWS15_OFF, script=None, strings=True, ds=None, row6=None):
    """The state of a call of `3B6B(player)`: the player's 8-byte row (byte +4 `row4`, +6) and 15-byte row."""
    ds, rows8, rows15 = dict(ds or {}), {}, {}
    at8 = (off8 + (player << 3)) & 0xFFFF
    junk(rng, rows8, at8, 0, 8)
    put(rows8, at8 + 4, row4)
    if row6 is not None:
        put(rows8, at8 + 6, row6)
    at15 = (off15 + 15 * player) & 0xFFFF
    junk(rng, rows15, at15, 0, 15)
    if strings:
        for d in range(8):
            put(ds, STRINGS + d, rng.randrange(256))
    return dict(ds=ds, rows8=rows8, rows15=rows15, offsets={'rows8': off8, 'rows15': off15}, script=script or {})


def case_3b6b(rng):
    """`3B6B(player)`: the passes of the key loop (the keys, the steps, the confirmations), the answers and effects of the stubs."""
    player = rng.choice(IDS + [4, 5, 100, rng.randrange(65536)])
    passes = rng.choice([1, 1, 2, 3, 4])
    plan = []
    for i in range(passes):
        last = i == passes - 1
        x = {name: rng.choice(ANSWERS) for name in ('95B3', '052F', '724A', '44DC', '041B', '483C', '07C9', '041B2', '0A12', '099B', '0EC4')}
        p = {'ans': x, 'poke': rng.choice([None, None, 0, 1, 0x14, 0x3F, 0x40, 0xFF, rng.randrange(256)]), 'dx': rng.choice([0, 1, 0x1234, 0xFFFF, rng.randrange(65536)])}
        if rng.random() < .6:
            del p['dx']
        if last:
            if rng.random() < .3:
                p['key'] = 1
            else:
                p['key'] = rng.choice([2, 2, 3, 5, 6, 0xD, 0])
                if p['key'] != 2:
                    p['key2'] = 2
                p['ask'] = rng.choice([0, 0x100, 0x2300, 0xFF00])
        else:
            p['key'] = rng.choice([5, 6, 0xD, 0xD, 3, 0, 0xFF, 0x0A, 2, 2])
            if p['key'] != 2 and rng.random() < .2:
                p['key2'] = 2
            elif p['key'] != 2 and rng.random() < .2:
                p['key2'] = rng.choice([5, 6, 0xD, 3, 0x0A])
            if p.get('key2', p['key']) == 2:
                p['ask'] = rng.choice([1, 0xFF, 0x1234, 0x0101])
        plan.append(p)
    row4 = rng.choice([0, 5, 0x14, 0x3F, 0x40, 0xFF, rng.randrange(256)])
    pre = {'49D7': rng.choice(ANSWERS), '052F': rng.choice(ANSWERS)}
    off8, off15 = random_offset(rng), random_offset(rng)
    at8 = (off8 + (player << 3)) & 0xFFFF
    if rng.random() < .25:
        pre['49D7'] = (pre['49D7'], {'regions': {'rows8': {(at8 + 4) & 0xFFFF: rng.randrange(256)}}})
    if rng.random() < .25:
        plan[0]['ans']['052F'] = (plan[0]['ans']['052F'], {'regions': {'rows8': {(at8 + 6) & 0xFFFF: rng.randrange(256)}}})
    alt = None
    if rng.random() < .2:          # a callee moves the pointer `DS:D7BA` to another table: the next pass reads byte +6 of the row there (the pointer is read again at each pass)
        alt = random_offset(rng)
        plan[0]['ans']['95B3'] = (plan[0]['ans']['95B3'], {'ds': {ROWS8P: alt & 0xFF, ROWS8P + 1: alt >> 8}})
    post = {'052F1': rng.choice(ANSWERS), '052F2': rng.choice(ANSWERS), '099B': rng.choice(ANSWERS)}
    ds = {}
    ds[FLAG] = rng.choice([0, 1, 7])
    ds[KEY] = rng.randrange(256)
    state = young_state(rng, player, row4, off8, off15, young_script(plan, pre, post), ds=ds, row6=rng.randrange(256))
    if alt is not None:
        junk(rng, state['rows8'], alt + (player << 3), 0, 8)
    return call('3B6B', (player,), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **state)


CASES = {'021A': case_021a, '01DF': case_01df, '2B23': case_2b23, '2D45': case_2d45, '3B6B': case_3b6b}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def n01(claim, ident, mult, role, table=None, off=STAFF_OFF, seed=5, **kw):
    """`01DF(ident)`: the entry's multiplier byte (+2) and role byte (+3), the role table cells `table` {role byte (signed): value}."""
    rng = random.Random(seed)
    ds, staff = {}, {}
    role_table(rng, ds)
    for r, v in (table or {}).items():
        put(ds, ROLES + r, v)
    staff_entry(rng, staff, off, ident, mult, role)
    nm(claim, '01DF', (ident,), ds=ds, offsets={'staff': off}, staff=staff, **kw)


n01('01DF: the cost per game is the role table byte `DS:02DC + role` times the multiplier byte (+2 of the entry): 7 * 12 = 84 in AX, DX = 0, the frame holds the multiplier [bp-6], the product [bp-4] and 0 [bp-2]',
    3, 12, 2, table={2: 7})
n01('01DF: the entry is 4 bytes at `4 * id` from the staff pointer: id 1 is at +4 (id 0, at the pointer, is a valid entry)', 1, 5, 1, table={1: 9})
n01('01DF: id 0 reads the entry at the pointer itself', 0, 5, 1, table={1: 9})
n01('01DF: the role byte is signed: 0x80 reads `DS:025C` (02DC - 128), 0xFF reads `DS:02DB`, 0x7F reads `DS:035B`', 2, 4, 0x80, table={-128: 0x21, -1: 0x22, 127: 0x23})
n01('01DF: role 0xFF (-1): `DS:02DB`', 2, 4, 0xFF, table={-128: 0x21, -1: 0x22, 127: 0x23})
n01('01DF: role 0x7F (127): `DS:035B`', 2, 4, 0x7F, table={-128: 0x21, -1: 0x22, 127: 0x23})
n01('01DF: the product is a full unsigned word: 255 * 255 = 0xFE01 (both bytes unsigned, DX := 0)', 2, 0xFF, 3, table={3: 0xFF})
n01('01DF: a zero multiplier gives 0', 2, 0, 3, table={3: 0xFF})
n01('01DF: a zero role byte gives 0', 2, 9, 3, table={3: 0})
n01('01DF: the id is shifted left by two as a word: 0x4000 reads the entry at the pointer (0), 0x4001 the entry 1', 0x4001, 6, 1, table={1: 5})
n01('01DF: id 0x4000 wraps to the entry 0', 0x4000, 6, 1, table={1: 5})
n01('01DF: id 0xFFFF wraps to the entry at pointer - 4', 0xFFFF, 6, 1, table={1: 5})
n01('01DF: the staff pointer at 0xFFFE: the entry bytes (+2, +3) wrap in the 64 KiB region', 1, 6, 1, table={1: 5}, off=0xFFFE)
n01('01DF: AX at the entry is not used', 1, 6, 1, table={1: 5}, ax=0x1234)


def n21(claim, manager, club, words, entries, table=None, seed=5, state_kw=None, **kw):
    """`021A()`: the role table cells are all 2 but those of `table` {role byte (signed): value}."""
    rng = random.Random(seed)
    state = salaries_state(rng, manager, club, words, entries, table=False, **(state_kw or {}))
    for r in range(-128, 128):
        put(state['ds'], ROLES + r, (table or {}).get(r, 2))
    nm(claim, '021A', (), **state, **kw)


n21('021A: the sum of `01DF` over the four staff words of the club of the manager shown (byte +4 of the state record = 1): 10 + 20 + 30 + 40 = 100 (role 2 costs 2 per unit); the calls `01DF(w)` come in the order of '
    'the kinds 1 ... 4, DX = 0', 1, 5, [10, 11, 12, 13], {10: (5, 3), 11: (10, 3), 12: (15, 3), 13: (20, 3)})
n21('021A: the club is the one of the manager the byte +4 shows (DS:DCB9 + k): manager 2, club 7', 2, 7, [1, 2, 3, 4], {1: (1, 1), 2: (2, 1), 3: (3, 1), 4: (4, 1)})
n21('021A: manager 0 reads `DS:DCB9` itself (the byte +4 is 0)', 0, 7, [1, 2, 3, 4], {1: (1, 1), 2: (2, 1), 3: (3, 1), 4: (4, 1)})
n21('021A: the club of a manager is 0 (no club): the record of club 0 is the 62 bytes below the pointer and its staff words are read all the same', 1, 0, [1, 2, 3, 4], {1: (1, 1), 2: (2, 1), 3: (3, 1), 4: (4, 1)})
n21('021A: a staff word of 0 (no staff of that kind) is not skipped: `01DF(0)` is called and the entry 0 at the staff pointer is charged', 1, 5, [0, 0, 0, 0], {0: (9, 1)})
n21('021A: the sum is a word: four products of 0xFE01 wrap (4 * 0xFE01 = 0x3F804 -> 0xF804)', 1, 5, [1, 2, 3, 4], {1: (255, 1), 2: (255, 1), 3: (255, 1), 4: (255, 1)}, table={1: 255})
n21('021A: the same staff id in two kinds is charged twice', 1, 5, [3, 3, 4, 4], {3: (7, 1), 4: (9, 1)})
n21('021A: ids over 0x3FFF wrap in `01DF` (the id is shifted by two as a word): 0x4000 is the entry 0', 1, 5, [0x4000, 0x4001, 0x8000, 0xFFFF], {0: (3, 1), 1: (4, 1), 0x3FFF: (5, 1)})
n21('021A: the manager byte is read at the offset +4 of the state record, whatever its other bytes (the state record at the offset 0xFFFC: +4 wraps to the offset 0 of its region)', 3, 5, [1, 2, 3, 4], {1: (1, 1), 2: (2, 1), 3: (3, 1), 4: (4, 1)}, state_kw={'offs': 0xFFFC})


def n2b(claim, club, position, size, slots, rows, quota, off=C62_OFF, offr=ROWS8_OFF, seed=5, **kw):
    rng = random.Random(seed)
    state = squad_state(rng, club, slots, rows, off, offr, size=size)
    ds = {}
    if quota is not None:
        put(ds, QUOTA + position, quota)
    ds.update(kw.pop('ds', {}))
    nm(claim, '2B23', (club, position), ds=ds, **state, **kw)


n2b('2B23: the club\'s `size` slots (byte +0x32) are walked: three of them hold a player whose row byte +7 is the position 4: the count is 3 and the quota `DS:0362 + 4` = 4 is above it: AX = 1 '
    '(the arguments are pushed club first, the position last: `2B23(club, position)`; F190 item 7 writes them the other way round)', 5, 4, 5, [1, 2, 3, 4, 5], {1: 4, 2: 4, 3: 4, 4: 9, 5: 8}, 4)
n2b('2B23: the quota is compared strictly: a count equal to it gives 0', 5, 4, 5, [1, 2, 3, 4, 5], {1: 4, 2: 4, 3: 4, 4: 9, 5: 8}, 3)
n2b('2B23: a count above the quota gives 0', 5, 4, 5, [1, 2, 3, 4, 5], {1: 4, 2: 4, 3: 4, 4: 9, 5: 8}, 2)
n2b('2B23: a quota of 0 gives 0 even for an empty squad (0 > 0 is false)', 5, 4, 0, [], {}, 0)
n2b('2B23: a size of 0 skips the loop (`1 > 0`): the count is 0 and the quota decides; [bp-4] is not written', 5, 4, 0, [1, 2, 3], {1: 4, 2: 4, 3: 4}, 1)
n2b('2B23: an empty slot (word 0) is not skipped: the row of player 0 (at the pointer) is read and counts when its byte +7 is the position', 5, 4, 3, [0, 0, 0], {0: 4}, 3)
n2b('2B23: only the first `size` slots are walked: the 4th and 5th slots hold position 4 and are not counted', 5, 4, 3, [1, 2, 3, 4, 5], {1: 4, 2: 9, 3: 9, 4: 4, 5: 4}, 2)
n2b('2B23: the loop is a do-while to `size` (one pass for size 1)', 5, 4, 1, [1, 2], {1: 4, 2: 4}, 2)
n2b('2B23: a size above 20 walks the bytes after the 20 slots as slot words (size 0x15: the slot 21 is the word at +0x28)', 5, 4, 0x15, [1] * 20 + [7], {1: 9, 7: 4}, 1)
n2b('2B23: the position is compared as a word with the row byte: position 0x100 matches no row', 5, 0x100, 3, [1, 2, 3], {1: 0, 2: 0, 3: 0}, 1)
n2b('2B23: the quota index is the whole position word: position 0xFFFF reads `DS:0361`', 5, 0xFFFF, 2, [1, 2], {1: 0xFF, 2: 0xFF}, 1)
n2b('2B23: position 0xFF, a row byte 0xFF: matches', 5, 0xFF, 2, [1, 2], {1: 0xFF, 2: 0xFF}, 5)
n2b('2B23: the club is a word, its record at `pointer + 62 * club - 62` wraps at 16 bits: club 0x4000 (62 * 0x4000 = 0 mod 0x10000) is the record 62 bytes below the pointer, club 0\'s', 0x4000, 4, 2, [1, 2], {1: 4, 2: 4}, 3)
n2b('2B23: the club record at the pointer 0xFFC2 (club 1): its slot words wrap in the region', 1, 4, 3, [1, 2, 3], {1: 4, 2: 4, 3: 4}, 4, off=0xFFC2)
n2b('2B23: the rows are 8 bytes at `8 * player` from the player pointer (player 0x2000 is the row of player 0, the shift wraps)', 5, 4, 2, [0x2000, 0x2001], {0: 4, 1: 9}, 3)
n2b('2B23: DX and the high byte of AX are not touched (AH is cleared by `xor ah, ah`)', 5, 4, 2, [1, 2], {1: 4, 2: 4}, 9, ax=0xAB12)
n2b('2B23: the default quota table of the data segment (DS:0362 + 4 = 3)', 5, 4, 3, [1, 2, 3], {1: 4, 2: 4, 3: 4}, None)


def n2d(claim, club, level, slots, rows, keepers, off=C62_OFF, offr=ROWS8_OFF, seed=5, **kw):
    rng = random.Random(seed)
    state = squad_state(rng, club, slots, rows, off, offr, level=level)
    ds = {}
    if keepers is not None:
        put(ds, KEEPERS + sext8(level), keepers)
    ds.update(kw.pop('ds', {}))
    nm(claim, '2D45', (club,), ds=ds, **state, **kw)


n2d('2D45: the club\'s 20 slots are walked; a nonzero slot whose player has byte +7 = 0 (a goalkeeper) is counted: one keeper, `DS:0370 + level` = 2 above it: AX = 1; [bp-6] = 1, [bp-4] = 0x14',
    5, 0, [1, 2, 3, 4], {1: 0, 2: 3, 3: 5, 4: 9}, 2)
n2d('2D45: the table is compared strictly: one keeper and a table byte of 1 give 0', 5, 0, [1, 2, 3, 4], {1: 0, 2: 3, 3: 5, 4: 9}, 1)
n2d('2D45: two keepers against a table byte of 2: 0', 5, 0, [1, 2, 3, 4], {1: 0, 2: 0, 3: 5, 4: 9}, 2)
n2d('2D45: no keeper, a table byte of 0: 0 (0 > 0)', 5, 0, [2, 3], {2: 3, 3: 5}, 0)
n2d('2D45: an empty slot (word 0) is skipped, unlike `2B23`: three empty slots, no keeper, table 1: 1', 5, 0, [0, 0, 0], {0: 0}, 1)
n2d('2D45: the 20th slot is walked (the loop ends on 0x14): a keeper in it is counted (count 1, table 1: 0)', 5, 0, [3] * 19 + [1], {1: 0, 3: 4}, 1)
n2d('2D45: the 21st slot alone is not counted (the word after the 20 slots)', 5, 0, [3] * 20 + [1], {1: 0, 3: 4}, 1)
n2d('2D45: the level is a signed byte: 0x80 reads `DS:02F0` (0370 - 128)', 5, 0x80, [1], {1: 5}, 1)
n2d('2D45: level 0xFF (-1) reads `DS:036F`', 5, 0xFF, [1], {1: 5}, 1)
n2d('2D45: level 7 reads `DS:0377` (the data\'s last entry of the table, 0)', 5, 7, [1], {1: 5}, None)
n2d('2D45: level 2 of the data segment\'s table (DS:0372 = 1) with one keeper: 0', 5, 2, [1], {1: 0}, None)
n2d('2D45: level 2 with no keeper: 1', 5, 2, [1], {1: 5}, None)
n2d('2D45: the club is a word: club 0x4000 is the record at the pointer - 62 (62 * 0x4000 wraps)', 0x4000, 0, [1], {1: 0}, 3)
n2d('2D45: the record at the pointer 0xFFC2 (club 1) wraps in the region', 1, 0, [1, 2, 3], {1: 0, 2: 0, 3: 0}, 4, off=0xFFC2)
n2d('2D45: the player rows are 8 bytes at `8 * player`: the id 0x2000 is the row of player 0', 5, 0, [0x2000], {0: 0}, 2)
n2d('2D45: DX is not touched and AH is 0 whatever AX was', 5, 0, [1], {1: 0}, 3, ax=0xAB12)


def y(claim, player, row4, plan, pre=None, post=None, ds=None, ax=0xBEEF, seed=5, row6=None, **kw):
    """`3B6B(player)`: the player's row byte +4 `row4` (the value offered), the passes `plan` (young_script), `pre` and `post` the answers before the loop and after the accept."""
    rng = random.Random(seed)
    state = young_state(rng, player, row4, script=young_script(plan, pre or {}, post or {}), ds=ds, row6=row6, **kw)
    nm(claim, '3B6B', (player,), ax=ax, **state)


ESC = {'key': 1}
ACCEPT = {'key': 2, 'ask': 0}
y('3B6B: Esc (the key 1) at the first pass: the routine writes byte +0xD := 1 and byte +9 := 0x14 of the contract row, shows the screen (`49D7` and `052F` before the loop, then the 10 stubbed calls of the pass in order: `95B3`, `052F`, `724A`, `44DC`, '
  '`041B`, `483C`, `07C9`, `041B`, `0A12`, `099B`) and returns 0 ([bp-1] = 0); the answer of `49D7` (5) is the minimum [bp-3], the byte +4 of the player\'s row (0x20) the value [bp-2]', 7, 0x20, [ESC], pre={'49D7': 5})
y('3B6B: Enter (the key 2) with the value 0x20 at or above the minimum 5: `0EC4` is called (the keys step the value through its pointer), the flag is 0, `0098(0, cs, 0x3B60)` answers 0: the strings are set '
  '(`052F` twice), `099B` is called again, byte +9 := [bp-2] = 0x20 and the routine returns 1', 7, 0x20, [ACCEPT], pre={'49D7': 5})
y('3B6B: the value below the minimum (3 < 5): the flag word pushed to `0098` is 1; the answer 1 (not 0) sends the loop round again; then Esc (the original\'s `0098(flag, cs:3B60)` shows the message "Not enough" (the Pascal string at `06E8:3B60`) when the flag is nonzero and returns the flag byte: here the stub\'s answer)', 7, 3, [{'key': 2, 'ask': 1}, ESC], pre={'49D7': 5})
y('3B6B: the value below the minimum and `0098` answers 0: it is accepted all the same (the answer decides, the flag is only handed to it; the original\'s `0098` returns the flag byte, so this answer cannot occur there): byte +9 := 3, returns 1', 7, 3, [ACCEPT], pre={'49D7': 5})
y('3B6B: a value equal to the minimum is not below it (`jae`): the flag is 0', 7, 5, [ACCEPT], pre={'49D7': 5})
y('3B6B: the compare is unsigned: the value 0x7F against the minimum 0x80 is below it (flag 1; as signed bytes it would not be)', 7, 0x7F, [{'key': 2, 'ask': 1}, ESC], pre={'49D7': 0x80})
y('3B6B: the minimum is the low byte of the answer of `49D7` (0x1205 -> 5; the high byte is dropped): flag 0 for 5', 7, 5, [ACCEPT], pre={'49D7': 0x1205})
y('3B6B: `0EC4` steps the value through its pointer (ss:bp-2): it leaves 0x30, which is then compared and written into byte +9', 7, 0x20, [{'key': 2, 'ask': 0, 'poke': 0x30}], pre={'49D7': 0x28})
y('3B6B: `0EC4` steps the value below the minimum (0x20 -> 0x10 against 0x28): the flag is 1', 7, 0x20, [{'key': 2, 'ask': 0, 'poke': 0x10}], pre={'49D7': 0x28})
y('3B6B: the high byte of the flag word is what AX holds: `0EC4`\'s answer 0x7F00 makes the word pushed to `0098` 0x7F01 (below the minimum) or 0x7F00', 7, 3, [{'key': 2, 'ask': 0, 'ans': {'0EC4': 0x7F00}}], pre={'49D7': 5})
y('3B6B: `0EC4`\'s answer 0x7F00 and a value at the minimum: the word pushed is 0x7F00', 7, 5, [{'key': 2, 'ask': 0, 'ans': {'0EC4': 0x7F00}}], pre={'49D7': 5})
y('3B6B: only the low byte of `0098`\'s answer counts: 0x0100 is 0 (accepted), 0x0001 is not', 7, 9, [{'key': 2, 'ask': 0x0001}, {'key': 2, 'ask': 0x0100}], pre={'49D7': 5})
y('3B6B: the key 5 becomes 6 (and 6 becomes 5) before `0EC4` is called (the up and down keys are exchanged): the calls to `0EC4` list the key it is called with', 7, 9,
  [{'key': 5}, {'key': None}, {'key': 6}, {'key': None}, ESC], pre={'49D7': 5})
y('3B6B: the key 0xD toggles the byte `DS:9A2A` (0 -> 1 -> 0) before `0EC4` is called; the toggled byte is listed in the call', 7, 9, [{'key': 0xD}, {'key': 0xD}, ESC], pre={'49D7': 5}, ds={FLAG: 0})
y('3B6B: the key 0xD from a nonzero byte (7) makes it 0', 7, 9, [{'key': 0xD}, ESC], pre={'49D7': 5}, ds={FLAG: 7})
y('3B6B: any other key (3) goes to `0EC4` and round again: nothing else happens', 7, 9, [{'key': 3}, {'key': 0xFF}, {'key': 0}, ESC], pre={'49D7': 5})
y('3B6B: `0EC4` makes the key 2 (Enter at its end): the confirm follows although `099B` left another key', 7, 9, [{'key': 3, 'key2': 2, 'ask': 0}], pre={'49D7': 5})
y('3B6B: `099B` leaves Enter but `0EC4` changes the key: no confirm, round again', 7, 9, [{'key': 2, 'key2': 3}, ESC], pre={'49D7': 5})
y('3B6B: `483C` returns a long: DX and AX are pushed to `07C9` (dx first); the DX it leaves is also the routine\'s DX at the end', 7, 9, [{'key': 1, 'dx': 0x1234, 'ans': {'483C': 0x5678}}], pre={'49D7': 5})
y('3B6B: the answer of `724A` is the first word `041B` is given (after the stack words ss:di); 44DC takes the player', 7, 9, [{'key': 1, 'ans': {'724A': 0x4321, '44DC': 0x1111}}], pre={'49D7': 5})
y('3B6B: byte +6 of the player\'s row is the second word `724A` is given', 7, 9, [{'key': 1}], pre={'49D7': 5}, row6=0xA7)
y('3B6B: byte +6 is read again for each pass: `052F` of the first pass changes it', 7, 9, [{'key': 3, 'ans': {'052F': (0, {'regions': {'rows8': {(ROWS8_OFF + 7 * 8 + 6): 0x55}}})}}, ESC], pre={'49D7': 5}, row6=0xA7)
y('3B6B: `49D7` changes the player\'s byte +4 (0x20 -> 0x10): byte +9 of the contract row first took 0x20, then 0x14, and the value [bp-2] is read after the call: 0x10', 7, 0x20,
  [ACCEPT], pre={'49D7': (5, {'regions': {'rows8': {(ROWS8_OFF + 7 * 8 + 4): 0x10}}})})
y('3B6B: the player\'s row is 8 bytes at `8 * player` from `DS:D7BA` (the shift is at 16 bits: player 0x2000 is the row of player 0) and the contract row 15 bytes at `15 * player` from `DS:D7BE`', 0x2000, 0x20, [ACCEPT], pre={'49D7': 5})
y('3B6B: the contract row of the player 0x1112: `15 * 0x1112` is 0x1000E, the offset 0xE (16 bits)', 0x1112, 0x20, [ACCEPT], pre={'49D7': 5})
y('3B6B: the player 0xFFFF: the rows at the pointers - 8 and - 15', 0xFFFF, 0x20, [ACCEPT], pre={'49D7': 5})
y('3B6B: the rows at the pointers 0xFFF8 and 0xFFF1 (the row bytes wrap in their regions)', 1, 0x20, [ACCEPT], pre={'49D7': 5}, off8=0xFFF8, off15=0xFFF1)
y('3B6B: the strings and pointers handed to the callees: `052F(ds, 0x145E, ds, 0xDD5C)` before the loop, `(ds, 0x2FA4, ds, 0xDD5C)` each pass, `(ds, 0x30BE, ds, 0xDD58)` and `(ds, 0x4EDA, ds, 0xDD58)` after the accept; '
  '`0A12` gets the far pointers `DS:DD5C` and `DS:DD58` (segment then offset) and 0xFA0', 7, 9, [ACCEPT], pre={'49D7': 5}, ds={0xDD5C: 0x11, 0xDD5D: 0x22, 0xDD5E: 0x33, 0xDD5F: 0x44, 0xDD58: 0x55, 0xDD59: 0x66, 0xDD5A: 0x77, 0xDD5B: 0x88})
y('3B6B: three passes (up, down, Enter): the calls of each pass repeat in the same order', 7, 9, [{'key': 5}, {'key': 6}, {'key': 2, 'ask': 0}], pre={'49D7': 5})
y('3B6B: the answers of the screen stubs leave the high byte of AX: at the accept AX is the high byte of the last `099B` answer and the low byte 1', 7, 9, [{'key': 2, 'ask': 0}], pre={'49D7': 5}, post={'099B': 0x4200})
y('3B6B: the answers of the screen stubs: at an Esc AX is the high byte of `099B`\'s answer and the low byte 0', 7, 9, [{'key': 1, 'ans': {'099B': 0x4200}}], pre={'49D7': 5})
y('3B6B: AX at the entry is not used', 7, 9, [ESC], pre={'49D7': 5}, ax=0)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 01DF: every id against the staff pointer, every role byte against the multiplier bytes
    for ident, off in itertools.product((0, 1, 2, 0x3FFF, 0x4000, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF), (0, 1, 0x300, 0xFFFC, 0xFFFD, 0xFFFE, 0xFFFF)):
        s = random.Random(ident ^ off)
        staff = {}
        staff_entry(s, staff, off, ident, 7, 3)
        cases.append(call('01DF', (ident,), offsets={'staff': off}, staff=staff, junk=ident & 0xFF))
    for role, mult in itertools.product((0, 1, 2, 0x7F, 0x80, 0xFE, 0xFF), (0, 1, 2, 0x7F, 0x80, 0xFF)):
        s = random.Random(role ^ mult)
        staff, ds = {}, {}
        role_table(s, ds)
        staff_entry(s, staff, STAFF_OFF, 3, mult, role)
        cases.append(call('01DF', (3,), ds=ds, staff=staff, junk=role))
    for _ in range(40):
        cases.append(case_01df(rng))
    # 021A: every manager byte against the clubs, the pointers at the ends of their regions
    for manager, club in itertools.product((0, 1, 2, 3, 0x14, 0x7F, 0x80, 0xFE, 0xFF), (0, 1, 2, 0xB0, 0xFF)):
        s = random.Random(manager ^ club)
        cases.append(call('021A', (), junk=manager, **salaries_state(s, manager, club, [1, 2, 3, 4], {i: (i + 3, i) for i in (1, 2, 3, 4)})))
    for off, offs, offstaff in itertools.product((0, 2, 0x8000, 0xFFC2, 0xFFFE), (0, 0xFFFB, 0xFFFC, 0xFFFD, 0xFFFE, 0xFFFF), (0, 0xFFFC, 0xFFFF)):
        s = random.Random(off ^ offs)
        cases.append(call('021A', (), junk=1, **salaries_state(s, 1, 3, [1, 0x4000, 0xFFFF, 0], {1: (9, 1), 0: (2, 0xFF), 0x3FFF: (3, 0x80)}, off=off, offs=offs, offstaff=offstaff)))
    for _ in range(40):
        cases.append(case_021a(rng))
    # 2B23: every size against the quota (the count is the number of slots on the position), the positions, the pointers
    for size, quota in itertools.product((0, 1, 2, 3, 0x14, 0x15, 0x30, 0xFF), (0, 1, 2, 3, 4, 0xFF)):
        s = random.Random(size ^ quota)
        slots = [1, 2, 0, 1, 2, 3] * 43
        cases.append(call('2B23', (5, 4), ds={(QUOTA + 4): quota}, junk=size, **squad_state(s, 5, slots, {0: 4, 1: 4, 2: 9, 3: 4}, size=size)))
    for position, quota in itertools.product((0, 1, 4, 13, 14, 0xFF, 0x100, 0x1FF, 0x8000, 0xFFFE, 0xFFFF), (0, 1, 2, 3)):
        s = random.Random(position ^ quota)
        cases.append(call('2B23', (5, position), ds={(QUOTA + position) & 0xFFFF: quota}, junk=quota, **squad_state(s, 5, [1, 2, 3], {1: position & 0xFF, 2: position & 0xFF, 3: 1}, size=3)))
    for club, off, offr in itertools.product((0, 1, 0x100, 0x3FFF, 0x4000, 0xFFFF), (0, 2, 0xFFC2, 0xFFFE), (0, 0xFFF8, 0xFFFF)):
        s = random.Random(club ^ off)
        cases.append(call('2B23', (club, 4), ds={QUOTA + 4: 2}, junk=1, **squad_state(s, club, [1, 0x2000, 0x1FFF, 0xFFFF], {1: 4, 0: 4, 0x1FFF: 4, 0xFFFF: 4}, off=off, offr=offr, size=4)))
    for _ in range(40):
        cases.append(case_2b23(rng))
    # 2D45: every level against the keepers' count, the clubs and pointers
    for level, keepers in itertools.product((0, 1, 2, 7, 0x7F, 0x80, 0xFE, 0xFF), (0, 1, 2, 3)):
        s = random.Random(level ^ keepers)
        cases.append(call('2D45', (5,), ds={(KEEPERS + sext8(level)) & 0xFFFF: keepers}, junk=level, **squad_state(s, 5, [1, 2, 0, 1, 3], {1: 0, 2: 0, 3: 5}, level=level)))
    for n in (0, 1, 2, 19, 20, 21, 25):
        s = random.Random(n)
        cases.append(call('2D45', (5,), ds={KEEPERS: 3}, junk=n, **squad_state(s, 5, [1] * n + [2] * 5, {1: 0, 2: 9}, level=0)))
        cases.append(call('2D45', (5,), ds={KEEPERS: 3}, junk=n, **squad_state(s, 5, [0] * n + [1] * 5, {0: 0, 1: 0}, level=0)))
    for club, off, offr in itertools.product((0, 1, 0x100, 0x3FFF, 0x4000, 0xFFFF), (0, 2, 0xFFC2, 0xFFFE), (0, 0xFFF8, 0xFFFF)):
        s = random.Random(club ^ off)
        cases.append(call('2D45', (club,), ds={KEEPERS: 3}, junk=1, **squad_state(s, club, [1, 0x2000, 0x1FFF, 0xFFFF], {1: 0, 0: 0, 0x1FFF: 0, 0xFFFF: 0}, off=off, offr=offr, level=0)))
    for _ in range(40):
        cases.append(case_2d45(rng))
    # 3B6B: the value against the minimum, the keys, the players and pointers
    for value, low in itertools.product((0, 1, 5, 0x7F, 0x80, 0xFF), (0, 1, 5, 0x7F, 0x80, 0xFF)):
        s = random.Random(value ^ low)
        cases.append(call('3B6B', (7,), junk=value, **young_state(s, 7, value, script=young_script([ACCEPT], {'49D7': low}))))
    for key in range(0, 16):
        s = random.Random(key)
        cases.append(call('3B6B', (7,), junk=key, **young_state(s, 7, 9, script=young_script([{'key': key, 'key2': 2, 'ask': 0}] if key != 1 else [ESC], {'49D7': 5}), ds={FLAG: key & 1})))
    for player, off8, off15 in itertools.product((0, 1, 0x1112, 0x2000, 0x2001, 0x7FFF, 0x8000, 0xFFFF), (0, 0xFFF8, 0xFFFF), (0, 0xFFF1, 0xFFFF)):
        s = random.Random(player ^ off8)
        cases.append(call('3B6B', (player,), junk=1, **young_state(s, player, 0x20, off8, off15, young_script([ACCEPT], {'49D7': 9}))))
    for _ in range(60):
        cases.append(case_3b6b(rng))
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
    return {'task': 'T484', 'what': 'the answer (AX and DX), the calls to the stubbed callees and to the real callee (names and the words read, in order) and the bytes written (data segment, regions, '
                                    'the routine\'s frame) by 06E8:01DF, 021A, 2B23, 2D45 and 3B6B run as machine code from the listing bytes',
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
    print(f'T484 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
