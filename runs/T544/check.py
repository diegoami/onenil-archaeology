#!/usr/bin/env python3
"""T544: nine routines of the segment `1B55` read as machine code: `0F95`, `101E`, `167D`, `18BB`, `345A`, `34B1`, `3875`, `5CA9` and `6447`: the listing they are run from, the rules the finding states (`model.py`) and
the routines' machine code (the text printers and the other unread callees stubbed with scripted answers; the local helpers and the runtime run as machine code).

    python3 runs/T544/check.py --check       the listing (digests of the routines and of the helpers run, every instruction of the nine, the returns of the stubbed callees), the rules against the machine code on the
                                             named calls, on seeded random states and on the boundary calls (the AX where a routine returns one, the calls, the data segment, the regions), the instructions the
                                             cases execute and the record
    python3 runs/T544/check.py --record      write nine1b55-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import itertools
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't544_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'nine1b55-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
NAMES = list(ORACLE.ENTRIES)
FUZZ = {name: [(1, 120)] for name in NAMES}
FUZZ.update({'167D': [(1, 200)], '18BB': [(1, 220)], '6447': [(1, 200)]})       # {routine: [(seed, calls)]}
DS_SEG, START = ORACLE.DS_SEG, ORACLE.START
STACK_POPS = {name: count for name, _, count, _ in ORACLE.STUBS.values()}     # the words each stubbed callee pops as the model passes them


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


def text_of(read, name, address):
    return [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in read(name).splitlines() if line.startswith(address + '  ')]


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
        found = text_of(read, name, address)
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    for name, seg, address, at, text in (CALLEES if callees is None else callees):
        body = routine_lines(read(name), address)
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in (body or []) if line.startswith(at + '  ')]
        if found != [text]:
            problems.append(f'{seg}:{address} in {name}: the return {at} is {found}, not {text!r}')
        stub = ORACLE.STUBS.get((int(seg, 16), int(address, 16)))
        m = re.match(r'retf (0x[0-9a-f]+|\d+)$', text)
        if stub is None or m is None or stub[1] != int(m.group(1), 0) or stub[2] != stub[1] // 2 or STACK_POPS.get(stub[0]) != stub[2]:
            problems.append(f'{seg}:{address}: the stub {stub} does not pop what {text!r} pops')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes)

BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.initial_data())
    return bytearray(BASE[0])


def call(name, args=(), ds=None, offsets=None, script=None, junk=0, **regions):
    """A call: `ds` {address: byte}, regions by name {offset: byte} (the offsets are absolute in the region), `offsets` {region: the offset its far pointer holds}, `script` {stub: [answers]}, `junk` the seed of the
    regions' and the stack's junk."""
    spec = {'ds': dict(ds or {}), 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {})}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def place_args(ss, args):
    """Push the words `args` (in the order pushed) into the stack image from START down (the probe memoizes the oracle's own function, which would then not write into a copy)."""
    sp = START
    for word in args:
        sp -= 2
        ss[sp:sp + 2] = (word & 0xFFFF).to_bytes(2, 'little')


def build_state(name, args, spec):
    ds = base_ds()
    for at, v in spec['ds'].items():
        ds[at] = v
    used = ORACLE.ENTRIES[name][4]
    for key, at in ORACLE.POINTERS.items():
        ds[at:at + 4] = spec['offsets'].get(key, 0).to_bytes(2, 'little') + ORACLE.REGIONS[key].to_bytes(2, 'little')
    regions = {}
    for i, key in enumerate(used):
        b = bytearray(ORACLE.junk_stack(spec['junk'] + 7 * i))          # (a copy: the probe memoizes the oracle's functions and the case writes into it)
        for at, v in spec.get(key, {}).items():
            b[at & 0xFFFF] = v
        regions[key] = bytes(b)
    ss = bytearray(ORACLE.junk_stack(spec['junk']))
    place_args(ss, args)
    return {'ds': bytes(ds), 'regions': regions, 'ss': bytes(ss), 'segments': ORACLE.REGIONS}


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds'])] + [(k, old['regions'][k], new['regions'][k]) for k in old['regions']]
    for key, a, b in pairs:
        x = (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', x)]
        if d:
            out[key] = d
    return out


HELPERS = []
CACHE = {}
RETURNS = {'3875': 0xFF, '5CA9': 0xFFFF}          # the routines that return a value: the bits of AX it is in


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [the returned value or None, BP, DS]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'])
    if 'error' not in got:
        ax = got['ax'] & RETURNS[name] if name in RETURNS else None
        got = {'value': [ax, got['bp'], got['dsreg']], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, got)}
    CACHE[key] = got
    return got


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    ax, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': [ax, ORACLE.INIT['bp'], DS_SEG], 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new)}


def compare(name, args, spec, model=MODEL):
    """The problem the rule has on a call, or None."""
    want = machine(name, args, spec)
    try:
        got = rule(name, args, spec, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    want = {**want, 'calls': [list(c) for c in want['calls']]}
    if got != want:
        return f'{name}{args}: the routine answers {want["value"]} calls {want["calls"]} changed {want["diff"]}, the rule answers {got["value"]} calls {got["calls"]} changed {got["diff"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rules (`model`) against the machine code on random calls and on the named and boundary calls."""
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

LONGS = [0, 1, 9, 10, 99, 100, 999, 1000, 1001, 9999, 10000, 99999, 100000, 999999, 1000000, 999999999, 1000000000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, -1, -9, -999, -1000, -100000, -1000000]
OFFSETS = [0, 1, 2, 0x100, 0x1234, 0x7FFF, 0x8000, 0xF000, 0xFF00, 0xFFF0, 0xFFFF]
B, W, DW = lambda v: v & 0xFF, lambda v: v & 0xFFFF, lambda v: v & 0xFFFFFFFF


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def long_value(rng):
    return DW(rng.choice(LONGS + [rng.randrange(-2000000000, 2000000000), rng.randrange(-5000, 5000)]))


def words(value):
    return value >> 16, value & 0xFFFF


def offset(rng, safe=False):
    return rng.randrange(0x100, 0x8000) if safe else rng.choice(OFFSETS + [rng.randrange(65536)])


def case_0f95(rng, value=None, off=None):
    value = long_value(rng) if value is None else DW(value)
    off = offset(rng) if off is None else off
    return call('0F95', (ORACLE.REGIONS['buf'], off, *words(value)), junk=rng.randrange(1000))


def case_101e(rng, value=None, column=None):
    value = long_value(rng) if value is None else DW(value)
    column = rng.choice([0, 1, 2, 3, 0x14, 0x36, 0x50, 0xFFFF, 0x8000, rng.randrange(65536)]) if column is None else column
    row = rng.choice([1, 5, 0x19, 0x100, 0x1FF, rng.randrange(65536)])
    ds = {0xDD64: rng.randrange(256), 0xDD65: rng.randrange(256), 0xF20: rng.randrange(256), 0xF21: rng.randrange(256)}
    return call('101E', (*words(value), row, column), ds=ds, junk=rng.randrange(1000))


# ---- the calendar, the scores, the names

def name_cells(rng, base, clubs):
    cells = {}
    for club in clubs:
        n = rng.randrange(0, 16)
        put(cells, base + 16 * club - 16, n)
        for i in range(n):
            put(cells, base + 16 * club - 15 + i, rng.randrange(32, 127))
    return cells


def entry_cells(cells, base, club, week, kind=None, opp=None, state=None):
    at = base + 0xAE * club + 3 * week - 0xB1
    for k, v in enumerate((kind, opp, state)):
        if v is not None:
            put(cells, at + k, v)


SCORES = [0x00, 0x11, 0x21, 0x12, 0x33, 0xF0, 0x0F, 0xFF, 0x9A, 0xA9, 0x88, 0x40, 0x04]
NIBBLES = [0, 1, 2, 3, 7, 8, 9, 15]


def fixture_case(rng, name, club=None, week=None, state=None, opp=None, flag=None, fstate=None, score=None, ostate=None):
    """A case for `167D` (no `flag`) or `18BB`: the calendar entry of the club and its week (and of the flag week), the opponents' entries and the scores."""
    offs = {key: offset(rng) for key in ('cal', 'score', 'names')}
    club = rng.choice([0, 1, 2, 80, 176, 200] + [rng.randrange(1, 177)]) if club is None else club
    week = rng.choice([1, 2, 20, 57, 58, rng.randrange(1, 59)]) if week is None else week
    flag = rng.choice([1, 22, 33, 58, week, rng.randrange(1, 59)]) if flag is None else flag
    opp = rng.choice([0, 1, 2, 5, 80, 176, rng.randrange(1, 177)]) if opp is None else opp
    state = (rng.choice(NIBBLES) << 4 | rng.randrange(16)) if state is None else state
    fstate = (rng.choice(NIBBLES) << 4 | rng.randrange(16)) if fstate is None else fstate
    ostate = (rng.choice([8, 8, 0, 2, 15]) << 4 | rng.randrange(16)) if ostate is None else ostate
    cal, sc = {}, {}
    entry_cells(cal, offs['cal'], opp, week, state=ostate)
    entry_cells(cal, offs['cal'], opp, flag, state=rng.choice([8, 8, 0, 2]) << 4)
    entry_cells(cal, offs['cal'], club, flag, state=fstate)
    entry_cells(cal, offs['cal'], club, week, kind=rng.randrange(256), opp=opp, state=state)
    first = rng.choice(SCORES + [rng.randrange(256)]) if score is None else score
    put(sc, offs['score'] + 0x3A * club + week - 0x3B, first)
    put(sc, offs['score'] + 0x3A * club + flag - 0x3B, rng.choice(SCORES + [rng.randrange(256)]) if flag != week else first)
    put(sc, offs['score'] + 0x3A * opp + flag - 0x3B, rng.choice(SCORES + [rng.randrange(256)]))
    names = name_cells(rng, offs['names'], [c for c in (club, opp) if c])
    script = {'1B55:0EA2': [rng.randrange(65536) for _ in range(3)]}
    ds = {0xDD64: rng.randrange(256), 0xDD65: rng.randrange(256), 0xFE0: rng.randrange(256), 0xFE1: rng.randrange(256)}
    row, column = rng.choice([0, 1, 5, 6, 21, 0xFF, 0x100, 0xFFFF, rng.randrange(65536)]), rng.choice([0, 1, 4, 19, 59, 0xFFFF, rng.randrange(65536)])
    kw = dict(ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), cal=cal, score=sc)
    if name == '167D':
        return call(name, (club, week, row, column), names=names, **kw)
    at = rng.choice([0, 1, 0x100, 0x7FFE, 0xFFFC, rng.randrange(0, 0xFFFE)])
    cells = {}
    put(cells, at, row, 2)
    return call(name, (club, week, flag, ORACLE.REGIONS['buf'], at, column), buf=cells, **kw)


def case_167d(rng):
    return fixture_case(rng, '167D')


def case_18bb(rng):
    return fixture_case(rng, '18BB')


def case_345a(rng, view=None):
    view = rng.choice([0, 1, 1, 2, 2, 3, 3, 4, 0x81, 0x102]) & 0xFF if view is None else view
    return call('345A', (rng.randrange(65536), rng.choice([0, 1, 0x80, 0x100, 0xFFFF, rng.randrange(65536)])), ds={0xD90: view}, junk=rng.randrange(1000))


def case_34b1(rng, club=None, opp=None, kind=None, asked=None, money=None, manager=None, prize=None):
    offs = {'cal': offset(rng), 'fin': offset(rng, safe=True)}
    manager = rng.choice([1, 2, 3, 4, 0, 0x101]) if manager is None else manager
    club = rng.choice([0, 1, 7, 80, 176, 200]) if club is None else club
    week = rng.choice([1, 20, 58, rng.randrange(1, 59)])
    opp = rng.choice([0, 1, 2, 80, 176, 0x80]) if opp is None else opp
    kind = rng.choice([0, 3, 4, 6, 7, 8, 0x7F, 0x80, 0xFF, rng.randrange(256)]) if kind is None else kind
    asked = rng.choice([kind, kind, kind, kind ^ 1, kind + 0x100, (kind + 1) & 0xFF]) if asked is None else asked
    ds, cal, fin = {(0xDCB9 + manager) & 0xFFFF: club}, {}, {}
    entry_cells(cal, offs['cal'], club, week, kind=kind, opp=opp)
    signed = kind - ((kind & 0x80) << 1)
    value = rng.choice([0, 1, 25, 40, 100, 0x8000, 0xFFFF, rng.randrange(65536)]) if prize is None else prize
    put(ds, 0x108A + 2 * signed, value, 2)
    money = rng.choice([0, 1, 0xFFFF, 0x10000, 0xFFFFFFFF, 0x7FFFFFFF, 0x80000000, rng.randrange(1 << 32), 0xFFFF0000]) if money is None else money
    put(fin, offs['fin'] + 0x5E * manager - 0x3C, money, 4)
    return call('34B1', (manager, week, asked), ds=ds, offsets=offs, junk=rng.randrange(1000), cal=cal, fin=fin)


def case_3875(rng, cash=None, cost=None, facility=None, manager=None):
    offs = {'fin': offset(rng, safe=True)}
    manager = rng.choice([1, 2, 3, 0, 5]) if manager is None else manager
    facility = long_value(rng) if facility is None else DW(facility)
    cost = long_value(rng) if cost is None else DW(cost)
    limit = -(facility + 20000)
    if cash is None:
        cash = rng.choice([DW(limit + cost + rng.choice([-2, -1, 0, 1, 2])), long_value(rng)])
    fields = [long_value(rng), long_value(rng), long_value(rng)]          # +0x32, +0x3A, +0x2A
    first = DW(cash + fields[0] + fields[1] - fields[2])
    fin = {}
    record = offs['fin'] + 0x5E * manager - 0x5E
    for at, v in zip((0x52, 0x32, 0x3A, 0x2A), (first, *fields)):
        put(fin, record + at, v, 4)
    club = rng.randrange(256)
    script = {'1B55:364E': [(facility & 0xFFFF, facility >> 16)], '24BC:0702': [rng.randrange(65536)]}
    return call('3875', (manager, *words(cost)), ds={(0xDCB9 + manager) & 0xFFFF: club}, offsets=offs, script=script, junk=rng.randrange(1000), fin=fin)


def case_5ca9(rng, zeros=None, off=None, beyond=None):
    off = rng.choice([0, 2, 0x1234, 0x8000, 0xFFD8, 0xFFFE, rng.randrange(0, 0x7FFF) * 2]) if off is None else off
    if zeros is None:
        zeros = rng.choice([[], [rng.randrange(1, 21)], [rng.randrange(1, 21), rng.randrange(1, 21)], [1], [20], [21], [0x14, 1]])
    beyond = rng.choice([0, 0, 0x1234]) if beyond is None else beyond
    cells = {}
    for i in range(1, 21):
        put(cells, off + 2 * i - 2, 0 if i in zeros else rng.choice([1, 0x100, 0x8000, 0xFFFF, rng.randrange(1, 65536)]), 2)
    put(cells, off + 40, 0 if 21 in zeros else beyond, 2)
    return call('5CA9', (ORACLE.REGIONS['buf'], off), junk=rng.randrange(1000), buf=cells)


def case_6447(rng, delta=None, log=None, position=None, skill=None, worth=None, value=None):
    offs = {'clubs': offset(rng, safe=True), 'p15': offset(rng, safe=True), 'p8': offset(rng, safe=True), 'nclass': offset(rng)}
    player = rng.choice([1, 2, 100, 0x200, rng.randrange(1, 800)])
    club = rng.choice([1, 2, 80, 176, rng.randrange(1, 177)])
    log = rng.choice([0, 0, 1, 2, 0x100, 0xFF, 0xFF00]) if log is None else log
    a, b_ = rng.randrange(65536), rng.randrange(65536)
    record = offs['clubs'] + 0x2E * club - 0x2E
    p15, p8 = offs['p15'] + 0xF * player, offs['p8'] + 8 * player

    def threshold(limit):
        return W(limit + (rng.choice([-1, 0, 0, 1, 1, 2, -2, 100]) if delta is None else delta))

    limits = {0x2A: rng.choice([1, 100, 0x1234, 0x7FFF, 0x8000, 0xFFFE]), 0x1E: rng.choice([1, 50, 0x90, 0xFD, 0xFE, 0x100, 0x8000]), 0x24: rng.choice([1, 100, 0x7FFF, 0x8000, 0xFFFE])}
    clubs, p15_cells, p8_cells = {}, {}, {}
    for at, v in limits.items():
        put(clubs, record + at, v, 2)
    value = threshold(limits[0x2A]) if value is None else value
    skill = B(threshold(limits[0x1E]) if limits[0x1E] < 0x100 else rng.randrange(256)) if skill is None else skill
    worth = threshold(limits[0x24]) if worth is None else worth
    put(p15_cells, p15, value, 2)
    put(p15_cells, p15 + 2, worth, 2)
    put(p15_cells, p15 + 5, skill)
    put(p8_cells, p8 + 7, rng.choice([0, 0, 1, 2, 9, 0x80, 0xFF]) if position is None else position)
    nclass = {}
    put(nclass, offs['nclass'] + player, rng.randrange(256))
    return call('6447', (player, club, log, a, b_), offsets=offs, script={'1B55:6350': [rng.randrange(65536)]}, junk=rng.randrange(1000), clubs=clubs, p15=p15_cells, p8=p8_cells, nclass=nclass)


CASES = {'0F95': case_0f95, '101E': case_101e, '167D': case_167d, '18BB': case_18bb, '345A': case_345a, '34B1': case_34b1, '3875': case_3875, '5CA9': case_5ca9, '6447': case_6447}


def random_cases():
    cases = []
    for name in NAMES:
        for seed, count in FUZZ[name]:
            rng = random.Random(seed * 7919 + int(name, 16))
            cases += [CASES[name](rng) for _ in range(count)]
    return cases


# ---------------------------------------------------------------- the named calls (the claims the finding states, each a call the record holds)

NAMED = []


def named(claim, case):
    NAMED.append((claim,) + case)


def r(seed):
    return random.Random(seed)


named('0F95: 0 is the string "0"', case_0f95(r(1), 0, 0x100))
named('0F95: ... 999 has no comma', case_0f95(r(2), 999, 0x100))
named('0F95: ... 1000 is "1,000"', case_0f95(r(3), 1000, 0x100))
named('0F95: ... -1000 is "-1,000" (no comma after the minus of -100: "-100")', case_0f95(r(4), -1000, 0x100))
named('0F95: ... -100 is "-100"', case_0f95(r(5), -100, 0x100))
named('0F95: ... -2147483648 is "-2,147,483,648", 14 characters', case_0f95(r(6), 0x80000000, 0x100))
named('101E: 1234567 from the column 54: the digits 7,6,5 at 54, 52, 50 with the colour DS:DD64 (copied to DS:F20), a comma at the column of the next digit + 1 in the colour DS:F21', case_101e(r(7), 1234567, 54))
named('101E: ... -1000: the minus sign is drawn as a digit, two cells', case_101e(r(8), -1000, 0x36))
named('101E: ... 0: one digit; DS:DD64 keeps its low byte, the high byte becomes 0', case_101e(r(9), 0, 0x14))
named('101E: ... the columns wrap at 16 bits (column 1)', case_101e(r(10), 123456, 1))
named('167D: a played match (state nibble 2, score 0x12, home goals 2): a 9-colour blank then the home name right of column - 3, the opponent left from column + 5, "v" in colour 5, the score', fixture_case(r(11), '167D', 5, 10, state=0x20, opp=7, score=0x12, ostate=0))
named('167D: ... a drawn score is colour 6', fixture_case(r(12), '167D', 5, 10, state=0x20, opp=7, score=0x33, ostate=0))
named('167D: ... the club 0: the blank only, no colour and no name', fixture_case(r(13), '167D', 0, 10, state=0x20, opp=7))
named('167D: ... the opponent 0: no opponent name', fixture_case(r(14), '167D', 5, 10, state=0x20, opp=0))
named('167D: ... the state nibble 1 (drawn, not played): no score and no mark', fixture_case(r(15), '167D', 5, 10, state=0x10, opp=7))
named('167D: ... the state nibble 8: the mark DS-less string CS:15CD two columns left of the column', fixture_case(r(16), '167D', 5, 10, state=0x80, opp=7))
named('167D: ... the opponent nibble 8 and the club nibble 2: the mark four columns right', fixture_case(r(17), '167D', 5, 10, state=0x20, opp=7, ostate=0x80))
named('18BB: the row is incremented first; "1st leg:  v" (colour 5) at column - 17, "2nd leg:  v" at the column; neither leg played: no score', fixture_case(r(18), '18BB', 5, 10, state=0x10, opp=7, flag=12, fstate=0x10))
named('18BB: ... the first leg played: its score at column - 8', fixture_case(r(19), '18BB', 5, 10, state=0x20, opp=7, flag=12, fstate=0x10, score=0x21))
named('18BB: ... the second leg played: the opponent\'s score of the flag week at column + 9, the aggregate of the club\'s two scores on the row above, then the mark', fixture_case(r(20), '18BB', 5, 10, state=0x20, opp=7, flag=12, fstate=0x80, score=0x21, ostate=0))
named('18BB: ... a goal sum of 16 carries into the other side\'s nibble (scores 0xF0 and 0x0F)', fixture_case(r(21), '18BB', 5, 10, state=0x20, opp=7, flag=10, fstate=0x20, score=0xFF))
named('345A: DS:D90 = 1: the two stored screens, then 2EFA(club, the low byte of the second word)', case_345a(r(22), 1))
named('345A: ... DS:D90 = 2: 1F46(club)', case_345a(r(23), 2))
named('345A: ... DS:D90 = 3: 3323(club)', case_345a(r(24), 3))
named('345A: ... another view: the two screens only', case_345a(r(25), 4))
named('34B1: the manager\'s club has a fixture of the asked kind: the prize DS:108A[kind] thousands goes into the finance long at +0x22 of the record', case_34b1(r(26), club=7, opp=3, kind=3, asked=3, prize=25, money=1000, manager=1))
named('34B1: ... the kind asked is not the calendar\'s: nothing', case_34b1(r(27), club=7, opp=3, kind=3, asked=4, prize=25, money=1000, manager=1))
named('34B1: ... no opponent: nothing', case_34b1(r(28), club=7, opp=0, kind=3, asked=3, prize=25, money=1000, manager=2))
named('34B1: ... no club (DS:DCB9[m] = 0): nothing', case_34b1(r(29), club=0, opp=3, kind=3, asked=3, prize=25, money=1000, manager=2))
named('34B1: ... a kind byte of 0x80 or more reads below DS:108A (signed index); the prize word is unsigned', case_34b1(r(30), club=7, opp=3, kind=0x80, asked=0x80, prize=0xFFFF, money=0, manager=3))
named('3875: the cash minus the cost is the limit -(facility + 20000): allowed (AL = 0, no message)', case_3875(r(31), cash=-30000, cost=10000, facility=20000, manager=1))
named('3875: ... one below the limit: refused (AL = 1) and "Your chairman won\'t release the money" goes to 24BC:0702', case_3875(r(32), cash=-30001, cost=10000, facility=20000, manager=1))
named('3875: ... a negative cost raises the cash over the limit', case_3875(r(33), cash=-30001, cost=-10000, facility=10000, manager=2))
named('5CA9: the first zero word of the twenty (slots 3 and 7 empty: 3)', case_5ca9(r(34), [3, 7], 0x1234))
named('5CA9: ... slot 20 alone empty: 20', case_5ca9(r(35), [20], 0x1234))
named('5CA9: ... none empty (the 21st word, which is not read, is zero): 0', case_5ca9(r(36), [21], 0x1234))
named('6447: every record beaten: the +0x28 record (value word +0 of the 15-byte record), then the +0x1C (its byte +5) and +0x22 (its word +2) records, with the log call', case_6447(r(37), delta=1, log=1, position=5))
named('6447: ... equal values beat nothing (the compare is "above")', case_6447(r(38), delta=0, log=0, position=5))
named('6447: ... a goalkeeper (byte +7 = 0): only the +0x28 record', case_6447(r(39), delta=1, log=0, position=0))
named('6447: ... the log byte is the low byte of its word', case_6447(r(40), delta=1, log=0x100, position=5))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for value in LONGS:
        cases.append(case_0f95(rng, value, rng.choice(OFFSETS)))
        cases.append(case_101e(rng, value))
    for state, score, ostate in itertools.product((0x00, 0x10, 0x1F, 0x20, 0x30, 0x70, 0x80, 0x90), (0x00, 0x12, 0x21), (0x00, 0x80)):
        cases.append(fixture_case(rng, '167D', 5, 10, state=state, opp=7, score=score, ostate=ostate))
    for state, fstate, score in itertools.product((0x10, 0x20, 0x80), (0x10, 0x20, 0x80), (0x21, 0xF9, 0xFF)):
        cases.append(fixture_case(rng, '18BB', 5, 10, state=state, opp=7, flag=12, fstate=fstate, score=score))
    for view in (0, 1, 2, 3, 4, 0x80, 0xFF):
        cases.append(case_345a(rng, view))
    for kind, delta in itertools.product((0, 1, 3, 0x7F, 0x80, 0x81, 0xFF), (0, 1, 0x100)):
        cases.append(case_34b1(rng, club=7, opp=3, kind=kind, asked=kind + delta, manager=1))
    for delta, sign in itertools.product((-1, 0, 1), (-100000, -20000, 0, 20000, 100000)):
        cases.append(case_3875(rng, cash=sign + delta, cost=0, facility=-20000 - sign, manager=1))
    for zeros in [[k] for k in range(1, 22)] + [[]]:
        cases.append(case_5ca9(rng, zeros, 0x100, 0))
    for delta, log, position in itertools.product((-1, 0, 1), (0, 1), (0, 1)):
        cases.append(case_6447(rng, delta, log, position))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, spec in (NAMED if named_ is None else named_):
        p = compare(routine, args, spec, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def counts():
    return {'named': len(NAMED), 'random': sum(c for name in NAMES for _, c in FUZZ[name]), 'boundary': len(boundary_cases())}


# ---------------------------------------------------------------- the instructions the cases execute

DEAD = {}


def instructions(name):
    """The addresses of the instructions of the routine (the cited ones)."""
    lo, hi = ORACLE.ENTRIES[name][0], ORACLE.ENTRIES[name][3]
    return [int(address, 16) for part, address, _ in CITED if part.startswith('seg_1B55') and lo <= int(address, 16) <= hi]


def coverage(name):
    every = instructions(name)
    done = HELPERS[0].covered[name] if HELPERS else set()
    return {'instructions': len(every), 'executed': len([a for a in every if a in done]), 'missing': [f'{a:04X}' for a in every if a not in done]}


def coverage_problems(cov=None):
    cov = {name: coverage(name) for name in NAMES} if cov is None else cov
    problems = []
    for name in NAMES:
        if cov[name]['missing'] != DEAD.get(name, []):
            problems.append(f'{name}: the cases do not execute {cov[name]["missing"]} (only {DEAD.get(name, [])} cannot be reached)')
        if cov[name]['instructions'] != len(instructions(name)):
            problems.append(f'{name}: the coverage counts {cov[name]["instructions"]} instructions, the listing has {len(instructions(name))}')
    return problems


# ---------------------------------------------------------------- the record

def plain(word):
    return word.hex() if isinstance(word, bytes) else word


def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': [[plain(w) for w in c] for c in want['calls']],
                    'balanced': want['balanced'], 'changed': {k: [list(p) for p in v] for k, v in want['diff'].items()}})
    return {'task': 'T544', 'what': 'the returned value (AL of 3875, AX of 5CA9), BP and DS at the return, the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, '
                                    'regions) by 1B55:0F95, 101E, 167D, 18BB, 345A, 34B1, 3875, 5CA9 and 6447 run as machine code from the listing bytes',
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
    problems = listing_problems() + named_problems() + comparison_problems() + coverage_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p[:600])
    if problems:
        return 1
    c = counts()
    cov = {name: coverage(name) for name in NAMES}
    print(f'T544 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases; instructions executed: ' + ', '.join(f'{n} {v["executed"]}/{v["instructions"]}' for n, v in cov.items()))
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
