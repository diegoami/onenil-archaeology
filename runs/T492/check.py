#!/usr/bin/env python3
"""T492: four routines of the generator and the season read as machine code: `1B55:5516` (the generator of a new player's contract-row words +0 and +2: F187), `1B55:6F7F` (the line the human club's
screen shows about its place: F184, F206), `1B55:7432` and `1B55:7478` (the two setters of a club's quality byte +0x38: F184, F298): the listing they are run from, the rule the finding states (`model.py`)
and the routines' machine code (every callee of `5516` and of `6F7F` a stub with scripted answers).

    python3 runs/T492/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls, the data segment, the regions, the stack), the instructions the cases
                                             execute and the record
    python3 runs/T492/check.py --record      write season-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't492_{name}', HERE / f'{name}.py')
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
FUZZ = {'5516': [(1, 120), (2, 120)], '6F7F': [(1, 140), (2, 140)], '7432': [(1, 60), (2, 60)], '7478': [(1, 100), (2, 100)]}       # {routine: [(seed, calls)]}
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
        if stub is None or m is None or stub[1] != (int(m.group(2), 0) if m.group(2) else 0) or stub[3] != (m.group(1) == 'retf') or stub[2] != stub[1] // 2 or MODEL.POPS.get(stub[0]) != stub[2]:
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
    """The frame pointer of the routine at its entry (the call pushes the return address and `enter` the old bp)."""
    far, nargs = ORACLE.ENTRIES[name][2], ORACLE.ENTRIES[name][3]
    return START - 2 * nargs - (4 if far else 2) - 2


def call(name, args=(), ds=None, ss=None, ax=0xBEEF, script=None, offsets=None, junk=0, blank=False, steps=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), `ss` {address: byte} (stack segment addresses; the arguments are pushed after them), regions by name {index: byte}, `offsets` {pointer: the offset its far
    pointer holds}, `ax` the value of AX at the entry, `junk` the seed of the stack's junk, `blank` the data segment all zero before `ds` (the tables then hold nothing but what the call sets), `steps` the
    instructions the run may take (the routine's default)."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'ax': ax, 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {}), 'blank': blank, 'steps': steps}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def place_args(ss, args):
    """Push the words `args` (in the order pushed) into the stack image from START down (the probe memoizes the oracle's own function, which would then not write into a copy)."""
    sp = START
    for word in args:
        sp -= 2
        ss[sp:sp + 2] = (word & 0xFFFF).to_bytes(2, 'little')


def build_state(name, args, spec):
    ds = bytearray(0x10000) if spec['blank'] else base_ds()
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
    are pushed)."""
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
NEVER = {'value': None, 'calls': [], 'balanced': None, 'diff': {}}          # a routine that does not return in the instructions it may take (the loop of `7432` that no club ends)


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [AX, DX], ['#DE'] for a division by zero, None for a routine that does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'], spec['offsets'], st['ax'], spec['steps'])
    if got.get('error') == 'did not return':
        CACHE[key] = NEVER
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'ss': bytes(got['ss'])}
        value = ['#DE'] if got['fault'] == 0 else ([got['ax'], got['dx']] if got['fault'] is None else ['fault', got['fault']])
        CACHE[key] = {'value': value, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new, name, args)}
    return CACHE[key]


def rule(name, args, st_spec, model):
    st = build_state(name, args, st_spec)
    value, calls, out = model.rule(name, list(args), st, st_spec['script'])
    if value is None:
        return NEVER
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'ss': bytes(out['ss'])}
    return {'value': list(value), 'calls': [list(c) for c in calls], 'balanced': None if value == ['#DE'] else True, 'diff': diff_state(st, new, name, args)}


def compare(name, args, spec, model=MODEL):
    """The problem the rule has on a call, or None."""
    want = machine(name, args, spec)
    try:
        got = rule(name, args, spec, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    want = {**want, 'calls': [list(c) for c in want['calls']], 'diff': {k: [list(p) for p in v] for k, v in want['diff'].items()}}
    got = {**got, 'calls': [list(c) for c in got['calls']], 'diff': {k: [list(p) for p in v] for k, v in got['diff'].items()}}
    if got != want:
        return f'{name}{args}: the routine answers {want["value"]} calls {want["calls"]} changed {want["diff"]}, the rule answers {got["value"]} calls {got["calls"]} changed {got["diff"]}'
    return None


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


def random_cases():
    cases = []
    for name in NAMES:
        for seed, count in FUZZ[name]:
            rng = random.Random(seed * 1000 + sum(map(ord, name)))
            cases += [random_case(rng, name) for _ in range(count)]
    return cases


# ---------------------------------------------------------------- the generators

D = {key: ORACLE.POINTERS[key][1] for key in ORACLE.POINTERS}      # the data segment's offsets of the far pointers
OFF = {key: ORACLE.POINTERS[key][2] for key in ORACLE.POINTERS}    # the offsets they hold by default
BYTES = [0, 1, 2, 7, 8, 9, 0x7E, 0x7F, 0x80, 0x81, 0xFF]
PLAYERS = [0, 1, 2, 3, 0x10, 0xFF, 0x100, 0x101, 0x1111, 0x1112, 0x2000, 0x2001, 0x4444, 0x7FFF, 0x8000, 0xFFFF]
EVEN = [0, 2, 0x80, 0x8000, 0xFFC2, 0xFFF0, 0xFFF8, 0xFFFE, 0x7FFE, 0x1234]          # the offsets of tables whose words are read or written: even, so that no word is across the end of the region
ANY = [0, 1, 2, 0x40, 0x7FFF, 0x8000, 0xFFC1, 0xFFF0, 0xFFF1, 0xFFF8, 0xFFFE]        # the offsets of tables read by bytes
STUB_ANSWERS = [0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x1234, 0x7FFF, 0x8000, 0xFF01, 0xFFFF]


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


def pick(rng, values, extra=256):
    return rng.choice(values + [rng.randrange(extra)])


def word_pick(rng, values):
    return rng.choice(values + [rng.randrange(65536)])


def answers(rng, count, values):
    return [word_pick(rng, values) for _ in range(count)]


# ---- 5516: the generator of a player's two words

def safe15(a, off15):
    """The contract row's offset with no word across the end of the segment (the words at +0 and +2 of the row: the row cannot start at 0xFFFD or 0xFFFF)."""
    return off15 if (off15 + 15 * a) & 0xFFFF not in (0xFFFF, 0xFFFD) else (off15 + 4) & 0xFFFF


