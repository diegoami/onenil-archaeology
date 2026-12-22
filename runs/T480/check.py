#!/usr/bin/env python3
"""T480: three competition routines, read as machine code: `01EF:4305` (the pass of the league order: neighbours with equal points swap by the signed low byte of the goal difference, then by the goals for),
`01EF:4450` (the league order of the five groups of 16: `4227` the quicksort on the points and `4305` on each, then the places into the club records) and `01EF:4ACD` (the weekly cup handler: the dispatch on the
class byte of the week); `01EF:4227` and `24BC:0203` (the swap) run for real inside them: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (the callees of
`4ACD` are stubs with scripted answers and effects).

    python3 runs/T480/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls, the data segment, the regions, the stack) and the record
    python3 runs/T480/check.py --record      write competitions-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't480_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'competitions-r0001.json'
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
    are pushed; a real callee's frame lies below the routine's own and is dead)."""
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
ROWS, CLUB62, STATE = 0xD7C6, 0xD7C2, 0xD7D2
INDEX, MANAGERS, CLASSES = 0xD7D5, 0xDCB9, 0xA26A
POINTS, GOALS_FOR, GOALS_AGAINST, PLACE, LEVEL = 1, 8, 10, 0x36, 0x37
ROWS_OFF, C62_OFF, REC_OFF = 0x40, 0x80, 0x200            # the offsets the data segment's far pointers hold by default
PTS_SETS = [[0], [3], [3, 4], [1, 2, 3], [0, 255], [1, 0x80, 0xFF, 2], [7, 7, 8]]
GF_POOL = [0, 1, 2, 3, 5, 40, 0x7F, 0x80, 0xFF, 0x100, 0x101, 0x17F, 0x180, 0x8000, 0xFFFF]
GD_POOL = [0, 0, 1, -1, 2, -2, 5, 127, 128, -127, -128, -129, 129, 255, 256, 257, -256, 0x7F00, -0x7F00]
WEEKS = [0, 1, 7, 8, 9, 0x0D, 0x0E, 0x0F, 0x13, 0x14, 0x15, 0x1C, 0x1D, 0x1E, 0x2F, 0x30, 0x31, 0x38, 0x39, 0x3A, 0x3F, 0x40, 0xFF]
ANSWERS = [0, 1, 0x100, 0x101, 0x1234, 0xFF00, 0xFFFF, 0x7F80]
STUBS_4ACD = ORACLE.HANDLER_STUBS


def put(table, at, value):
    table[at & 0xFFFF] = value & 0xFF


def putw(table, at, value):
    put(table, at, value)
    put(table, at + 1, value >> 8)


def junk(rng, table, at, low, high):
    """Nonzero junk in the bytes `at + low ... at + high - 1` (so that a read or a write at a wrong place shows)."""
    for d in range(low, high):
        put(table, at + d, rng.randrange(1, 256))


def record_at(off, club, size=62):
    """The offset of the record of `club` (the first club is at the pointer `off`)."""
    return (off + size * club - size) & 0xFFFF


def random_offset(rng):
    return rng.choice(OFFSETS + [rng.randrange(65536)])


def set_row(rng, table, off, club, points, goals_for, goals_against):
    at = record_at(off, club, 12)
    junk(rng, table, at, 0, 12)
    put(table, at + POINTS, points)
    putw(table, at + GOALS_FOR, goals_for)
    putw(table, at + GOALS_AGAINST, goals_against)


def random_rows(rng, clubs, off):
    """The rows of `clubs`: few distinct points, goal differences that tie in the low byte (and not in the word), goals for that tie."""
    pts = rng.choice(PTS_SETS + [list(range(256))])
    table = {}
    for club in clubs:
        gf = rng.choice(GF_POOL + [rng.randrange(65536)])
        gd = rng.choice(GD_POOL + [rng.randrange(-300, 300)])
        set_row(rng, table, off, club, rng.choice(pts), gf, (gf - gd) & 0xFFFF)
    return table


def order_state(rng, lo, hi, clubs, off=None, around=3):
    """The state of a call of the order's routines: the club of each position lo - around ... hi + around (`clubs` {position: club}, else random from the pool), the rows."""
    off = random_offset(rng) if off is None else off
    pool = sorted(set(clubs.values()))
    ds = {}
    for p in range(lo - around, hi + around + 1):
        ds[(INDEX + p) & 0xFFFF] = clubs.get(p, rng.choice(pool))
    return dict(ds=ds, rows12=random_rows(rng, set(ds.values()) | {0}, off), offsets={'rows12': off})


def span_clubs(rng, lo, hi, distinct):
    pool = rng.sample(range(0, 256), (hi - lo + 1) if distinct else rng.randrange(1, 7))
    return {p: pool[k] if distinct else rng.choice(pool) for k, p in enumerate(range(lo, hi + 1))}


# ---- 4227 and 4305

