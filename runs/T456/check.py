#!/usr/bin/env python3
"""T456: five routines that draw from the random generator, read as machine code: `06E8:2BA1`, `1B55:535B`, `1B55:5C2F`, `1B55:5E5C` and `1B55:6170`: the listing they are run from, the rule the finding
states (`model.py`) and the routines' machine code (every callee a stub, the generator's draws scripted).

    python3 runs/T456/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions) and the record
    python3 runs/T456/check.py --record      write draws-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't456_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'draws-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 120), (2, 120)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
DS_SEG = ORACLE.DS_SEG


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
        if stub is None or m is None or stub[1] != (int(m.group(2), 0) if m.group(2) else 0) or stub[3] != (m.group(1) == 'retf'):
            problems.append(f'{seg}:{address}: the stub {stub} does not pop what {text!r} pops')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes from the initial data and from zero)

REGION_KEYS = list(ORACLE.REGIONS)
BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.initial_data())
    return bytearray(BASE[0])


def regions_of(name):
    return ORACLE.ENTRIES[name][6]


def call(name, args=(), ds=None, ax=0xBEEF, script=None, offsets=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), regions by name {index: byte}, `offsets` {pointer: the offset its far pointer holds}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'ax': ax, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {})}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def build_state(name, spec):
    ds = base_ds()
    for at, v in spec['ds'].items():
        ds[at] = v
    regions = {}
    for key in regions_of(name):
        b = bytearray(ORACLE.REGIONS[key][1])
        for i, v in spec.get(key, {}).items():
            b[i] = v
        regions[key] = bytes(b)
    return {'ds': bytes(ORACLE.with_pointers(ds, spec['offsets'])), 'regions': regions, 'ax': spec['ax']}      # the harness writes the far pointers last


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


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; 'calls' is None when it does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], spec['offsets'], st['ax'])
    if got.get('error') == 'did not return':
        CACHE[key] = {'value': None, 'calls': None, 'balanced': None, 'diff': None}
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions']}
        CACHE[key] = {'value': got['ax'] if ORACLE.ENTRIES[name][7] else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}
    return CACHE[key]


def rule(name, args, spec, model):
    st = build_state(name, spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': value, 'calls': calls, 'balanced': True, 'diff': diff_state(st, new)}


def compare(name, args, spec, model=MODEL):
    """The problem the rule has on a call, or None."""
    want = machine(name, args, spec)
    try:
        got = rule(name, args, spec, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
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

P8_OFF, CLUB_OFF, CNTY_OFF, NAT_OFF, P15_OFF, PLIST_OFF = 0x20, 0x80, 0x100, 0x4000, 0x40, 0x10          # the offsets the data segment's far pointers hold by default
CAPACITY, FORMATION, CLASSES, RATING_BASE, AGE_BASE = 0xA262, 0xD885, 0x12E2, 0x12CE, 0x1312
OFFSETS = [0, 1, 2, 0x20, 0x7FFF, 0x8000, 0xFFF0, 0xFFF8, 0xFFFE, 0xFFFF]
WORDS = [0, 1, 2, 3, 0xFF, 0x100, 0x101, 0x7FFF, 0x8000, 0xFFFF]


def put(table, at, value):
    table[at & 0xFFFF] = value & 0xFF


def junk(rng, table, at, low, high):
    """Nonzero junk in the bytes `at + low ... at + high - 1` (so that a read or a write at a wrong place shows)."""
    for d in range(low, high):
        put(table, at + d, rng.randrange(1, 256))


def word_(rng):
    return rng.choice(WORDS + [rng.randrange(65536), rng.randrange(65536)])


def high_(rng, low):
    """A scripted AX with AL = `low` and a stale AH."""
    return low | rng.choice([0, 0, 0x100, 0xAB00, 0xFF00, 0x100 * rng.randrange(256)])


def sign_(level):
    return level - 0x100 * (level > 0x7F)


def case_2ba1(rng, stage=None):
    """One candidate club: `stage` is the test that refuses it (0 own club ... 7 the place count, 8 none)."""
    stage = rng.randrange(9) if stage is None else stage
    off8, offc = rng.choice(OFFSETS + [rng.randrange(65536)]), rng.choice(OFFSETS + [rng.randrange(65536)])
    pid = rng.choice([0, 1, 2, 3, 0x7F, 0xDBF, 0x1000, 0x2000, 0x2001, 0xFFFF, rng.randrange(65536)])
    c = rng.choice([1, 2, 0x20, 0x7F, 0xAF, 0xB0, 0xB1, 0xFF, 0, 0x100, 0x1B0, 0xFF00, 0xFFFF, rng.randrange(1, 0xB1), rng.randrange(1, 0xB1), rng.randrange(65536)])
    home = rng.choice([CNTY_OFF, 0, 1, 0xFFFF, 0x8000, rng.randrange(65536)])
    born = rng.choice([NAT_OFF, 0, 0xFFFF, 0x8000, rng.randrange(65536)])
    p8, club, geo, ds = {}, {}, {}, {}
    me = off8 + 8 * pid
    junk(rng, p8, me, -2, 10)
    rec = offc + 0x3E * c - 0x3E
    junk(rng, club, rec, 0x30, 0x3A)
    p0 = rng.randrange(256)
    if stage == 0 and c < 0x100:
        p0 = c
    elif c > 0xFF and rng.random() < .4:
        p0 = c & 0xFF
    elif p0 == c:
        p0 = (c + 1) & 0xFF
    put(p8, me, p0)
    level = rng.choice([0, 1, 2, 3, 4, 5, 6, 6, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    put(club, rec + 0x37, level)
    capacity = rng.choice([0, 1, 14, 18, 19, 0x7F, 0x80, 0xFE, rng.randrange(255)])
    ds[(CAPACITY + sign_(level)) & 0xFFFF] = capacity
    ds[(CAPACITY + sign_(level) + 1) & 0xFFFF] = rng.randrange(1, 256)
    ds[(CAPACITY + sign_(level) - 1) & 0xFFFF] = rng.randrange(1, 256)
    if stage == 2:
        put(club, rec + 0x32, min(0xFF, capacity + rng.choice([1, 1, 2, 0x40])))
    else:
        put(club, rec + 0x32, rng.choice([capacity, max(capacity - 1, 0), 0, rng.randrange(capacity + 1)]))
    while True:                          # the window: v = 0x101 - rank - rating
        v = rng.choice([-12, 12, -13, 13, 60, -60, 100] if stage == 3 else [-11, -1, 0, 1, 11, 5, -5])
        rating = rng.randrange(256)
        rank = 0x101 - rating - v
        if 0 <= rank < 256:
            break
    put(p8, me + 4, rating)
    put(club, rec + 0x33, rank)
    ds[(FORMATION + c) & 0xFFFF] = rng.choice([0, 1, 2, 0xF, 0x80, 0xFF, rng.randrange(256)])
    ds[(FORMATION + c + 1) & 0xFFFF] = rng.randrange(1, 256)
    path = 'F' if stage == 4 else rng.choice('ABC')
    g = rng.randrange(256)
    other = (g + rng.randrange(1, 256)) & 0xFF
    junk(rng, geo, home + c - 1, -1, 2)
    put(geo, home + c - 1, g)
    junk(rng, geo, home + p0 - 1, -1, 2)
    put(geo, home + p0 - 1, g if path == 'A' else other)
    put(geo, born + pid, g if path == 'B' else other)
    if home + c - 1 == home + p0 - 1:
        put(geo, home + c - 1, g)
    put(p8, me + 7, rng.choice([0, 1, 2, 5, 0xD, 0x80, 0xFF, rng.randrange(256)]))
    script = {'076D': [c], '0E7A': [high_(rng, rng.choice([1, 0xFF, 0x80])) if stage == 1 else high_(rng, 0)],
              '0D1C': [high_(rng, 0) if stage == 4 else high_(rng, rng.choice([1, 0xFF, 2]))],
              '0BFE': [0 if stage == 5 else rng.choice([1, 0x100, 0x8000, 0xFFFF, 0xFF00, 0xFF, rng.randrange(1, 65536)])],
              '2B23': [high_(rng, 0) if stage == 6 else high_(rng, rng.choice([1, 0xFF, 2]))]}
    if stage >= 7:
        script['2B23'] = [high_(rng, rng.choice([1, 0xFF, 2]))]
    return call('2BA1', (pid,), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'p8': off8, 'club': offc, 'cnty': home, 'nat': born}, script=script, p8=p8, club=club, geo=geo)


def case_535b(rng):
    off8 = rng.choice(OFFSETS + [rng.randrange(65536)])
    pid = rng.choice([0, 1, 2, 3, 0x7F, 0xDBF, 0x1000, 0x2000, 0x2001, 0xFFFF, rng.randrange(65536)])
    me = off8 + 8 * pid
    p8, ds = {}, {}
    junk(rng, p8, me, -2, 10)
    put(p8, me + 7, rng.choice([0, 0, 1, 2, 5, 0xD, 0x80, 0xFF]))
    first, second = rng.choice([0, 1, 2, 3, 0xFF, 0x100, 0x102, 0xFFFF, rng.randrange(65536)]), rng.choice([0, 1, 2, 3, 0xFF, 0x100, 0x103, 0xFFFF, rng.randrange(65536)])
    if rng.random() < .5:
        ds[RATING_BASE] = rng.choice([0, 1, 26, 0x7F, 0x80, 0xFF, rng.randrange(256)])
        ds[RATING_BASE + 1] = rng.choice([0, 29, 0xFF, rng.randrange(256)])
    rating = (base_ds()[RATING_BASE + (p8[(me + 7) & 0xFFFF] == 0)] if (RATING_BASE + (p8[(me + 7) & 0xFFFF] == 0)) not in ds else ds[RATING_BASE + (p8[(me + 7) & 0xFFFF] == 0)])
    rating = (rating + second - first) & 0xFF
    put(p8, me + 1, rng.choice([0, 1, 6, 7, 0xFF, rng.randrange(256), (rating + 5) & 0xFF, (rating + 6) & 0xFF, (rating + 7) & 0xFF, (rating + 8) & 0xFF, (rating + 0x20) & 0xFF]))
    return call('535B', (pid,), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'p8': off8}, script={'076D': [first, second]}, p8=p8)


def case_5c2f(rng):
    off = rng.choice(OFFSETS + [rng.randrange(65536)])
    pid = rng.choice([0, 1, 2, 3, 0x7F, 0xDBF, 0x1111, 0x1112, 0x4444, 0x4445, 0x8000, 0xFFFF, rng.randrange(65536)])
    p15 = {}
    junk(rng, p15, off + 15 * pid, -2, 17)
    return call('5C2F', (pid,), ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'p15': off}, script={'076D': [word_(rng) if rng.random() < .5 else rng.randrange(1, 0x21), word_(rng) if rng.random() < .5 else rng.randrange(1, 0x11)]}, p15=p15)


def case_5e5c(rng):
    ds = {}
    count = rng.choice([21, 21, 0, 1, 0xFF, rng.randrange(256)])
    ds[CLASSES] = count
    for d in range(0, 24):
        ds[CLASSES + d] = rng.randrange(1, 256) if d else count
    draw = rng.choice([1, 2, 21, 22, 0, 0x100, 0x101, 0x1000 | rng.randrange(1, 22), 0xFFFF, 0xED1E, 0xFFFE, rng.randrange(65536), rng.randrange(1, 22), rng.randrange(1, 22)])
    ds[(CLASSES + draw) & 0xFFFF] = rng.randrange(1, 256)
    ds[(CLASSES + draw + 1) & 0xFFFF] = rng.randrange(1, 256)
    ds[(CLASSES + draw - 1) & 0xFFFF] = rng.randrange(1, 256) if draw else count
    return call('5E5C', (), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), script={'076D': [draw]})


def case_6170(rng):
    off8, offl, offp, off15 = (rng.choice(OFFSETS + [rng.randrange(65536)]) for _ in range(4))
    club = rng.choice([1, 2, 0x20, 0xB0, 0, 0x100, 0x1B0, 0xFFFF, rng.randrange(1, 0xB1), rng.randrange(1, 0xB1), rng.randrange(65536)])
    slot = rng.choice([1, 2, 0x14, 0x1A, 0x1B, 0, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(1, 21), rng.randrange(1, 21), rng.randrange(65536)])
    position = rng.choice([0, 0, 1, 5, 0xD, 0x100, 0x1FF, 0xFF, 0x80, rng.randrange(14), rng.randrange(65536)])
    ident = rng.choice([0, 1, 2, 0xDBF, 0xDC0, 0x1000, 0x2000, 0x2001, 0xFFFF, 0x1234, rng.randrange(1, 0xDC1), rng.randrange(65536)])
    p8, clubs, plist, ds = {}, {}, {}, {}
    me = off8 + 8 * ident
    junk(rng, p8, me, -2, 10)
    rec = offl + 0x3E * club - 0x3E
    if (rec + 2 * slot - 2) & 0xFFFF == 0xFFFF:           # a word write at the last byte of a segment: not made (the limit in the finding)
        slot += 1
    junk(rng, clubs, rec, 0x30, 0x3A)
    junk(rng, clubs, rec + 2 * slot - 2, -1, 4)
    junk(rng, plist, offp + ident, -1, 2)
    if rng.random() < .4:
        ds[AGE_BASE] = rng.choice([0, 21, 0xFF, rng.randrange(256)])
        ds[AGE_BASE + 1] = rng.choice([0, 24, 0xFF, rng.randrange(256)])
    script = {'5B7E': [ident], '5E5C': [word_(rng)], '076D': [word_(rng) if rng.random() < .5 else rng.randrange(1, 17), word_(rng) if rng.random() < .5 else rng.randrange(1, 4), word_(rng) if rng.random() < .5 else rng.randrange(1, 3)]}
    return call('6170', (club, slot, position), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'p8': off8, 'club': offl, 'plist': offp, 'p15': off15}, script=script, p8=p8, club=clubs, plist=plist)


CASES = {'2BA1': case_2ba1, '535B': case_535b, '5C2F': case_5c2f, '5E5C': case_5e5c, '6170': case_6170}


def random_case(rng, name):
    return CASES[name](rng)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def buy(pid=5, c=0x21, p0=7, level=2, capacity=17, size=17, rating=0x90, window=0, path='A', position=3, off8=P8_OFF, offc=CLUB_OFF, home=CNTY_OFF, born=NAT_OFF, form=4, ds=None, **answers):
    """The state and the call of a candidate club `c` that passes every test of `2BA1(pid)` (one test refused by the arguments): the player `pid` of the club `p0` with the rating `rating` and the position
    `position`; the club's level, capacity (DS:A262 + level) and size; the window value `window` (0x101 - rank - rating); the country path A (the clubs' countries equal), B (the nationality equals) or
    C (the draw `0D1C` answers)."""
    me, rec = off8 + 8 * pid, offc + 0x3E * c - 0x3E
    p8 = {(me + 0) & 0xFFFF: p0, (me + 4) & 0xFFFF: rating, (me + 7) & 0xFFFF: position}
    club = {(rec + 0x37) & 0xFFFF: level, (rec + 0x32) & 0xFFFF: size, (rec + 0x33) & 0xFFFF: 0x101 - rating - window}
    geo = {(home + c - 1) & 0xFFFF: 9, (home + p0 - 1) & 0xFFFF: 9 if path == 'A' else 3, (born + pid) & 0xFFFF: 9 if path == 'B' else 4}
    script = {'076D': [c], '0E7A': [0], '0D1C': [1], '0BFE': [1], '2B23': [1]}
    script.update({k: v if isinstance(v, list) else [v] for k, v in answers.items()})
    return dict(ds={(CAPACITY + sign_(level)) & 0xFFFF: capacity, (FORMATION + c) & 0xFFFF: form, **(ds or {})}, offsets={'p8': off8, 'club': offc, 'cnty': home, 'nat': born}, script=script, p8=p8, club=club, geo=geo)


nm('2BA1: a candidate that passes every test is the answer: 076D(0xB0), 0E7A(c), 0C6F(SS, buf, AH of c : position), 0BFE(SS, buf, DS, DS:9404 + 14 * DS:D885[c]), 2B23(c, position) in this order, and the value c',
   '2BA1', (5,), **buy())
nm('2BA1: the candidate is the player\'s own club (the byte p8[0], compared as a word with the draw): the answer is 0 after the draw, with no other call', '2BA1', (5,), **buy(p0=0x21))
nm('2BA1: a draw above 0xFF is never the own club (the word compare): p8[0] = 0x21 against the draw 0x121 goes on', '2BA1', (5,), **buy(c=0x121, p0=0x21))
nm('2BA1: the human club (0E7A answers AL nonzero; the call reads the whole draw word): the answer is 0 after 0E7A(c)', '2BA1', (5,), **buy(c=0x121, **{'0E7A': 0x0101}))
nm('2BA1: 0E7A answers AL 0 with AH nonzero: it is not the human club (only AL counts)', '2BA1', (5,), **buy(**{'0E7A': 0x0100}))
nm('2BA1: the club\'s size above the capacity DS:A262[level] is refused; at the capacity it is accepted', '2BA1', (5,), **buy(capacity=17, size=18))
nm('2BA1: a club at its capacity still goes on (jae)', '2BA1', (5,), **buy(capacity=17, size=17))
nm('2BA1: the level byte is signed: 0x80 reads DS:A262 - 0x80, not DS:A262 + 0x80', '2BA1', (5,), **buy(level=0x80, capacity=3, size=3, ds={0xA262 + 0x80: 0, 0xA262 - 0x80: 3}))
nm('2BA1: the window value 11 (0x101 - rank - rating) is accepted, 12 is refused', '2BA1', (5,), **buy(window=11))
nm('2BA1: the window value 12 is refused (jl against 12 after the absolute value)', '2BA1', (5,), **buy(window=12))
nm('2BA1: the window value -11 is accepted', '2BA1', (5,), **buy(window=-11))
nm('2BA1: the window value -12 is refused', '2BA1', (5,), **buy(window=-12))
nm('2BA1: the rating byte is read as a byte and 0x50 is subtracted: the rating 0x40 with the window value 3 is accepted', '2BA1', (5,), **buy(rating=0x40, window=3))
nm('2BA1: the country of the player\'s club equals the buyer\'s: no 0D1C call', '2BA1', (5,), **buy(path='A'))
nm('2BA1: the nationality byte of the player equals the buyer\'s country: no 0D1C call', '2BA1', (5,), **buy(path='B'))
nm('2BA1: neither country equals: 0D1C(10) decides, AL nonzero: accepted, and the AH of its answer is the high byte of the word 0C6F reads', '2BA1', (5,), **buy(path='C', **{'0D1C': 0x7701}))
nm('2BA1: neither country equals and 0D1C answers AL 0 (AH nonzero): refused after the call', '2BA1', (5,), **buy(path='C', **{'0D1C': 0x7700}))
nm('2BA1: the AH of the word 0C6F reads is that of the draw on the country paths A and B (c = 0x2B21 gives 0x2B00 | position)', '2BA1', (5,), **buy(c=0x2B21, path='B', p0=7))
nm('2BA1: 0BFE answers 0: refused after its call; 0x100 is nonzero (the whole AX)', '2BA1', (5,), **buy(**{'0BFE': 0}))
nm('2BA1: 0BFE answers 0x100: accepted (or ax, ax)', '2BA1', (5,), **buy(**{'0BFE': 0x100}))
nm('2BA1: 2B23 answers AL 0 (AH nonzero): refused after its call', '2BA1', (5,), **buy(**{'2B23': 0x0100}))
nm('2BA1: the formation row of the club: the far pointer pushed for 0BFE is DS:9404 + 14 * DS:D885[c] (row 0xFF gives 0xA1F6, no wrap)', '2BA1', (5,), **buy(form=0xFF))
nm('2BA1: the player record pointer wraps: pid 0x2000 is the record at the pointer', '2BA1', (0x2000,), **buy(pid=0x2000, off8=0xFFF8))
nm('2BA1: the club record offset wraps at 16 bits (c = 0x1B0 times 0x3E)', '2BA1', (5,), **buy(c=0x1B0))

nm('535B: the first draw is subtracted, the second added: 076D(3), 076D(3), p8[2] = DS:12CE[kp] + second - first (kp = 0, a field player)', '535B', (9,), **dict(offsets={'p8': P8_OFF}, script={'076D': [1, 3]}, p8={0x20 + 72 + 7: 4, 0x20 + 72 + 1: 20}))
nm('535B: kp = 1 for the position byte 0 (the goalkeeper base DS:12CE[1])', '535B', (9,), **dict(offsets={'p8': P8_OFF}, script={'076D': [3, 1]}, p8={0x20 + 72 + 1: 20}))
nm('535B: the rating is raised to the age - 6 when rating + 6 < age', '535B', (9,), **dict(offsets={'p8': P8_OFF}, script={'076D': [3, 1]}, p8={0x20 + 72 + 1: 0xE0, 0x20 + 72 + 7: 4}))
nm('535B: rating + 6 = age is not raised (the loop stops at jge)', '535B', (9,), **dict(offsets={'p8': P8_OFF}, script={'076D': [2, 2]}, p8={0x20 + 72 + 1: 26 + 6, 0x20 + 72 + 7: 4}))
nm('535B: one more year of age raises the rating by one', '535B', (9,), **dict(offsets={'p8': P8_OFF}, script={'076D': [2, 2]}, p8={0x20 + 72 + 1: 26 + 7, 0x20 + 72 + 7: 4}))
nm('535B: the draws are words, the byte stored is the low byte of 26 + second - first (first 0xFFFF, second 0)', '535B', (9,), **dict(offsets={'p8': P8_OFF}, script={'076D': [0xFFFF, 0]}, p8={0x20 + 72 + 7: 4}))
nm('535B: the record is at the pointer + 8 * id with the id a whole word (0x2001 is the record 1)', '535B', (0x2001,), **dict(offsets={'p8': P8_OFF}, script={'076D': [1, 2]}, p8={0x20 + 8 + 7: 4}))

nm('5C2F: p15[6] is the answer of random(0x20), p15[7] the answer of random(0x10) + 8, p15[8] the same as p15[7]', '5C2F', (4,), offsets={'p15': P15_OFF}, script={'076D': [0x15, 0x0B]})
nm('5C2F: the bytes are the low bytes (the draw 0x1FF stores 0xFF, 0x1F8 + 8 stores 0)', '5C2F', (4,), offsets={'p15': P15_OFF}, script={'076D': [0x1FF, 0xF8]})
nm('5C2F: the record is the pointer + 15 * id wrapped at 16 bits (15 * 0x1112 = 0x1000E: the record is at the pointer + 0xE)', '5C2F', (0x1112,), offsets={'p15': 0xFFF8}, script={'076D': [1, 2]})
nm('5C2F: the three bytes go to the offsets 6, 7 and 8 of the record', '5C2F', (0,), offsets={'p15': 0xFFFD}, script={'076D': [0x11, 0x22]})

nm('5E5C: the draw is random(DS:12E2) (the word of the first class byte), the answer is the byte DS:12E2 + draw with the AH of the draw', '5E5C', (), script={'076D': [3]})
nm('5E5C: a draw with an AH (0x0103) keeps the AH in the answer', '5E5C', (), script={'076D': [0x0103]})
nm('5E5C: the draw 0 reads the count byte itself', '5E5C', (), script={'076D': [0]})
nm('5E5C: the offset DS:12E2 + draw wraps at 16 bits (draw 0xFFFF reads DS:12E1)', '5E5C', (), script={'076D': [0xFFFF]})

P = dict(offsets={'p8': P8_OFF, 'club': CLUB_OFF, 'plist': PLIST_OFF})


def refill(club=4, slot=3, position=0, ident=0x123, **kw):
    kw.setdefault('script', {})
    script = {'5B7E': [ident], '5E5C': [0x0155], '076D': [9, 2, 1]}
    script.update(kw.pop('script'))
    return dict(script=script, **{**P, **kw})


nm('6170: the order of the calls: 5B7E(club), 5E5C(), the two clearings 0222(seg, off, 8, 0) and (seg, off, 0xF, 0), the three draws 076D(0x10), 076D(3), 076D(2), then 535B(id), 5284(id), 5C2F(id), 6557(id), 53FB(id)', '6170', (4, 3, 5), **refill())
nm('6170: the name class byte AL of 5E5C goes to the list at the pointer + id (AH not used)', '6170', (4, 3, 5), **refill(script={'5E5C': [0x7741]}))
nm('6170: the slot word: the club record at the pointer + 0x3E * (club - 1) + 2 * (slot - 1) holds the id as a word', '6170', (4, 3, 5), **refill(ident=0xABCD))
nm('6170: the position byte is written to p8[7] and p8[6], the club byte to p8[0] (low bytes of the words pushed)', '6170', (0x104, 3, 0x105), **refill())
nm('6170: p8[5] is the answer of the first draw (the low byte)', '6170', (4, 3, 5), **refill(script={'076D': [0x1FE, 2, 1]}))
nm('6170: p8[1] = DS:1312[kp] + the third draw - the second draw (kp = 0, a field player)', '6170', (4, 3, 5), **refill(script={'076D': [9, 3, 2]}))
nm('6170: kp = 1 for the position 0: the goalkeeper base DS:1312[1]', '6170', (4, 3, 0), **refill(script={'076D': [9, 3, 2]}))
nm('6170: kp = 1 for the position 0x100 (the low byte 0)', '6170', (4, 3, 0x100), **refill())
nm('6170: p8[3] = 0xB0 - the club\'s byte at +0x33 + 0x50 (the rank byte of the club record)', '6170', (4, 3, 0), **refill(club={CLUB_OFF + 0x3E * 3 + 0x33: 0x20}))
nm('6170: the slot 0x1A writes the word over the club bytes +0x32 and +0x33: the rank is read after the write', '6170', (4, 0x1A, 0), **refill(ident=0x0A5B, club={CLUB_OFF + 0x3E * 3 + 0x33: 0x20}))
nm('6170: the id 0 (the sentinel): the records are the first ones, the list byte at the pointer', '6170', (4, 3, 5), **refill(ident=0))
nm('6170: the id is a whole word: 0x2001 is the record 1 of the 8-byte list, 0xFFFF the record at -8', '6170', (4, 3, 5), **refill(ident=0xFFFF))
nm('6170: the clearing calls carry the segment words of the two pointers and the wrapped offsets (id 0x2000 times 8 = 0)', '6170', (4, 3, 5), **refill(ident=0x2000, offsets={'p8': 0xFFF8, 'club': CLUB_OFF, 'plist': PLIST_OFF, 'p15': 0xFFF0}))
nm('6170: the club number is a word (0x100 + 4 is the club record 0x104; the club byte is the low byte 4)', '6170', (0x104, 3, 5), **refill())


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 2BA1: every stage that refuses a candidate, with the answers' high bytes, on the edges of the tests
    for stage in range(9):
        for _ in range(12):
            cases.append(case_2ba1(rng, stage))
    for window, level, rating in itertools.product((-13, -12, -11, 0, 11, 12, 13), (0, 6, 0x7F, 0x80, 0xFF), (0x50, 0x4F, 0x20, 0xFF)):
        if 0 <= 0x101 - rating - window < 256:
            cases.append(call('2BA1', (3,), **buy(window=window, level=level, rating=rating, capacity=5, size=5, ds={(CAPACITY + sign_(level) + 1) & 0xFFFF: 1})))
    for c in (0, 1, 0xB0, 0xFF, 0x100, 0x121, 0x1B0, 0x7FFF, 0x8000, 0xFFFF):
        for p0 in (0, c & 0xFF, (c + 1) & 0xFF, 0x21):
            cases.append(call('2BA1', (7,), **buy(c=c, p0=p0)))
    for answers in itertools.product((0, 0x100, 1, 0x101, 0xFF00), (0, 1, 0x100, 0xFFFF), (0, 0x100, 5, 0xFF)):
        cases.append(call('2BA1', (7,), **buy(path='C', **{'0D1C': answers[0], '0BFE': answers[1], '2B23': answers[2]})))
    for path in 'ABC':
        for pid, off8 in itertools.product((0, 1, 0x1000, 0x2000, 0xFFFF), (0, 0x20, 0xFFF8, 0xFFFF, 0x8000)):
            cases.append(call('2BA1', (pid,), **buy(pid=pid, off8=off8, path=path)))
    # 535B: the raise to age - 6 around its threshold, the two bases, the words drawn
    for kp, (first, second) in itertools.product((0, 1), itertools.product((0, 1, 2, 3, 0xFF, 0x100, 0xFFFF), repeat=2)):
        base = (26, 29)[kp]
        rating = (base + second - first) & 0xFF
        for age in (rating + 5, rating + 6, rating + 7, rating + 8, 0, 0xFF):
            cases.append(call('535B', (4,), offsets={'p8': P8_OFF}, script={'076D': [first, second]}, p8={0x20 + 32 + 7: 0 if kp else 5, 0x20 + 32 + 1: age & 0xFF, 0x20 + 32 + 2: 0xEE}))
    for pid, off in itertools.product((0, 1, 0x1000, 0x2000, 0x2001, 0xFFFF), (0, 0x20, 0xFFF8, 0xFFFF, 0x8000, 0xFFFE)):
        cases.append(call('535B', (pid,), offsets={'p8': off}, script={'076D': [1, 3]}, p8={(off + 8 * pid + 1) & 0xFFFF: 0xFF, (off + 8 * pid + 7) & 0xFFFF: 0x11}))
    # 5C2F: the draws' values, the wraps
    for first, second in itertools.product((0, 1, 0x1F, 0x20, 0x21, 0xFF, 0x100, 0x1FF, 0xFFFF), (0, 1, 0x10, 0xF7, 0xF8, 0xFF, 0x100, 0x1F8, 0xFFFF)):
        cases.append(call('5C2F', (5,), offsets={'p15': P15_OFF}, script={'076D': [first, second]}))
    for pid, off in itertools.product((0, 1, 0x1111, 0x1112, 0x4444, 0x4445, 0x8000, 0xFFFF), (0, 0x40, 0xFFF0, 0xFFF7, 0xFFF8, 0xFFFF, 0x8000)):
        cases.append(call('5C2F', (pid,), offsets={'p15': off}, script={'076D': [0x77, 0x33]}))
    # 5E5C: every draw 0 ... 0x30 and the edges, with a stale AH
    for draw in list(range(0, 0x30)) + [0xFF, 0x100, 0x101, 0x1000, 0xED1D, 0xED1E, 0xFFFE, 0xFFFF]:
        cases.append(call('5E5C', (), script={'076D': [draw | 0x100 * (draw % 5)]}, ds={CLASSES + draw & 0xFFFF: draw % 251 + 1}))
    for count in (0, 1, 20, 21, 22, 0xFF):
        cases.append(call('5E5C', (), ds={CLASSES: count}, script={'076D': [count]}))
    # 6170: the slots, the positions, the ids, the club words, the draws
    for slot, club in itertools.product((0, 1, 2, 0x14, 0x15, 0x1A, 0x1B, 0x7FFF, 0x8000, 0xFFFF), (0, 1, 4, 0xB0, 0x100, 0xFFFF)):
        cases.append(call('6170', (club, slot, 0), **refill(ident=0x0A5B, club={(CLUB_OFF + 0x3E * club - 0xB) & 0xFFFF: 0x31})))
    for position in (0, 1, 2, 5, 0xD, 0xFF, 0x100, 0x101, 0x1FF, 0x8000, 0xFFFF):
        for first, second, third in itertools.product((1, 0x10, 0x1FF), (1, 3, 0xFFFF), (0, 2, 0x100)):
            cases.append(call('6170', (7, 2, position), **refill(script={'076D': [first, second, third]})))
    for ident, offs in itertools.product((0, 1, 0x1000, 0x2000, 0x2001, 0xDC0, 0xFFFF), ({'p8': 0xFFF8, 'club': 0x40, 'plist': 0xFFFF, 'p15': 0xFFF0}, {'p8': 0, 'club': 0xFFC2, 'plist': 0, 'p15': 0x8000}, {'p8': 0x8000, 'club': 0xFFFE, 'plist': 0x8000, 'p15': 0})):
        for answer in (0, 0x155, 0xFFFF):
            cases.append(call('6170', (3, 2, 4), **refill(ident=ident, offsets=offs, script={'5E5C': [answer]})))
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
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T456', 'what': 'the answer, the calls to the stubbed callees (names and the words read, in order; the generator\'s draws 232A:076D among them), the answers used and the bytes written by '
                                    '06E8:2BA1, 1B55:535B, 1B55:5C2F, 1B55:5E5C and 1B55:6170 run as machine code from the listing bytes',
            'counts': counts(), 'cases': out}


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
    print(f'T456 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