def generator_state(a, age, kind, coins, draws, table=None, rng=None, off8=OFF['rows8'], off15=OFF['rows15'], offs=OFF['seed']):
    """The state of a call of `5516(a)`: the player's 8-byte row `a` (junk, but the age byte +1 and the position byte +7), his contract row (junk: the generator clears the words +0 and +2), junk round the
    seed word, the table cells `table` {index: byte} (`DS:12CF + index`) and the answers of the two callees (the coin `0D3F`: its low byte; the draw `076D`)."""
    rng = rng or random.Random(5)
    rows8, rows15, seed = {}, {}, {}
    at8, at15 = (off8 + (a << 3)) & 0xFFFF, (off15 + 15 * a) & 0xFFFF
    junk(rng, rows8, at8, 0, 8)
    put(rows8, at8 + 1, age)
    put(rows8, at8 + 7, kind)
    junk(rng, rows15, at15, 0, 15)
    junk(rng, seed, offs, -2, 4)
    return dict(ds={0x12CF + k: v for k, v in (table or {}).items()}, rows8=rows8, rows15=rows15, seed=seed, offsets={'rows8': off8, 'rows15': off15, 'seed': offs},
                script={'24BC:0D3F': list(coins) + [0] * (240 - len(coins)), '232A:076D': list(draws) + [0] * (244 - len(draws))})


def case_5516(rng):
    a = rng.choice(PLAYERS + [rng.randrange(65536)] * 3)
    age = rng.choice([0x12, 0x13, 0x14, 0x15, 0x16, 0x1E, 0x23, 0xFF, rng.randrange(256)])
    kind = rng.choice([0, 0, 1, 2, 5, 9, 13, 14, 15, 18, 0xFF, rng.randrange(256)])
    mode = rng.random()
    coins = [rng.choice([0, 1, 0xFF, 0x100, 0x1201, rng.randrange(65536)]) if mode < .7 else rng.choice([0, 1]) * rng.choice([1, 0x101]) for _ in range(240)]
    draws = [rng.choice([0, 1, 0x1F, 0x20, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0x40), rng.randrange(65536)]) for _ in range(244)]
    off15 = safe15(a, word_pick(rng, ANY))
    table = {kind: rng.choice([1, 2, 3, 0xFF, 0x1D])} if rng.random() < .4 else None
    return call('5516', (a,), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000),
                **generator_state(a, age, kind, coins, draws, table, rng, off8=word_pick(rng, ANY), off15=off15, offs=rng.choice([o for o in EVEN if o != 0xFFFF])))


# ---- 6F7F: the line about the club's place