def case_order(name, rng):
    lo = rng.choice([1, 1, 17, 33, 49, 65, rng.randrange(2, 60)] + ([0, 0xFFFF] if name == '4305' else []))
    span = rng.choice([0, 1, 2, 3, 5, 15, 15, rng.randrange(0, 20), -1])
    if lo == 0xFFFF:
        span = rng.choice([1, 2])
    elif lo == 0:
        span = rng.choice([0, 1, 2])
    elif lo == 1:
        span = max(span, 0)             # (a range that ends below the first position makes the scans of `4227` run down through the pointers of the data segment)
    hi = (lo + span) & 0xFFFF
    pool = rng.sample(range(0, 256), rng.choice([1, 2, 3, 5, 8, max(span + 1, 1)]))
    ds = {(lo + p + INDEX) & 0xFFFF: rng.choice(pool) for p in range(-3, max(span, 0) + 4)}
    off = random_offset(rng)
    state = dict(ds=ds, rows12=random_rows(rng, set(ds.values()) | {0}, off), offsets={'rows12': off})
    return call(name, (lo, hi, rng.choice([0, 0x1234, 0xFFFF, rng.randrange(65536)])), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **state)


# ---- 4450

def case_4450(rng):
    distinct = rng.random() < .6
    clubs = {}
    if distinct:
        pool = rng.sample(range(0, 256), 80)
        clubs = {p: pool[p - 1] for p in range(1, 81)}
    else:
        pool = rng.sample(range(0, 256), rng.randrange(1, 12))
        clubs = {p: rng.choice(pool) for p in range(1, 81)}
    off, offc = random_offset(rng), random_offset(rng)
    ds = {(INDEX + p) & 0xFFFF: rng.choice(pool) for p in range(-2, 85)}
    ds.update({(INDEX + p) & 0xFFFF: c for p, c in clubs.items()})
    club62 = {}
    for c in set(ds.values()):
        junk(rng, club62, record_at(offc, c), 0x30, 0x3C)
    return call('4450', (), ds=ds, rows12=random_rows(rng, set(ds.values()) | {0}, off), club62=club62, offsets={'rows12': off, 'club62': offc}, ax=rng.choice([0xBEEF, 0, 0x1234]),
                junk=rng.randrange(1000))


# ---- 4ACD

def managers_levels(rng, ds, club62, off):
    """The clubs of the managers 1 ... 3 (`DS:DCBA`...) and their levels."""
    clubs = rng.sample(range(0, 256), 3)
    for k in range(1, 4):
        ds[(MANAGERS + k) & 0xFFFF] = rng.choice(clubs + [0])
    for c in clubs:
        junk(rng, club62, record_at(off, c), LEVEL - 2, LEVEL + 3)
        put(club62, record_at(off, c) + LEVEL, rng.choice([0, 1, 1, 2, 3, 4, 5, 5, 6, 0x80, 0xFF, rng.randrange(256)]))
    return clubs


def handler_state(rng, week=None, kind=None, count=None):
    """The state of a call of `4ACD`: the week (byte 0 of the state record), its class byte `DS:A26A + week`, the managers, the answers and effects of the callees."""
    week = rng.choice(WEEKS + [rng.randrange(256)]) if week is None else week
    kind = rng.choice([0, 0, 1, 2, 3, 3, 4, 4, 5, 5, 5, 6, 7, 0xFF]) if kind is None else kind
    count = rng.choice([0, 1, 2, 2, 3, 4, 0xFF]) if count is None else count
    off, offs = random_offset(rng), random_offset(rng)
    ds, club62, rec = {(CLASSES + week) & 0xFFFF: kind}, {}, {}
    clubs = managers_levels(rng, ds, club62, off)
    junk(rng, rec, offs, 0, 6)
    put(rec, offs, week)
    put(rec, offs + 3, count)
    script = {name: [rng.choice(ANSWERS) for _ in range(4)] for name in STUBS_4ACD}
    if rng.random() < .5:           # a callee changes the week, the count, a class byte, a manager's club or a level: the handler reads them again
        name = rng.choice(STUBS_4ACD)
        effect = rng.choice([{'regions': {'rec': {offs & 0xFFFF: rng.choice(WEEKS)}}}, {'regions': {'rec': {(offs + 3) & 0xFFFF: rng.randrange(5)}}},
                             {'ds': {(CLASSES + rng.choice(WEEKS)) & 0xFFFF: rng.randrange(7)}}, {'ds': {(MANAGERS + rng.randrange(1, 4)) & 0xFFFF: rng.choice(clubs + [0])}},
                             {'regions': {'club62': {(record_at(off, rng.choice(clubs)) + LEVEL) & 0xFFFF: rng.randrange(8)}}}])
        script[name][rng.randrange(2)] = (rng.choice(ANSWERS), effect)
    return dict(ds=ds, club62=club62, rec=rec, offsets={'club62': off, 'rec': offs}, script=script)


def case_4acd(rng):
    return call('4ACD', (rng.choice([0, 1, 0xFFFF, rng.randrange(65536)]),), ax=rng.choice([0xBEEF, 0, 0x1234, 0xFFFF]), junk=rng.randrange(1000), **handler_state(rng))


CASES = {'4227': lambda rng: case_order('4227', rng), '4305': lambda rng: case_order('4305', rng), '4450': case_4450, '4ACD': case_4acd}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def order_rows(table, off, rows):
    """`rows` {club: (points, goals for, goals against)}."""
    for club, (p, gf, ga) in rows.items():
        set_row(random.Random(club), table, off, club, p, gf, ga)