def screen_state(rng, m, club, own, up, level, rec0=0, stubs=None, off62=OFF['club62'], offh=OFF['hist'], offr=OFF['rec'], table=True):
    """The state of a call of `6F7F(m, kind)`: the club of manager `m` (the byte `DS:DCB9 + m`), its 62-byte record (junk, but the byte +0x36 `up` and the byte +0x37 `own`), the history byte `level` (+0x20 of
    the manager's 9 bytes), the byte `rec0` (the week record's first byte) and the answers of the four stubs (8 each: junk with a random high byte)."""
    club62, hist, rec = {}, {}, {}
    at = record_at(off62, club)
    junk(rng, club62, at, 0, 0x3E)
    put(club62, at + 0x36, up)
    put(club62, at + 0x37, own)
    junk(rng, hist, offh + 9 * m + 0x20, -3, 4)
    put(hist, offh + 9 * m + 0x20, level)
    put(rec, offr, rec0)
    script = {name: [rng.choice(STUB_ANSWERS + [rng.randrange(65536)]) for _ in range(8)] for name in ('26C9:0B53', '26C9:0BD2', '1B55:12B1', '1B55:6EDF')}
    script.update(stubs or {})
    return dict(ds={(0xDCB9 + m) & 0xFFFF: club}, club62=club62, hist=hist, rec=rec, offsets={'club62': off62, 'hist': offh, 'rec': offr}, script=script)


def case_6f7f(rng):
    m = word_pick(rng, [0, 1, 2, 0x10, 0x1000, 0x1C72, 0x2347, 0x7FFF, 0x8000, 0xFFFF])
    club = word_pick(rng, [0, 1, 2, 0x42, 0xB0, 0xFF]) & 0xFF
    own = rng.choice(BYTES + [rng.randrange(256)])
    level = own if rng.random() < .5 else rng.choice(BYTES + [rng.randrange(256)])
    up = rng.choice([0, 1, 1, 1, 2, 0xFF])
    kind = rng.choice([0, 0, 0, 1, 2, 0xFF, 0x100, 0x1200, 0x1201, rng.randrange(65536)])
    return call('6F7F', (m, kind), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000),
                **screen_state(rng, m, club, own, up, level, rng.choice([0, 1, 0xFF, rng.randrange(256)]), off62=pick(rng, EVEN, 65536) & 0xFFFE, offh=word_pick(rng, ANY), offr=word_pick(rng, ANY)))


# ---- 7432 and 7478: the setters of a club's byte +0x38

def raise_state(rng, value, clubs, hit=None, table_at=0x12, junk_around=True, off62=OFF['club62'], blank=False):
    """The state of a call of `7432(value, link)`: the list `DS:D7D5` from the position `table_at` on holds the clubs `clubs` ({club: byte +0x38 (the byte at the record + 0x38 - 0x3E)} in the order given); the list's cell is a
    byte of the data segment, the club's byte is in the 62-byte records."""
    club62, ds = {}, {}
    for k, (club, q) in enumerate(clubs):
        ds[(0xD7D5 + table_at + k) & 0xFFFF] = club
        put(club62, record_at(off62, club) + 0x38, q)
        if junk_around:
            junk(rng, club62, record_at(off62, club), 0, 0x38)
    return dict(ds=ds, club62=club62, offsets={'club62': off62}, blank=blank)


def case_7432(rng):
    value = rng.choice([0, 1, 7, 8, 9, 0x7E, 0x80, 0x81, 0xFE, 0xFF, rng.randrange(0x7F)])
    pool = rng.sample(range(1, 177), 9)
    size = rng.randrange(1, 9)

    def below():
        return rng.choice([q for q in BYTES + [rng.randrange(256)] if sext8(q) <= sext8(value)] or [0x80])
    clubs = [(c, below()) for c in pool[:size - 1]]
    clubs.append((pool[size - 1], rng.choice([q for q in BYTES + [rng.randrange(256)] if sext8(q) > sext8(value)])))
    clubs += [(c, rng.randrange(256)) for c in pool[size:]]
    return call('7432', (value | rng.choice([0, 0x100, 0x5500]), rng.randrange(65536)), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000),
                **raise_state(rng, value, clubs, off62=pick(rng, EVEN, 65536) & 0xFFFE))


def lower_state(rng, position, club, q, off62=OFF['club62'], offh=OFF['hist']):
    """The state of a call of `7478(position, value, link)`: the club `club` at `hist[2 * position - 6]` (the position a signed byte), junk round it and in its record, the byte +0x38 `q`."""
    club62, hist = {}, {}
    junk(rng, hist, offh + 2 * sext8(position) - 6, -6, 8)
    put(hist, offh + 2 * sext8(position) - 6, club)
    at = record_at(off62, club)
    junk(rng, club62, at, 0, 0x3E)
    put(club62, at + 0x38, q)
    return dict(club62=club62, hist=hist, offsets={'club62': off62, 'hist': offh})


def case_7478(rng):
    position = rng.choice([0, 1, 2, 3, 0x7F, 0x80, 0xFD, 0xFE, 0xFF, rng.randrange(256)])
    value = rng.choice(BYTES + [rng.randrange(256)])
    q = rng.choice(BYTES + [rng.randrange(256)] + [value])
    club = word_pick(rng, [0, 1, 2, 0x42, 0xB0]) & 0xFF
    return call('7478', (position | rng.choice([0, 0x100, 0x5500]), value | rng.choice([0, 0x100, 0x5500]), rng.randrange(65536)), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000),
                **lower_state(rng, position, club, q, off62=pick(rng, EVEN, 65536) & 0xFFFE, offh=word_pick(rng, ANY)))


CASES = {'5516': case_5516, '6F7F': case_6f7f, '7432': case_7432, '7478': case_7478}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


# ---- 5516

def n5(claim, a=7, age=0x15, kind=5, coins=None, draws=None, table=None, seed=5, **kw):
    """`5516(a)`: the player's age and position (the defaults: 21, 5), the answers of the coin (the default: every flip 1) and of the draw (the default: 0x11, 0x22, ...) and the table cells `table`."""
    rng = random.Random(seed)
    coins = [1] * 240 if coins is None else coins
    draws = [0x11 * (k + 1) for k in range(244)] if draws is None else draws
    nm(claim, '5516', (a,), **generator_state(a, age, kind, coins, draws, table, rng, **kw))


n5('5516: the age 0x13 (the flips start at the age 0x14): no flip, no call; the words +0 and +2 of the contract row are cleared, the seed word (at the pointer `DS:DE84` holds) is the player\'s id, AX is 0x14 and DX is untouched', age=0x13)
n5('5516: the age 0x14: one flip `0D3F` whose low byte 1 asks one draw `076D(0x20)`: the word +0 is its answer (0x11); the position 5\'s divisor is `DS:12CF + 5` = 6: t = 0x11 / 6 = 2, the calls `076D(1)` and `076D(2)`, the word +2 is 0x33 + 2 - 0x22 = 0x13 and DX is the first of the two answers (0x22)', age=0x14)
n5('5516: a flip for each age from 0x14 to the player\'s age: the age 0x20 flips 13 times, each (answer 1) followed by its draw: the word +0 is 13', age=0x20, draws=[1] * 244)
n5('5516: only the low byte of a flip counts: 0x100 asks no draw, 0x1201 and 0x101 ask one; the word +0 is 5 + 6 = 0xB, t = 0xB / 6 = 1 and the second word 0 + 1 - 7 = 0xFFFA is negative as a signed word and not stored', age=0x16, coins=[0x100, 0x1201, 0x101], draws=[5, 6, 7])
n5('5516: the word +0 is the draws added on 16 bits (0xFFFF + 2 = 1); the position 0\'s second word is 1 + 0 - 0', age=0x15, draws=[0xFFFF, 2], kind=0)
n5('5516: no draw at all: the word +0 stays 0 and there is no call after the flips; AX is the age and DX untouched', age=0x18, coins=[0] * 240)
n5('5516: draws that add up to 0 (0x8000 + 0x8000) are no word: the same as no draw (AX the age, DX untouched, no call after the draws)', age=0x15, draws=[0x8000, 0x8000])
n5('5516: the position 0 (the goalkeepers: p8[7] = 0): `076D(w >> 1)` then `076D(w)`; the second word is w + the second answer - the first (0x70 + 0x25 - 0x10 = 0x85) as a 32-bit sum of sign-extended words: low word in AX, high word in DX (0)',
   age=0x15, kind=0, draws=[0x30, 0x40, 0x10, 0x25])
n5('5516: the position 0, the first answer 0xFFFF (-1) and the second 0: w + 0 - (-1) = w + 1', age=0x14, kind=0, draws=[0x40, 0xFFFF, 0])
n5('5516: the position 0, the first answer 0 and the second 0xFFFF (-1): w - 1', age=0x14, kind=0, draws=[0x40, 0, 0xFFFF])
n5('5516: the position 0, the first answer 0x8000 (-32768): w + 32768 as a 32-bit sum (0x8040, DX 0)', age=0x14, kind=0, draws=[0x40, 0x8000, 0])
n5('5516: the position 0, w = 0xFFFF: w >> 1 is logical (0x7FFF) and the sum 0xFFFF + 4 - 3 = 0x10000 has the high word 1 in DX and 0 in AX', age=0x14, kind=0, draws=[0xFFFF, 3, 4])
n5('5516: the other positions divide by the table byte `DS:12CF + position` (position 1: 10): t = w / 10 = 10, `076D(t / 2)` and `076D(t)`: the second word is the second answer + t - the first (2 + 10 - 1 = 11), kept when positive as a signed word; DX is the first answer',
   age=0x14, kind=1, draws=[0x64, 1, 2])