def order_named(claim, name, rows, clubs, lo=None, hi=None, off=ROWS_OFF, link=0x1234, **kw):
    """A call of `4227`/`4305` with the clubs at the positions 1 ... (`clubs` a list) and the rows of the clubs `rows` {club: (points, goals for, goals against)}."""
    ds = {(INDEX + 1 + k) & 0xFFFF: c for k, c in enumerate(clubs)}
    ds.update(kw.pop('ds', {}))
    table = {}
    order_rows(table, off, rows)
    nm(claim, name, (1 if lo is None else lo, len(clubs) if hi is None else hi, link), ds=ds, rows12=table, offsets={'rows12': off}, **kw)


def teams(*rows):
    """Clubs 1 ... in the order given, each (points, goals for, goals against)."""
    return {k + 1: row for k, row in enumerate(rows)}


order_named('4227: the quicksort puts the points in descending order: four clubs with 1, 4, 2, 3 points end as 4, 3, 2, 1', '4227', teams((1, 0, 0), (4, 0, 0), (2, 0, 0), (3, 0, 0)), [1, 2, 3, 4])
order_named('4227: already in order: the pivot (the middle position) is found, the pairs meet on it and swap with themselves', '4227', teams((4, 0, 0), (3, 0, 0), (2, 0, 0), (1, 0, 0)), [1, 2, 3, 4])
order_named('4227: ascending input (the worst case of a middle pivot is not reached): the order reverses', '4227', teams((1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (5, 0, 0), (6, 0, 0)), [1, 2, 3, 4, 5, 6])
order_named('4227: the points are an unsigned byte: 0xFF is above 0x80 and 1 (a signed compare would put it last)', '4227', teams((1, 0, 0), (0x80, 0, 0), (0xFF, 0, 0), (0x7F, 0, 0)), [1, 2, 3, 4])
order_named('4227: equal points are reordered by the swaps (not stable): five clubs with the same points', '4227', teams((3, 1, 0), (3, 2, 0), (3, 3, 0), (3, 4, 0), (3, 5, 0)), [1, 2, 3, 4, 5])
order_named('4227: two clubs with the same points around a third: the unstable order', '4227', teams((2, 0, 0), (5, 0, 0), (2, 0, 0)), [1, 2, 3])
order_named('4227: a single position (lo = hi): the pivot is itself, nothing is called but the entry', '4227', teams((2, 0, 0), (5, 0, 0)), [1, 2], lo=2, hi=2)
order_named('4227: lo > hi (an empty range): the scans run on the neighbours, as they stand', '4227', teams((2, 0, 0), (5, 0, 0), (1, 0, 0), (7, 0, 0)), [1, 2, 3, 4], lo=3, hi=2)
order_named('4227: a part of the array: positions 2 ... 4 of 5 are sorted, 1 and 5 are not touched', '4227', teams((9, 0, 0), (1, 0, 0), (3, 0, 0), (2, 0, 0), (0, 0, 0)), [1, 2, 3, 4, 5], lo=2, hi=4)
order_named('4227: the argument pushed last (the link of the nested call) is only passed on: 0 and 0xFFFF give the same order, and the recursive calls carry it', '4227',
            teams((1, 0, 0), (4, 0, 0), (2, 0, 0), (3, 0, 0), (5, 0, 0), (0, 0, 0)), [1, 2, 3, 4, 5, 6], link=0xFFFF)
order_named('4227: sixteen clubs (a division): a mix of points with ties', '4227', {c: (p, 0, 0) for c, p in zip(range(1, 17), [5, 3, 5, 9, 1, 3, 9, 0, 7, 7, 2, 2, 8, 8, 1, 6])}, list(range(1, 17)))
order_named('4227: positions above 0x8000: lo + hi overflows 16 bits, so the pivot is the middle of the wrapped sum (position 2, club 1 with 5 points, not position 0x8002): the pair in order stays and j ends at 0x8002', '4227',
            teams((5, 0, 0), (7, 0, 0), (3, 0, 0)), [], lo=0x8002, hi=0x8003, ds={(INDEX + 2) & 0xFFFF: 1, (INDEX + 0x8002) & 0xFFFF: 2, (INDEX + 0x8003) & 0xFFFF: 3})
order_named('4227: the club records are 12 bytes at the pointer 0xFFF4 (wraps in its region): points read at offset 12 club - 11', '4227', teams((1, 0, 0), (4, 0, 0), (2, 0, 0)), [1, 2, 3], off=0xFFF4)
order_named('4227: club 0 is the row 12 bytes before the pointer: a position holding club 0 reads the row below the table', '4227', {0: (9, 0, 0), 1: (2, 0, 0), 2: (5, 0, 0)}, [1, 0, 2])
order_named('4227: the club is a byte: club 255 is the row at the pointer + 12 * 255 - 12', '4227', {255: (9, 0, 0), 1: (2, 0, 0), 2: (5, 0, 0)}, [1, 255, 2])

order_named('4305: equal points, the better goal difference above: Leeds (+15) over Liverpool (+9) (F41): the pass swaps the pair', '4305', teams((30, 40, 31), (30, 40, 25)), [1, 2])
order_named('4305: the better goal difference is already above: no swap', '4305', teams((30, 40, 25), (30, 40, 31)), [1, 2])
order_named('4305: different points: nothing is compared further (the better goal difference below stays below)', '4305', teams((30, 60, 10), (31, 10, 60)), [1, 2])
order_named('4305: different points, the better points below: the pass does not swap (the quicksort does that)', '4305', teams((30, 0, 0), (31, 0, 0)), [1, 2])
order_named('4305: the goal difference is the signed low byte: +130 counts as -126, so a club with +100 goes above a club with +130', '4305', teams((5, 130, 0), (5, 100, 0)), [1, 2])
order_named('4305: -130 counts as +126: it goes above -100', '4305', teams((5, 0, 130), (5, 0, 100)), [1, 2])
order_named('4305: goal differences that differ by 256 are equal in the low byte: the goals for decide', '4305', teams((5, 300, 44), (5, 400, 144)), [1, 2])
order_named('4305: equal low bytes, the first has more goals for: no swap', '4305', teams((5, 400, 144), (5, 300, 44)), [1, 2])
order_named('4305: equal low bytes and equal goals for: no swap (strictly greater)', '4305', teams((5, 300, 44), (5, 300, 44)), [1, 2])
order_named('4305: the goals for are unsigned 16 bits: 0x8000 is above 0x7FFF (the differences equal)', '4305', teams((5, 0x7FFF, 0x7F00), (5, 0x8000, 0x8101)), [1, 2])
order_named('4305: the goals for compare as words, not bytes: 0x0100 above 0x00FF (equal differences 0)', '4305', teams((5, 0xFF, 0xFF), (5, 0x100, 0x100)), [1, 2])
order_named('4305: the goals-for word 0xFFFF above 1', '4305', teams((5, 1, 1), (5, 0xFFFF, 0xFFFF)), [1, 2])
order_named('4305: the differences 0x80, 0x7F, 0xFF are -128, +127, -1 (signed bytes): the bubble sort puts +127 first, then -1, then -128', '4305', teams((5, 0x80, 0), (5, 0x7F, 0), (5, 0xFF, 0)), [1, 2, 3])
order_named('4305: three equal-points clubs, the best last: the pass carries it up to the first slot (j from hi down to i)', '4305', teams((5, 1, 0), (5, 2, 0), (5, 9, 0)), [1, 2, 3])
order_named('4305: four clubs in reverse goal difference order: the complete bubble sort', '4305', teams((5, 1, 0), (5, 2, 0), (5, 3, 0), (5, 4, 0)), [1, 2, 3, 4])
order_named('4305: a block of equal points between two others: only the block is ordered', '4305', teams((9, 0, 0), (5, 1, 0), (5, 3, 0), (5, 2, 0), (1, 0, 0)), [1, 2, 3, 4, 5])
order_named('4305: a part of the array (positions 2 ... 3): the first slot is not compared with the second (the pairs j - 1 >= lo)', '4305', teams((5, 1, 0), (5, 2, 0), (5, 3, 0)), [1, 2, 3], lo=2, hi=3)
order_named('4305: lo = hi: nothing to do, AX = lo + 1', '4305', teams((5, 1, 0), (5, 2, 0)), [1, 2], lo=1, hi=1)
order_named('4305: lo > hi: nothing to do, AX = lo + 1', '4305', teams((5, 1, 0), (5, 2, 0)), [1, 2], lo=2, hi=1)
order_named('4305: lo = 0xFFFF and hi = 0: lo + 1 wraps to 0, the pass runs over the slots 0xFFFF and 0', '4305', teams((5, 1, 0), (5, 2, 0)), [1, 2], lo=0xFFFF, hi=0,
            ds={(INDEX + 0xFFFF) & 0xFFFF: 1, INDEX & 0xFFFF: 2})
order_named('4305: sixteen clubs of equal points and distinct differences in reverse', '4305', {c: (5, 20 - c, 0) for c in range(1, 17)}, list(range(1, 17)))
order_named('4305: the same club in two slots: nothing to swap that changes the array', '4305', teams((5, 1, 0), (5, 2, 0)), [1, 1, 2, 2])
order_named('4305: the rows at the pointer 0xFFF4: the second row wraps in its region', '4305', teams((5, 1, 0), (5, 2, 0)), [1, 2], off=0xFFF4)
order_named('4305: the argument pushed last is not used', '4305', teams((5, 1, 0), (5, 2, 0)), [1, 2], link=0)
order_named('4305: DX at the end is the high byte of the last compared club\'s goals against with the low byte of its goal difference (the `mov dl, al`)', '4305',
            teams((5, 0x1234, 0x0F01), (5, 0x1234, 0x0F00)), [1, 2])
order_named('4305: club 0 compared with club 1: the row below the table is read (equal points)', '4305', {0: (5, 9, 0), 1: (5, 2, 0)}, [1, 0])

# ---- 4450


def division_state(points=None, clubs=None, off=ROWS_OFF, offc=C62_OFF, rows=None, ds=None, club62=None):
    """A call of `4450()`: the positions 1 ... 80 hold `clubs` (default club = position), the rows `points` {club: (points, gf, ga)} (default all clubs 5 points)."""
    clubs = list(range(1, 81)) if clubs is None else clubs
    ds = dict(ds or {})
    for k, c in enumerate(clubs):
        ds[(INDEX + 1 + k) & 0xFFFF] = c
    table = {}
    for c in set(clubs) | {0}:
        set_row(random.Random(c), table, off, c, 5, 0, 0)
    order_rows(table, off, points or {})
    club62 = dict(club62 or {})
    for c in set(clubs):
        for d in (PLACE - 1, PLACE, PLACE + 1):
            put(club62, record_at(offc, c) + d, 0x77)
    return dict(ds=ds, rows12=table, club62=club62, offsets={'rows12': off, 'club62': offc})


def n4450(claim, *a, **kw):
    nm(claim, '4450', (), **division_state(*a, **kw))


n4450('4450: eighty equal clubs (all points 5, no goals): the order is the quicksort\'s on equal keys, the places 1 ... 16 are written to each club of each division')
n4450('4450: points 1 ... 80 in position order: each division is sorted descending on its own, the clubs of the other divisions are not moved', points={c: (c, 0, 0) for c in range(1, 81)})
n4450('4450: points descending by position: already in order', points={c: (200 - c, 0, 0) for c in range(1, 81)})
n4450('4450: equal points everywhere, the goal differences ascending in position order: the pass reverses each division', points={c: (7, c % 16 + 1, 0) for c in range(1, 81)})
n4450('4450: ties on points and goal difference, goals for decide', points={c: (7, 100 + (c * 7) % 16, 100) for c in range(1, 81)})
n4450('4450: a club with the same number twice (position 1 and 2): its place is written twice, the last write stays', clubs=[5, 5] + list(range(3, 81)))
n4450('4450: club 0 in the list: its record is the 62 bytes before the pointer', clubs=[0] + list(range(2, 81)))
n4450('4450: club 255 in the list: its record is at the pointer + 62 * 255 - 62', clubs=[255] + list(range(2, 81)))
n4450('4450: the club records at the pointer 0xFFC2 wrap in their region', offc=0xFFC2)
n4450('4450: the rows at the pointer 0xFFF4 wrap in their region', off=0xFFF4, points={c: (c % 5, 0, 0) for c in range(1, 81)})
n4450('4450: the places are bytes 1 ... 16 at +0x36 of the club records: the bytes before and after (+0x35, +0x37) stay', points={c: (c % 7, c, 0) for c in range(1, 81)})
n4450('4450: the 81st position (DS:D7D5 + 81) is not read: club 1 there is not placed', ds={INDEX + 81: 1})
n4450('4450: the real table (A division with the goal difference at the 8-bit edge: +130 against +100)', points={1: (9, 130, 0), 2: (9, 100, 0), 17: (9, 0, 130), 18: (9, 0, 100)})
n4450('4450: points as unsigned bytes (0xFF, 0x80, 0x7F, 1) in one division', points={1: (1, 0, 0), 2: (0x80, 0, 0), 3: (0xFF, 0, 0), 4: (0x7F, 0, 0)})


# ---- 4ACD

def hs(week, kind, count=2, managers=(5, 6), levels=None, script=None, ds=None, rec=None, club62=None, off=C62_OFF, offs=REC_OFF):
    """The state of a call of `4ACD`: the week (byte 0 of the state record, 0x3A is junk elsewhere), its class, the managers' clubs and levels (default 3 and 3)."""
    ds, rec, club62 = dict(ds or {}), dict(rec or {}), dict(club62 or {})
    ds[(CLASSES + week) & 0xFFFF] = kind
    for k, club in enumerate(managers):
        ds[(MANAGERS + 1 + k) & 0xFFFF] = club
    for club in set(managers) | {0}:
        put(club62, record_at(off, club) + LEVEL, (levels or {}).get(club, 3))
    for d in range(5):
        put(rec, offs + d, 0x55 + d)
    put(rec, offs, week)
    put(rec, offs + 3, count)
    return dict(ds=ds, club62=club62, rec=rec, offsets={'club62': off, 'rec': offs}, script=script or {})


def n4acd(claim, week, kind, arg=0x1234, **kw):
    nm(claim, '4ACD', (arg,), **hs(week, kind, **kw))


def fx(name, answer, effect):
    return {name: [(answer, effect)]}


def wk(week):
    return {'regions': {'rec': {REC_OFF: week}}}


n4acd('4ACD: class 1 (not a cup, not a league week): `1B55:1798(week)` is asked and, answering 0, nothing else is called; AX = the week', 0x05, 1)
n4acd('4ACD: class 1, 1798 answers 1: `01EF:41EC` sorts the groups, then the second dispatch calls nothing', 0x05, 1, script={'1B55:1798': [1]})
n4acd('4ACD: the answer of 1798 is its low byte: 0x0100 (AL = 0) does not call 41EC', 0x05, 1, script={'1B55:1798': [0x100]})
n4acd('4ACD: the answer 0x0001 (AL = 1): 41EC is called', 0x05, 1, script={'1B55:1798': [0x201]})
n4acd('4ACD: class 2 behaves as class 1 (no cup page)', 0x06, 2, script={'1B55:1798': [1]})
n4acd('4ACD: class 6 and the others above 5: nothing after the sort', 0x06, 6, script={'1B55:1798': [1]})
n4acd('4ACD: class 0xFF: nothing', 0x06, 0xFF)
n4acd('4ACD: class 0 without a human manager (byte +3 = 0): `01EF:4450` only; no `3EE3`, no `4743`; AX = the week', 0x07, 0, count=0)
n4acd('4ACD: class 0, one manager: byte +4 of the state record := 1, `3EE3(week, 1)` and `4743(0)`', 0x07, 0, count=1)
n4acd('4ACD: class 0, two managers at the same level: the first is shown, the second is not (`DS:DCBB`\'s level equals `DS:DCBA`\'s), but byte +4 is written first (2); DL = the level', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 3})
n4acd('4ACD: class 0, two managers at different levels: both are shown (byte +4 = 2 at the end); DL = the second\'s level', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4})
n4acd('4ACD: the second manager one level above the first: shown', 0x07, 0, count=2, managers=(5, 6), levels={5: 4, 6: 3})
n4acd('4ACD: levels are compared as bytes: 0x80 and 0x00 differ', 0x07, 0, count=2, managers=(5, 6), levels={5: 0, 6: 0x80})
n4acd('4ACD: the first manager has no club (DS:DCBA = 0): he is skipped (byte +4 unchanged), the second is compared with club 0\'s level', 0x07, 0, count=2, managers=(0, 6), levels={0: 3, 6: 4})
n4acd('4ACD: the second manager has no club: skipped (no call, byte +4 stays 1 from the first)', 0x07, 0, count=2, managers=(5, 0), levels={5: 3})
n4acd('4ACD: the first manager has no club and the second is compared with club 0 (equal levels): not shown', 0x07, 0, count=2, managers=(0, 6), levels={0: 3, 6: 3})
n4acd('4ACD: three managers (the count is byte +3): the third reads the table at DS:DCBC and compares DCBB with DCBA again', 0x07, 0, count=3, managers=(5, 6, 7), levels={5: 3, 6: 4, 7: 3})
n4acd('4ACD: three managers at equal levels: only the first is shown', 0x07, 0, count=3, managers=(5, 6, 7), levels={5: 3, 6: 3, 7: 3})
n4acd('4ACD: 255 managers: the loop reads the table up to DS:DDB8', 0x07, 0, count=0xFF, managers=[1 + k % 2 for k in range(0xFF)], levels={1: 3, 2: 4})
n4acd('4ACD: the count is read after `4450`: it raises it from 0 to 2 (effect), the loop runs', 0x07, 0, count=0, script=fx('01EF:4450', 0, {'regions': {'rec': {REC_OFF + 3: 2}}}))
n4acd('4ACD: the count is read once: the first `4743` raises it (+3 := 9): the loop still ends at 2', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4}, script=fx('01EF:4743', 0, {'regions': {'rec': {REC_OFF + 3: 9}}}))
n4acd('4ACD: the week is read again for the second `3EE3`: `3EE3` changes the week (class 0 stays) to 0x08', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4},
      script=fx('01EF:3EE3', 0, {'regions': {'rec': {REC_OFF: 0x08}}}), ds={CLASSES + 8: 0})