n5('5516: a second word that is not positive as a signed word is not stored: 1 + 10 - 30 = 0xFFED (the word +2 stays 0)', age=0x14, kind=1, draws=[0x64, 30, 1])
n5('5516: ... nor is 0 (0 + 10 - 10)', age=0x14, kind=1, draws=[0x64, 10, 0])
n5('5516: ... 0x8000 and above are negative: 0x7FFF + 0x7FFF - 0 = 0xFFFE is not stored', age=0x14, kind=2, table={2: 1}, draws=[0x7FFF, 0, 0x7FFF])
n5('5516: ... 0x7FFF is stored', age=0x14, kind=2, table={2: 1}, draws=[0x7FFF, 0, 0])
n5('5516: the quotient is unsigned (w = 0xFFFF over the divisor 1 is t = 0xFFFF) and its half is taken signed toward zero: -1 / 2 = 0', age=0x14, kind=3, table={3: 1}, draws=[0xFFFF, 4, 9])
n5('5516: the quotient 0x8001 is -32767: its half toward zero is -16383 (0xC001); the second word 0x8006 is negative', age=0x14, kind=3, table={3: 1}, draws=[0x8001, 4, 9])
n5('5516: the quotient 7: its half is 3', age=0x14, kind=3, table={3: 1}, draws=[7, 4, 9])
n5('5516: the position 14 (the table byte `DS:12CF + 14` is 0) with a word over 0: a divide fault (vector 0) after the flips and the draws; the word +0 is stored, the word +2 is 0 and there is no value', age=0x15, kind=14)
n5('5516: the position 14 with the word 0 does not divide: no fault (the check is on the word)', age=0x15, kind=14, coins=[0] * 240)
n5('5516: the divisor is the table byte: set to 3, the position 14 divides (0x33 / 3 = 0x11)', age=0x15, kind=14, table={14: 3})
n5('5516: the position is a byte as the divisor\'s index: 0xFF reads `DS:12CF + 255` (a byte over 0x77 gives t = 0)', age=0x14, kind=0xFF, draws=[0x77, 1, 2])
n5('5516: the rows are at 8 * id and 15 * id as 16-bit offsets: the id 0x2000 is the 8-byte row at the pointer (8 * 0x2000 = 0x10000) and the contract row 15 * 0x2000 = 0xE000 on', a=0x2000, off15=0x40)
n5('5516: the id 0x1112: 15 * 0x1112 = 0x1000E: the contract row 0xE from the pointer', a=0x1112)
n5('5516: the id 0xFFFF: the rows 8 and 15 bytes below the pointers', a=0xFFFF, off15=0x80)
n5('5516: the seed word is written at the pointer\'s offset: the id 0x1234 is the bytes 0x34, 0x12 there', a=0x1234, offs=0x7FFE)
n5('5516: the player 0: the rows at the pointers and the seed word 0', a=0)
n5('5516: the age 0xFF flips 236 times (the 16-bit counter reaches the age): the word +0 is 236', age=0xFF, draws=[1] * 244)


# ---- 6F7F

def n6(claim, m=1, kind=0, club=5, own=2, up=1, level=2, rec0=0x5A, seed=5, **kw):
    """`6F7F(m, kind)`: manager `m`'s club (5), its record's bytes +0x36 `up` and +0x37 `own` and the history level; the defaults give the title of the level."""
    rng = random.Random(seed)
    nm(claim, '6F7F', (m, kind), **screen_state(rng, m, club, own, up, level, rec0, **kw))


n6('6F7F: a nonzero kind: the five calls in order: `0B53(ds, 0x1318)`, `0BD2(cs, 0x6F65)` ("THE "), `12B1(kind, the week record\'s first byte)`, `0BD2(ss, bp - 0x204)` (the text `12B1` built) and `6EDF(ss, bp - 0x104, bp)`; AX is the last answer, DX untouched',
   kind=7, stubs={'1B55:6EDF': [0x1234]})
n6('6F7F: the two bytes `12B1` is given are pushed with AH as it is (not cleared): the answer of the `0BD2` before (0x9981) gives them the high byte 0x99', kind=7, stubs={'26C9:0BD2': [0x9981, 0]})
n6('6F7F: only the low byte of the kind counts: 0x0100 is 0 (the kind-0 branch)', kind=0x100)
n6('6F7F: the kind 0xFF is nonzero', kind=0xFF)
n6('6F7F: kind 0, the history byte equal to the record\'s byte +0x37, the byte +0x36 = 1 and the level 0: "THE " and the name `DS:DCE6` (16 bytes a level): `0B53(ds, 0x1318)`, `0BD2(cs, 0x6F65)`, `0BD2(ds, 0xDCE6)`, `6EDF(ss, bp - 0x104, bp)`', own=0, level=0)
n6('6F7F: ... the level 2: no "THE ": `0B53` then `0BD2(ds, 0xDCE6 + 32)` and `6EDF`')
n6('6F7F: ... the level is a signed byte: 0xFF is -1: the name at 0xDCE6 - 16', own=0xFF, level=0xFF)
n6('6F7F: ... 0x80 is -128: the name at 0xDCE6 - 0x800', own=0x80, level=0x80)
n6('6F7F: the level 0 and the byte +0x36 not 1 (0): nothing is called (level = own, not over): AX is (9 * m & 0xFF00) | the history byte', own=0, level=0, up=0)
n6('6F7F: the byte +0x36 = 2 is not 1: nothing is called when the levels are equal', up=2)
n6('6F7F: the history level over the record\'s level (3 > 2), the byte +0x36 not 1: "ON GAINING PROMOTION": `6EDF(cs, 0x6F6A, bp)`; AX is its answer', level=3, own=2, up=0)
n6('6F7F: ... with the byte +0x36 = 1 as well (the levels differ): the same line', level=3, own=2, up=1)
n6('6F7F: the history level under the record\'s level: nothing is called: AX is the history byte (m = 1)', level=1, own=2)
n6('6F7F: the compare is of signed bytes: the level 0x80 (-128) is not over 0', level=0x80, own=0, up=0)
n6('6F7F: ... the level 0 is over 0x80 (-128)', level=0, own=0x80, up=0)
n6('6F7F: ... the level 0x7F is over 0xFF (-1)', level=0x7F, own=0xFF, up=0)
n6('6F7F: ... the level 0xFF (-1) is not over 0x7F', level=0xFF, own=0x7F, up=0)
n6('6F7F: AX without a call is the high byte of 9 * m (on 16 bits) with the history byte: m = 0x1000 gives 0x9000 | the level 1', m=0x1000, level=1, own=2, club=7)
n6('6F7F: the club is the byte `DS:DCB9 + m`: the manager 0x2347 reads `DS:0` (the sum wraps at 16 bits)', m=0x2347, level=3, own=2, up=0)
n6('6F7F: the history byte is at `9 * m + 0x20` from the pointer on 16 bits: m = 0xFFFF reads 9 bytes below it (+ 0x20)', m=0xFFFF, level=3, own=2, up=0, offh=0x100)
n6('6F7F: the club record is at 62 * club - 62 from the pointer: the club 0 is 62 bytes below it', club=0, level=3, own=2, up=0)
n6('6F7F: the club 0xFF', club=0xFF, level=3, own=2, up=0)
n6('6F7F: the club record at the end of its segment', club=1, level=3, own=2, up=0, off62=0xFFC2)


# ---- 7432 and 7478

def n7(claim, value, clubs, **kw):
    nm(claim, '7432', (value, 0x1234), **raise_state(random.Random(5), value, clubs, **kw))


n7('7432: the first club from the list position 18 (the byte `DS:D7D5 + 0x12`) whose byte +0x38 is over the value gets the value: the clubs 3, 4, 5 with 8, 9, 10 and the value 8: club 4 gets 8; AX is 0x3E * club, DX keeps its high byte and its low byte is the value',
   8, [(3, 8), (4, 9), (5, 10)])
n7('7432: a club whose byte equals the value is not over it', 8, [(3, 8), (4, 8), (5, 9)])
n7('7432: the first club at once', 8, [(3, 9)])
n7('7432: the compare is of signed bytes: 0x80 (-128) and 0xFF (-1) are not over 0; 0x7F is', 0, [(3, 0x80), (4, 0xFF), (5, 0x7F)])
n7('7432: ... the value 0x80 (-128): the byte 0xFF (-1) is over it', 0x80, [(3, 0x80), (4, 0xFF)])
n7('7432: ... the value 0xFF (-1): 0 is over it', 0xFF, [(3, 0xFE), (4, 0)])
n7('7432: the value is a byte (the pushed word 0x0508 is 8)', 0x0508, [(3, 9)])
n7('7432: the list starts at the position 18: the club at the position 17 (over the value) is not read first: the club at the position 19 is the one set', 8, [(9, 0x20), (0, 0), (6, 0x20)], table_at=0x11)
n7('7432: the clubs are read one after the other: the tenth', 8, [(c, 5) for c in range(1, 10)] + [(10, 9)])
n7('7432: club 0 is the record 0x3E below the pointer (its byte +0x38 is 6 bytes below the pointer)', 8, [(0, 9)])
n7('7432: the record at the end of its segment', 8, [(3, 9)], off62=0xFFC2)
named('7432: the list is the byte table `DS:D7D5`: the offset wraps at the end of the data segment (position 0x282B reads `DS:0`): a hit there after 10,200 clubs of byte 0',
      *call('7432', (5, 0x77), steps=300000, **raise_state(random.Random(5), 5, [(7, 0x40)], table_at=0x282B, blank=True)))