n4acd('4ACD: `4450` changes the week to a class 3 week (0x08): the second dispatch calls the cup page `15E2(8, 3, 1)`', 0x07, 0, count=0, script=fx('01EF:4450', 0, wk(0x08)), ds={CLASSES + 8: 3})
n4acd('4ACD: `4450` changes the week to 0xC8 (a byte above 0x7F) of class 3: the second dispatch reads it unsigned: `1B31(3, 1)`', 0x07, 0, count=0, script=fx('01EF:4450', 0, wk(0xC8)), ds={CLASSES + 0xC8: 3})
n4acd('4ACD: `1798` changes the week to a class 4 week: the dispatch after the sort reads the new class', 0x05, 1, script=fx('1B55:1798', 1, wk(0x17)), ds={CLASSES + 0x17: 4})
n4acd('4ACD: `4743` changes the manager\'s clubs (DS:DCBB := 0) after the first: the second is skipped', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4}, script=fx('01EF:4743', 0, {'ds': {MANAGERS + 2: 0}}))
n4acd('4ACD: `4743` makes the second manager\'s club 0xFE (a byte above 0x7F): the compare reads its record (level 3, equal to the first\'s): not shown', 0x07, 0, count=3, managers=(5, 6, 7), levels={5: 3, 6: 4, 7: 3},
      club62={record_at(C62_OFF, 0xFE) + LEVEL: 3}, script=fx('01EF:4743', 0, {'ds': {MANAGERS + 2: 0xFE}}))