named('7432: the position is a 16-bit word that wraps: the hit is at the position 5 after 65,500 clubs that are not over the value (club 0, byte 0)', *call('7432', (5, 0x77), steps=800000, **raise_state(random.Random(5), 5, [(7, 0x40)], table_at=5, blank=True)))
named('7432: the position 17 is the last of the round: a club over the value there is the one set when no other position has one', *call('7432', (5, 0x77), steps=800000, **raise_state(random.Random(5), 5, [(7, 0x40)], table_at=0x11, blank=True)))
named('7432: no club is over 0x7F (a signed byte): the loop goes round the 65,536 positions for ever (not ended in 800,000 instructions)', *call('7432', (0x7F, 0x77), steps=800000, **raise_state(random.Random(5), 0x7F, [(7, 0x7F)], blank=True)))
named('7432: ... nor when every byte is equal to the value (the compare is strict): here the value 0 and every club of the round has the byte 0', *call('7432', (0, 0x77), steps=800000, **raise_state(random.Random(5), 0, [(0, 0)], blank=True)))


def n8(claim, position, value, club, q, **kw):
    rng = random.Random(5)
    nm(claim, '7478', (position, value, 0x1234), **lower_state(rng, position, club, q, **kw))


n8('7478: the club is the byte at `DS:DCBC`\'s pointer + 2 * position - 6; its byte +0x38 is lowered to the value when over it: position 4 (the byte 2), the club 9 with 12, the value 7: 7; AX is (0x3E * 9 & 0xFF00) | 7, DX untouched', 4, 7, 9, 12)
n8('7478: a byte equal to the value is not changed (AX is (0x3E * 9 & 0xFF00) | 7)', 4, 7, 9, 7)
n8('7478: a byte under the value is not changed', 4, 7, 9, 5)
n8('7478: the compare is signed: 0xFF (-1) is under 7', 4, 7, 9, 0xFF)
n8('7478: ... 0x7F is over 0x80 (-128): it is set to 0x80', 4, 0x80, 9, 0x7F)
n8('7478: ... and 0xFF (-1) is over 0x80 (-128): it is set to 0x80', 4, 0x80, 9, 0xFF)
n8('7478: the position is a signed byte: 0xFD (-3) is the byte at 2 * (-3) - 6 = -12', 0xFD, 7, 9, 12)
n8('7478: the position 0x80 (-128): the byte at -262', 0x80, 7, 9, 12)
n8('7478: the position 0x7F (127): the byte at 248', 0x7F, 7, 9, 12)
n8('7478: the position is a byte (the word 0x0504 is 4)', 0x0504, 7, 9, 12)
n8('7478: the value is a byte (the word 0x0507 is 7)', 4, 0x0507, 9, 12)
n8('7478: club 0 is the record 62 bytes below the pointer', 4, 7, 0, 12)
n8('7478: the club 0xFF', 4, 7, 0xFF, 12)
n8('7478: the history pointer at the end of its segment (offsets wrap in the segment)', 4, 7, 9, 12, offh=0xFFF0)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    # 5516: the age against the loop, the position, the flips
    for age, kind, pattern in itertools.product((0x12, 0x13, 0x14, 0x15, 0x16, 0x20, 0xFF), (0, 1, 13, 14, 0xFF), ('none', 'all', 'alternate')):
        s = random.Random(age ^ kind)
        coins = {'none': [0] * 240, 'all': [1] * 240, 'alternate': [k & 1 for k in range(240)]}[pattern]
        cases.append(call('5516', (9,), junk=age, **generator_state(9, age, kind, coins, [s.randrange(1, 0x30) for _ in range(244)], None, s)))
    # 5516: the second word from the word and two answers, with the position 0 and a position of divisor 1, 2 and 3
    extremes = [0, 1, 2, 0x7FFF, 0x8000, 0x8001, 0xFFFF]
    for total, dv in itertools.product(extremes[1:], (0, 1, 2, 3)):
        for low, other in rng.sample(list(itertools.product(extremes, extremes)), 5):
            s = random.Random(total ^ low)
            kind = 0 if dv == 0 else 4
            cases.append(call('5516', (11,), junk=low, **generator_state(11, 0x14, kind, [1] * 240, [total, low, other], {4: dv} if dv else None, s)))
    # 5516: every position
    for kind in list(range(0, 24)) + [0x40, 0x7F, 0x80, 0xFF]:
        s = random.Random(kind)
        cases.append(call('5516', (12,), junk=kind, **generator_state(12, 0x16, kind, [1] * 240, [s.randrange(1, 0x300) for _ in range(244)], None, s)))
    # 5516: the ids against the pointers
    for a, off8, off15 in itertools.product((0x1111, 0x2000, 0x2001, 0x7FFF, 0xFFFF), (0, 0xFFF8, 0xFFFF), (0, 0xFFF1, 0xFFF4)):
        s = random.Random(a ^ off8)
        cases.append(call('5516', (a,), junk=1, **generator_state(a, 0x15, 5, [1] * 240, [0x31, 0x32, 0x33], None, s, off8=off8, off15=safe15(a, off15))))
    for _ in range(40):
        cases.append(case_5516(rng))
    # 6F7F: the levels against the record's, the byte +0x36, the kind
    for own, level, up in itertools.product((0, 1, 2, 0x7F, 0x80, 0xFF), (0, 1, 2, 0x7F, 0x80, 0xFF), (0, 1, 2)):
        s = random.Random(own * 7 + level)
        cases.append(call('6F7F', (2, 0), junk=own, **screen_state(s, 2, 9, own, up, level, 3)))
    for kind, rec0, m in itertools.product((0, 1, 0x100, 0x1200, 0x1201, 0x80, 0xFF), (0, 1, 0xFF), (0, 1, 0x1000, 0x1C72, 0x2347, 0x7FFF, 0x8000, 0xFFFF)):
        s = random.Random(kind ^ m)
        cases.append(call('6F7F', (m, kind), junk=m & 0xFF, **screen_state(s, m, 4, 0, 1, 0, rec0)))
    for m, club, offh, off62 in itertools.product((0, 0x1000, 0x2347, 0xFFFF), (0, 1, 0xB0, 0xFF), (0, 0xFFF0, 0xFFFF), (0, 0xFFC2, 0x8000)):
        s = random.Random(m ^ club)
        cases.append(call('6F7F', (m, 0), junk=club, **screen_state(s, m, club, 1, 1, 2, 0, offh=offh, off62=off62)))
    for _ in range(40):
        cases.append(case_6f7f(rng))
    # 7432: the byte of the first club against the value, both signed
    for value, q in itertools.product([0, 1, 7, 8, 9, 0x7E, 0x80, 0x81, 0xFE, 0xFF], BYTES):
        s = random.Random(value * 3 + q)
        cases.append(call('7432', (value, 0x55), junk=q, **raise_state(s, value, [(5, q), (6, 0x7F)])))
    for position in itertools.chain(range(0, 4), (0x10, 0x11, 0x12, 0x13, 0x100, 0x2000, 0x282A, 0x282B, 0x282C)):
        s = random.Random(position)
        cases.append(call('7432', (8, 0x55), junk=position & 0xFF, steps=900000, **raise_state(s, 8, [(5, 9)], table_at=position, blank=True)) if position >= 0x2000 else
                     call('7432', (8, 0x55), junk=position & 0xFF, **raise_state(s, 8, [(5, 9), (6, 9)], table_at=0x12 + position)))
    for _ in range(20):
        cases.append(case_7432(rng))
    # 7478: every position byte against the bytes
    for position, value, q in itertools.product((0, 1, 2, 3, 0x7F, 0x80, 0xFD, 0xFE, 0xFF), (0, 1, 7, 0x7F, 0x80, 0xFF), (0, 1, 7, 8, 0x7F, 0x80, 0xFF)):
        s = random.Random(position * 5 + value)
        cases.append(call('7478', (position, value, 0x1234), junk=q, **lower_state(s, position, 9, q)))
    for _ in range(30):
        cases.append(case_7478(rng))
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