n4acd('4ACD: `3EE3` changes the second manager\'s level (a record byte): the later compare sees it', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4},
      script=fx('01EF:3EE3', 0, {'regions': {'club62': {record_at(C62_OFF, 6) + LEVEL: 3}}}))
n4acd('4ACD: the state record\'s far pointer moved by a callee is not followed (the pointer is read once): the week is read from the old record', 0x07, 0, count=1,
      script=fx('01EF:4450', 0, {'ds': {STATE: 0, STATE + 1: 4}}))

n4acd('4ACD: class 3 below the week 14 (week 13): `06E8:15E2(13, 3, 1)`; AX = its answer', 0x0D, 3, script={'06E8:15E2': [0x1111]})
n4acd('4ACD: class 3 at the week 14: `06E8:1B31(3, 1)`, not 15E2', 0x0E, 3, script={'06E8:1B31': [0x2222]})
n4acd('4ACD: class 3 at the week 8 (the League Cup draw): `15E2(8, 3, 1)`', 0x08, 3)
n4acd('4ACD: class 3 above the week 14 (week 0x25): `1B31(3, 1)`', 0x25, 3)
n4acd('4ACD: class 3 at the week 0: `15E2(0, 3, 1)`', 0x00, 3)
n4acd('4ACD: class 4 below the week 29 (week 28): `15E2(28, 4, 1)`', 0x1C, 4, script={'06E8:15E2': [0x3333]})
n4acd('4ACD: class 4 at the week 29: `1B31(4, 1)`', 0x1D, 4, script={'06E8:1B31': [0x4444]})
n4acd('4ACD: class 4 at the week 23 (the FA Cup draw): `15E2(23, 4, 1)`', 0x17, 4)
n4acd('4ACD: class 4 at the week 0xFF: `1B31(4, 1)`', 0xFF, 4)
n4acd('4ACD: class 3 at the week 0x0E is not class 4\'s threshold: week 0x0E..0x1C in class 4 is a page 15E2', 0x0E, 4)
n4acd('4ACD: the class 3 test is for 3 only: class 4 at week 13 calls `15E2(13, 4, 1)`', 0x0D, 4)
n4acd('4ACD: class 5 below the week 20 (week 19): `1615(6, 1)`, `1615(7, 1)`, `1615(8, 1)`; the first word is 6, the others carry the high byte of the previous answer', 0x13, 5, script={'06E8:1615': [0x1201, 0x3402, 0x5603]})
n4acd('4ACD: class 5 at the week 20 (not 0x39): the group weeks: `1B31(6, 1)`, `1798(week)`, `1B31(7, 1)`, `1B31(8, 1)`', 0x14, 5)
n4acd('4ACD: class 5 week 0x14, the answer of 1798 is non-zero: `487C(1)` is called after it', 0x14, 5, script={'1B55:1798': [1]})
n4acd('4ACD: class 5 week 0x14: the answers 0x7F01 of 1798 (AL = 1, AH 0x7F): `487C(1)`, whose answer leaves its high byte in the next words', 0x14, 5, script={'1B55:1798': [0x7F01], '01EF:487C': [0x6600], '06E8:1B31': [0x1100, 0x2200, 0x3300]})
n4acd('4ACD: class 5 week 0x14, 1798 answers 0x0100 (AL = 0): no 487C, the next word carries AH = 1', 0x14, 5, script={'1B55:1798': [0x100], '06E8:1B31': [0x0A00, 0x0B00, 0x0C00]})
n4acd('4ACD: class 5 at the week 0x30: the kind 7 round is called (week not above 0x30)', 0x30, 5)
n4acd('4ACD: class 5 at the week 0x31: `1B31(7, 1)` is skipped: the calls are 6 and 8', 0x31, 5, script={'1B55:1798': [1], '06E8:1B31': [0x1100, 0x2200]})
n4acd('4ACD: class 5 at the week 0x38: the same (1B31 6, 1798, 487C if true, 1B31 8)', 0x38, 5, script={'1B55:1798': [0x0100]})
n4acd('4ACD: class 5 at the week 0x39 (the final): `1B31(6, 1)` only; nothing else', 0x39, 5, script={'06E8:1B31': [0x1357]})
n4acd('4ACD: class 5 at the week 0x3A: the loop again (1B31 6, 1798, 1B31 8 as 0x3A > 0x30)', 0x3A, 5)
n4acd('4ACD: class 5 at the week 0: the first loop (`1615` 6, 7, 8)', 0x00, 5)
n4acd('4ACD: class 5 at the week 0xFF: the group loop', 0xFF, 5)
n4acd('4ACD: the 1B31 word of kind 7 carries the high byte of the previous answer (1798\'s, 0x4200, when false)', 0x20, 5, script={'1B55:1798': [0x4200]})
n4acd('4ACD: the 1B31 word of kind 7 carries 487C\'s high byte (1798 true)', 0x20, 5, script={'1B55:1798': [0x4201], '01EF:487C': [0x5A00]})
n4acd('4ACD: a week of class 5 changed by `1798` to 0x45 (above 0x30) before the kind 7 test: the test reads it again', 0x20, 5, script=fx('1B55:1798', 0, wk(0x45)), ds={CLASSES + 0x45: 5})
n4acd('4ACD: `1B31(6, 1)` changes the week to 0x10 (below 0x14): the loop goes on with the new week at the 7 test', 0x31, 5, script=fx('06E8:1B31', 0, wk(0x10)), ds={CLASSES + 0x10: 5})
n4acd('4ACD: the argument pushed (the caller\'s bp) is not used', 0x08, 3, arg=0)
n4acd('4ACD: DX is the caller\'s unless the second manager is compared', 0x08, 3)
n4acd('4ACD: the class table past the 64 bytes of data: week 0x80 reads the byte DS:A2EA (the data\'s value)', 0x80, 0)
n4acd('4ACD: the state record at the pointer 0xFFFE: the week is at 0xFFFE, +3 at 0x0001, +4 at 0x0002', 0x07, 0, count=1, offs=0xFFFE)
n4acd('4ACD: the state record at the pointer 0xFFFD: byte +3 at 0, +4 at 1', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4}, offs=0xFFFD)
n4acd('4ACD: the club records at the pointer 0xFFC2 wrap in their region (the managers\' levels)', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4}, off=0xFFC2)
n4acd('4ACD: the managers\' clubs 255 and 254 (bytes)', 0x07, 0, count=2, managers=(255, 254), levels={255: 3, 254: 4})
n4acd('4ACD: the answers of the other callees are not used (class 0 ends with AX = the week)', 0x07, 0, count=2, managers=(5, 6), levels={5: 3, 6: 4}, script={'01EF:4450': [0x4444], '01EF:3EE3': [0x5555], '01EF:4743': [0x6666]})


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 4227 and 4305: every span against the keys
    for name in ('4227', '4305'):
        for span, distinct in itertools.product((0, 1, 2, 3, 4, 7, 15), (True, False)):
            lo = 1 + span
            clubs = span_clubs(rng, lo, lo + span, distinct)
            cases.append(call(name, (lo, lo + span, 0), **order_state(rng, lo, lo + span, clubs, off=rng.choice(OFFSETS)), junk=span))
        for lo, hi in (((0, 0), (0, 1), (0, 2), (0xFFFF, 0), (0xFFFF, 1), (0xFFFE, 0xFFFF)) if name == '4305' else ()) + ((5, 4), (5, 3), (5, 5), (1, 16), (17, 32), (65, 80)):
            ds = {(INDEX + lo + d) & 0xFFFF: rng.choice([1, 2, 3]) for d in range(-2, 20 if hi - lo > 3 and hi < 100 else 6)}
            off = rng.choice(OFFSETS)
            cases.append(call(name, (lo, hi, 0x55), ds=ds, rows12=random_rows(rng, {0, 1, 2, 3}, off), offsets={'rows12': off}, junk=hi & 0xFF))
        for off in OFFSETS:
            clubs = span_clubs(rng, 1, 6, True)
            cases.append(call(name, (1, 6, 7), **order_state(rng, 1, 6, clubs, off=off), junk=off & 0xFF))
        for pts, gd, gf in itertools.product((0, 1, 255), (0, 1, 0x80, 0x7F, 0xFF, 0x100, 0x17F, 0x180), (0, 1, 0x100, 0x8000, 0xFFFF)):
            table = {}
            set_row(rng, table, ROWS_OFF, 1, pts, gf, (gf - gd) & 0xFFFF)
            set_row(rng, table, ROWS_OFF, 2, pts, 5, (5 - gd // 2) & 0xFFFF)
            cases.append(call(name, (1, 2, 0), ds={INDEX + 1: 1, INDEX + 2: 2}, rows12=table, junk=gd))
            cases.append(call(name, (1, 2, 0), ds={INDEX + 1: 2, INDEX + 2: 1}, rows12=table, junk=gd + 1))
    for _ in range(30):
        cases.append(case_order('4227', rng))
        cases.append(case_order('4305', rng))
    # 4450: the same position tables against several pointers; a division in order
    for off, offc in itertools.product((0, 0x40, 0xFFF4, 0xFFFE), (0, 0x80, 0xFFC2, 0xFFFF)):
        cases.append(call('4450', (), **division_state({c: (c % 6, c % 13, 0) for c in range(1, 81)}, off=off, offc=offc), junk=off & 0xFF))
    for clubs in ([0] * 80, [255] * 80, [1 + k % 3 for k in range(80)], list(range(80, 0, -1)), [(k * 37) % 256 for k in range(80)]):
        cases.append(call('4450', (), **division_state({c: (c % 3, c % 5, c % 2) for c in set(clubs)}, clubs=clubs), junk=len(set(clubs))))
    for _ in range(30):
        cases.append(case_4450(rng))
    # 4ACD: every class against every week of the thresholds
    for kind, week in itertools.product((0, 1, 2, 3, 4, 5, 6, 0xFF), WEEKS):
        for answer in (0, 1, 0x100):
            cases.append(call('4ACD', (0,), **hs(week, kind, count=2, managers=(5, 6), levels={5: 3, 6: 4 if answer else 3}, script={'1B55:1798': [answer, answer], '01EF:487C': [0x0100 * answer]}), junk=week + answer))
    for count, club in itertools.product((0, 1, 2, 3, 0xFE, 0xFF), (0, 1, 0xFF)):
        for levels in ({1: 3, 2: 3, 0: 3, 0xFF: 3}, {1: 3, 2: 4, 0: 4, 0xFF: 5}):
            cases.append(call('4ACD', (0,), **hs(8, 0, count=count, managers=[club if k % 2 else 2 - club % 2 for k in range(count)], levels=levels), junk=count))
    for effect_stub, week in itertools.product(STUBS_4ACD, (0x08, 0x13, 0x14, 0x31, 0x39)):
        for kind, new in ((0, 0x08), (1, 0x17), (5, 0x40), (5, 0x10), (3, 0x20)):
            cases.append(call('4ACD', (0,), **hs(week, kind, script=fx(effect_stub, 1, wk(new)), ds={CLASSES + new: kind}), junk=new))
    for _ in range(60):
        cases.append(case_4acd(rng))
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
    return {'task': 'T480', 'what': 'the answer (AX and DX), the calls to the stubbed callees and to the real callee (names and the words read, in order) and the bytes written (data segment, regions, '
                                    'the routine\'s frame) by 01EF:4227, 01EF:4305, 01EF:4450 and 01EF:4ACD run as machine code from the listing bytes',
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
    print(f'T480 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