ROUTINE_RANGE = {name: (entry[1], entry[5]) for name, entry in ORACLE.ENTRIES.items()}
DEAD = {}          # the instructions no input reaches (none: every instruction of the four routines is executed)


def instructions(name):
    """The addresses of the instructions of the routine (the cited ones)."""
    lo, hi = ROUTINE_RANGE[name]
    return [int(address, 16) for _, address, _ in CITED if lo <= int(address, 16) <= hi]


def coverage(name):
    """{'instructions': their number, 'executed': the ones executed so far by the cases run, 'missing': the others}: only meaningful after all the cases have been run."""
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

def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': ' '.join(':'.join([c[0]] + [hex(w) for w in c[1:]]) for c in want['calls']),
                    'balanced': want['balanced'], 'changed': {k: [list(p) for p in v] for k, v in want['diff'].items()}})
    return {'task': 'T492', 'what': 'the answer ([AX, DX]; ["#DE"] for a divide fault; null for a routine that does not return in the instructions it may take), the calls to the stubbed callees (names and the words '
                                    'read, in order) and the bytes written (data segment, regions, the routine\'s frame) by 1B55:5516, 1B55:6F7F, 1B55:7432 and 1B55:7478 run as machine code from the listing bytes',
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
        print('FAIL', p)
    if problems:
        return 1
    c = counts()
    cov = {name: coverage(name) for name in NAMES}
    print(f'T492 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
