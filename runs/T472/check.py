#!/usr/bin/env python3
"""T472: three season-end routines, read as machine code: `01EF:1EAA` (gives the clubs of a range of the club list their level and place and records the level moves in the caller's frame),
`01EF:21F0` (the Hoare quicksort of the club list by byte +0x34 of the club record; it calls itself) and `01EF:25BC` (the saturating add into byte +0x34 of a club record): the listing they are run from, the
rule the finding states (`model.py`) and the routines' machine code (the country test `1B55:1B8E` a stub with scripted answers; the recursion of `21F0` runs for real).

    python3 runs/T472/check.py --check       the listing (digests of the routines, every instruction of them, the return of the stubbed callee), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls, the data segment, the regions, the stack) and the record
    python3 runs/T472/check.py --record      write season-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't472_{name}', HERE / f'{name}.py')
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
    """The stack bytes that are compared: from the bottom of the routine's frame up, but the saved bp and the return address (the routine writes under them only through its own frame). `1EAA` writes through
    the caller's frame pointer anywhere: all the segment below its frame is compared but the six bytes of its call of `1B8E`; `21F0`'s deeper frames (its recursion) are dead and not compared."""
    bp = bp_of(name)
    bottom = bp - ORACLE.ENTRIES[name][8]
    above = (bp + 2 + 2, 0x10000)
    if name == '1EAA':
        return [(0, bottom - 6), (bottom, bp), above]
    return [(bottom, bp), above]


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
WORDS = [0, 1, 2, 3, 5, 0x7F, 0x80, 0xFE, 0xFF, 0x100, 0x101, 0x1FF, 0x7FFF, 0x8000, 0xFF00, 0xFF01, 0xFFF6, 0xFFFE, 0xFFFF]
TABLE, CLUB62, STATE = 0xD7D5, 0xD7C2, 0xD7D2
SCORE, LEVEL, PLACE = 0x34, 0x37, 0x36            # the club record's bytes
BP = {'1EAA': 0xFFE4, '21F0': 0xFFE6, '25BC': 0xFFE6}       # the frame pointer of each routine at its entry in the harness
LEVEL_BYTES = [0, 1, 2, 3, 4, 5, 6, 0x7F, 0x80, 0x85, 0xFB, 0xFF]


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


def case_25bc(rng, club=None, value=None, score=None):
    """`25BC(club, value, frame)`: byte +0x34 of the club's record gets `value` added (saturating)."""
    club = rng.choice([0, 1, 2, 3, 0x7F, 0xB0, 0xFF, 0x100, 0x422, 0x8000, 0xFFFF, rng.randrange(65536)]) if club is None else club
    value = rng.choice(WORDS + [rng.randrange(65536), rng.randrange(256)]) if value is None else value
    score = rng.choice([0, 1, 0x7F, 0x80, 0xF0, 0xFE, 0xFF, 0x0A, rng.randrange(256)]) if score is None else score
    off = rng.choice(OFFSETS + [rng.randrange(65536)])
    at = record_at(off, club)
    club62 = {}
    junk(rng, club62, at, SCORE - 3, SCORE + 4)
    put(club62, at + SCORE, score)
    return call('25BC', (club, value, rng.choice([0, 0xFFE4, 0x1234, rng.randrange(65536)])), ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'club62': off}, junk=rng.randrange(1000), club62=club62)


def list_state(rng, low, count, clubs, keys, off, ties=True):
    """The data segment's club list for the positions `low ...` (the clubs of `clubs`, in order) and the keys (byte +0x34) of the clubs in the region."""
    ds, club62 = {}, {}
    for k, club in enumerate(clubs):
        ds[(TABLE + low + k) & 0xFFFF] = club
    for club in set(clubs):
        at = record_at(off, club)
        junk(rng, club62, at, SCORE - 3, SCORE + 4)
        put(club62, at + SCORE, keys[club])
    return ds, club62


def case_21f0(rng, size=None, low=None, keys=None):
    """The sort of `size` positions from `low` of a list of clubs with keys from a small set (ties) or any byte."""
    size = rng.choice([1, 2, 3, 4, 5, 8, 12, 20, 33, rng.randrange(1, 40), rng.randrange(1, 40), 176]) if size is None else size
    low = rng.choice([1, 1, 2, 0x10, 0x2820, 0x2828, 0x5000, rng.randrange(1, 0x7000)]) if low is None else low
    off = rng.choice(OFFSETS + [rng.randrange(65536)])
    pool = rng.sample(range(0, 256), rng.randrange(1, 12)) if size < 100 else list(range(1, 177))
    levels = rng.choice([[0, 1, 2, 3], [0xFF, 0x80, 0x7F, 0], list(range(256))])
    keys = {c: rng.choice(levels) for c in pool} if keys is None else keys
    clubs = [rng.choice(pool) for _ in range(size)]
    if size >= 100:
        clubs = rng.sample(pool, size)
    # the positions before and after the range hold junk clubs too (a scan that leaves the range reads them)
    around = [rng.choice(pool) for _ in range(2)]
    ds, club62 = list_state(rng, low - 2, size + 4, around[:1] * 2 + clubs + around[1:] * 2, {c: keys.get(c, rng.randrange(256)) for c in pool}, off)
    return call('21F0', (low, (low + size - 1) & 0xFFFF, rng.choice([0xFFE4, 0, rng.randrange(65536)])), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'club62': off}, junk=rng.randrange(1000), club62=club62)


def stores_ok_1eaa(frame, levels):
    """Whether the stores of `1EAA` through the frame pointer (the counters at frame + level - 0x5c and - 0x64, the lists at frame + 6 level + counter - 0x2b and - 0x55 for any counter byte) stay out of the
    routine's own frame, its saved bp, return address and arguments and the six bytes its call of `1B8E` pushes (a case never writes there)."""
    bp = BP['1EAA']
    danger = {a & 0xFFFF for a in range(bp - 0x12, bp + 0xC)}
    for s in {sext8(v) for v in levels} | {6}:
        for a in [frame + s - 0x5C, frame + s - 0x64] + [frame + 6 * s + c + d for c in range(256) for d in (-0x2B, -0x55)]:
            if a & 0xFFFF in danger:
                return False
    return True


def case_1eaa(rng, first=None, size=None, level=None):
    """`1EAA(first, last, level, frame)` on a range of the club list: clubs from a small palette (a club may come twice), old levels, the season byte, the answers of the country test."""
    size = rng.choice([1, 2, 3, 5, 8, 16, rng.randrange(1, 30), rng.randrange(1, 30)]) if size is None else size
    first = rng.choice([0, 1, 1, 17, 97, 0x2000, 0xD7D5, 0xFFE0, 0xFFF0, rng.randrange(65536)]) if first is None else first
    last = first + size - 1
    if last > 0xFFFF:
        first, last = 0xFFFF - size + 1, 0xFFFF
    level = rng.choice(LEVEL_BYTES + [0x105, 0x205, 0x1FF, 0xFF05, rng.randrange(65536)]) if level is None else level
    off, offs = rng.choice(OFFSETS + [rng.randrange(65536)]), rng.choice(OFFSETS + [rng.randrange(65536)])
    pool = rng.sample(range(0, 256), rng.randrange(1, 9))
    clubs = [rng.choice(pool) for _ in range(size)]
    ds, club62, state = {}, {}, {}
    for k, club in enumerate(clubs):
        ds[(TABLE + first + k) & 0xFFFF] = club
    olds = {}
    for club in pool:
        at = record_at(off, club)
        junk(rng, club62, at, 0x33, 0x3A)
        olds[club] = rng.choice(LEVEL_BYTES + [rng.randrange(256)])
        put(club62, at + LEVEL, olds[club])
    junk(rng, state, offs, 0, 4)
    put(state, offs + 1, rng.choice([1, 1, 0, 2, 0xFF, rng.randrange(256)]))
    for _ in range(100000):
        frame = rng.choice([0xFF00, 0xFFF0, 0xFFFF, 0, 1, 0x8000, 0x0800, 0xFF80, 0xFFA0, 0xFFC0, 0xFC00, 0x0100, rng.randrange(65536)])
        if stores_ok_1eaa(frame, [level & 0xFF] + list(olds.values())):
            break
    ss = {}
    if rng.random() < .4:               # the caller's counters near the byte's end: they wrap
        for s in range(-3, 9):
            ss[(frame + s - 0x5C) & 0xFFFF] = rng.choice([0, 0xFE, 0xFF])
            ss[(frame + s - 0x64) & 0xFFFF] = rng.choice([0, 0xFE, 0xFF])
    answers = [rng.choice([0, 1, 0x100, 0xFF00, 0xFF, 0x80, 0x180, 0x1234, rng.randrange(65536)]) for _ in range(size)]
    return call('1EAA', (first, last, level, frame), ds=ds, ss=ss, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'club62': off, 'rec': offs}, script={'1B8E': answers}, junk=rng.randrange(1000),
                club62=club62, rec=state)


CASES = {'1EAA': case_1eaa, '21F0': case_21f0, '25BC': case_25bc}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


C62_OFF, REC_OFF = 0x80, 0x200          # the offsets the data segment's far pointers hold by default


def score(club, value, off=C62_OFF):
    """The club's record with byte +0x34 `value`: {offset: byte} of the region club62."""
    return {(record_at(off, club) + SCORE) & 0xFFFF: value}


def add(claim, club, value, current, off=C62_OFF, **kw):
    nm(claim, '25BC', (club, value, 0x1234), club62=score(club, current, off), offsets={'club62': off}, **kw)


add('25BC: byte +0x34 of the club\'s record (the pointer + 62 club - 10) gets the value added: 10 + 20 = 30; AX ends as 62 club, DL as the low byte of the value (the add path)', 5, 20, 10)
add('25BC: a sum of 0xFF is kept', 5, 0x0F, 0xF0)
add('25BC: a sum of 0x100 saturates to 0xFF (and DL, DX are not touched: the saturating path does not load the value)', 5, 0x10, 0xF0)
add('25BC: a value of 0 adds nothing and still takes the add path', 5, 0, 0x77)
add('25BC: the value is a word: 0x100 added to 5 saturates (a byte add would add 0)', 5, 0x100, 5)
add('25BC: the sum is a 16-bit word: 10 + 0xFFF6 wraps to 0, which is not above 0xFF, so the BYTE add of the low byte 0xF6 runs and the byte wraps to 0 (not 255)', 5, 0xFFF6, 10)
add('25BC: the sum of 0 + 0xFFFF wraps to 0xFFFF: above 0xFF, saturates', 5, 0xFFFF, 0)
add('25BC: 1 + 0xFFFF wraps to 0: the byte add of 0xFF gives 0', 5, 0xFFFF, 1)
add('25BC: 255 + 0xFF01 wraps to 0x0FF... no: 0xFF01 + 0xFF = 0x10000 wraps to 0, the byte add of 0x01 gives 0 (255 + 1)', 5, 0xFF01, 0xFF)
add('25BC: a score above 0x7F is unsigned: 0x80 + 0x7F = 0xFF kept', 5, 0x7F, 0x80)
add('25BC: club 0 is the record 62 bytes before the pointer', 0, 9, 3)
add('25BC: a club above 0xFF is a word: 62 club is taken at 16 bits (0x422 * 62 = 0x1003C: the record 0x3C bytes from the pointer)', 0x422, 9, 3)
add('25BC: the record is at the pointer + 62 club - 10 wrapped at 16 bits (pointer 0xFFF0)', 5, 9, 3, off=0xFFF0)
add('25BC: the pointer 0 and club 0: the byte is at 0xFFC2 + 0x34 - 0x3E... (wrap below the pointer)', 0, 9, 3, off=0)
nm('25BC: the third word pushed (the frame) is not used and AX, DX are the call\'s: AX = 62 club', '25BC', (7, 1, 0xFFFF), club62=score(7, 0), ax=0x1111)


def sorted_list(low, clubs, keys, off=C62_OFF, ds=None, **kw):
    """The state of a call of `21F0(low, high, frame)` on the positions `low ...` of the club list; `keys` {club: byte +0x34}."""
    ds, club62 = dict(ds or {}), {}
    for k, club in enumerate(clubs):
        ds[(TABLE + low + k) & 0xFFFF] = club
    for club, v in keys.items():
        club62[(record_at(off, club) + SCORE) & 0xFFFF] = v
    return dict(ds=ds, club62=club62, offsets={'club62': off}, **kw)


def nm21(claim, low, clubs, keys, high=None, frame=0xFFE4, **kw):
    nm(claim, '21F0', (low, (low + len(clubs) - 1) & 0xFFFF if high is None else high, frame), **sorted_list(low, clubs, keys, **kw))


K6 = {1: 10, 2: 40, 3: 25, 4: 5, 5: 40, 6: 60}
nm21('21F0: six clubs with a tie (2 and 5 hold 40): sorted by byte +0x34, highest first; the recursion on both halves is a call each (every call listed)', 1, [1, 2, 3, 4, 5, 6], K6)
nm21('21F0: the list already in order (highest first): the swaps still run (i meets j at the pivot) and the order stays', 1, [6, 2, 5, 3, 1, 4], K6)
nm21('21F0: the list in the opposite order', 1, [4, 1, 3, 5, 2, 6], K6)
nm21('21F0: all keys equal: every pair is swapped (the list is reversed pair by pair) and the sort is not stable', 1, [1, 2, 3, 4, 5, 6, 7], {c: 9 for c in range(1, 8)})
nm21('21F0: two clubs with equal keys swap', 1, [8, 9], {8: 3, 9: 3})
nm21('21F0: two clubs in order do swap with themselves (i = j at the pivot): the list is unchanged and the pivot word and the swap word are kept', 1, [8, 9], {8: 7, 9: 3})
nm21('21F0: one position: low = high, the pivot is that club, i and j meet and swap with themselves, i = 2 and j = 0, no recursion', 1, [3], {3: 5})
nm21('21F0: the key is an unsigned byte: 0x80 and 0xFF come before 0x7F', 1, [1, 2, 3, 4], {1: 0x7F, 2: 0x80, 3: 0xFF, 4: 0})
nm21('21F0: the same club twice in the list (one record, one key)', 1, [2, 2, 3, 2, 3], {2: 7, 3: 9})
nm21('21F0: club 0 is the record 62 bytes before the pointer', 1, [0, 1, 2], {0: 4, 1: 8, 2: 6})
nm21('21F0: the third word pushed (the frame) goes unchanged into every recursive call', 1, [1, 2, 3, 4, 5, 6], K6, frame=0x4321)
nm21('21F0: the list is in the data segment at DS:D7D5 + position: positions 0x10 to 0x15', 0x10, [1, 2, 3, 4, 5, 6], K6)
nm21('21F0: the position is a word and the list byte is at DS:D7D5 + position wrapped at 16 bits: positions 0x2828 to 0x282D cross the end of the data segment', 0x2828, [1, 2, 3, 4, 5, 6], K6)
nm21('21F0: low above high: the pivot is at (low + high) >> 1, below low; the scans run from low up and from high down', 5, [1, 2, 3, 4, 5, 6], K6, high=4)
nm('21F0: the middle is (low + high) >> 1 with the carry dropped: the range 0x8002 ... 0x8003 takes its pivot from position 2 (club 3, key 5), not from 0x8002; no swap, the list stays', '21F0', (0x8002, 0x8003, 0xFFE4),
   **sorted_list(0x8002, [4, 5], {3: 5, 4: 9, 5: 2}, ds={TABLE + 2: 3}))
nm('21F0: a deep list: positions 1 ... 176 of 176 distinct clubs (the real call, `22CE`): sorted, every club once', '21F0', (1, 0xB0, 0xFFE4),
   **sorted_list(1, list(range(1, 177)), {c: (c * 37 + 11) & 0xFF for c in range(1, 177)}))
nm('21F0: 176 clubs with only four different keys: many ties, the permutation of the unstable sort', '21F0', (1, 0xB0, 0xFFE4),
   **sorted_list(1, list(range(1, 177)), {c: (c * 7) % 4 for c in range(1, 177)}))
nm('21F0: 176 clubs already in order (highest first)', '21F0', (1, 0xB0, 0xFFE4), **sorted_list(1, list(range(1, 177)), {c: 255 - c for c in range(1, 177)}))
nm('21F0: 176 clubs in the opposite order', '21F0', (1, 0xB0, 0xFFE4), **sorted_list(1, list(range(1, 177)), {c: c for c in range(1, 177)}))


def zero_frame(frame):
    """The caller's four tables (7 + 7 counters and two lists of 42 bytes: frame - 0x64 ... frame - 1) cleared, as `2142` clears them."""
    return {(frame + d) & 0xFFFF: 0 for d in range(-0x64, 0)}


def season(first, clubs, level, olds, state=2, answers=None, frame=0xFF00, ss=None, last=None, off=C62_OFF, offs=REC_OFF, places=None, zero=True):
    """The state of a call of `1EAA(first, last, level, frame)` over the positions `first ...` holding `clubs`: the old levels `olds` {club: byte +0x37} (and `places`), byte +1 of the state record (the
    season counter), the answers of the country test, the caller's tables cleared."""
    club62, rec, ds = {}, {}, {}
    for k, club in enumerate(clubs):
        ds[(TABLE + first + k) & 0xFFFF] = club
    for club, v in olds.items():
        put(club62, record_at(off, club) + LEVEL, v)
        put(club62, record_at(off, club) + PLACE, (places or {}).get(club, 0x77))
    put(rec, offs + 1, state)
    return dict(ds=ds, ss={**(zero_frame(frame) if zero else {}), **(ss or {})}, offsets={'club62': off, 'rec': offs}, script={'1B8E': answers or []}, club62=club62, rec=rec)


def nm1(claim, first, clubs, level, olds, last=None, frame=0xFF00, **kw):
    nm(claim, '1EAA', (first, first + len(clubs) - 1 if last is None else last, level, frame), **season(first, clubs, level, olds, frame=frame, **kw))


nm1('1EAA: the first season (state byte +1 is 1): each club of the range gets byte +0x37 = the level and byte +0x36 = its count (1, 2, 3) when the level is below 5, and the caller\'s tables are not touched',
    1, [4, 5, 6], 2, {4: 0, 5: 1, 6: 3}, state=1)
nm1('1EAA: a later season, no change of level: nothing is recorded', 1, [4, 5, 6], 2, {4: 2, 5: 2, 6: 2}, state=2)
nm1('1EAA: a club that moves to a better level (old 3, new 1) is recorded in the row of the new level of the first list: the counter byte at frame + new - 0x5c is 1, the club at frame + 6 new + 1 - 0x2b; DX ends as the counter',
    1, [4], 1, {4: 3})
nm1('1EAA: three clubs moving up to level 1 fill the entries 1, 2, 3 of its row', 1, [4, 5, 6], 1, {4: 3, 5: 4, 6: 2})
nm1('1EAA: a club that moves to a worse level (old 1, new 3) is recorded in the row of the OLD level of the second list: the counter at frame + old - 0x64, the club at frame + 6 old + 1 - 0x55',
    1, [4], 3, {4: 1})
nm1('1EAA: moves up and down in one range, the counters are separate', 1, [4, 5, 6, 7], 2, {4: 0, 5: 4, 6: 3, 7: 1})
nm1('1EAA: seven clubs moving to level 0 write the seventh entry over the first of the next row (no guard: the row holds 6)', 1, [1, 2, 3, 4, 5, 6, 7], 0, {c: 3 for c in range(1, 8)})
nm1('1EAA: the counter is a byte: 0xFF + 1 is 0, the club goes to entry 0 of the row (frame + 6 new - 0x2b)', 1, [4], 1, {4: 3}, frame=0xFE00, ss={0xFE00 + 1 - 0x5C: 0xFF})
nm1('1EAA: the counter 0xFE gives entry 0xFF', 1, [4], 1, {4: 3}, frame=0xFE00, ss={0xFE00 + 1 - 0x5C: 0xFE})
nm1('1EAA: a club twice in the range: the second time its old level is the new one, so it is not recorded again, and its place is the count of the second position', 1, [4, 4], 1, {4: 3})
nm1('1EAA: level 5, the country test passes (AL nonzero): byte +0x37 is 5 and the place 0 (5 is not below 5)', 1, [4], 5, {4: 2}, answers=[1])
nm1('1EAA: level 5, the country test fails (AL 0): byte +0x37 is 6 and the place 0; the club is recorded as moving from its old level to 6', 1, [4], 5, {4: 2}, answers=[0])
nm1('1EAA: only AL of the answer counts: 0x100 is a failure, 0xFF00 too, 0x0001 a pass, 0x0080 a pass', 1, [4, 5, 6, 7], 5, {4: 2, 5: 2, 6: 2, 7: 2}, answers=[0x100, 0xFF00, 1, 0x80])
nm1('1EAA: a callee the script gives no answer for returns 0 (the harness\'s default): the test fails and the club goes to level 6', 1, [4], 5, {4: 2})
nm1('1EAA: the test is called with the club (a word) for each position of level 5, in the order of the list, and not for another level', 1, [4, 5, 4], 5, {4: 2, 5: 2}, answers=[1, 0, 1])
nm1('1EAA: only the low byte of the level word is compared with 5 and stored: 0x105 calls the test and stores 5 (or 6)', 1, [4], 0x105, {4: 2}, answers=[1])
nm1('1EAA: level 4 is below 5: the place is the count; level 6 is not: the place is 0', 1, [4, 5], 6, {4: 4, 5: 5})
nm1('1EAA: the level is a signed byte: 0x80 is below 5 (the place is the count), the old byte 0xFF is -1: the move from 0xFF to 0 is a worse one (row old = -1 of the second list, below its base)', 1, [4], 0, {4: 0xFF})
nm1('1EAA: the new level 0xFF (-1) from the old 0: a better level: the row -1 and the counter at frame - 1 - 0x5c', 1, [4], 0xFF, {4: 0})
nm1('1EAA: the new level 0x80 (-128) from the old 0x7F (127) is a better level (signed compare)', 1, [4], 0x80, {4: 0x7F})
nm1('1EAA: the new level 6 from the old 6: nothing; from 5: a worse move', 1, [4, 5], 6, {4: 6, 5: 5})
nm('1EAA: the first position above the last (unsigned): nothing is done, AX is the first, the counter 1 and the last are the frame\'s only writes', '1EAA', (5, 4, 3, 0xFF00),
   **season(5, [4], 3, {4: 1}))
nm('1EAA: first 0x8000 above last 0x7FFF: the compare is unsigned: nothing is done', '1EAA', (0x8000, 0x7FFF, 3, 0xFF00), **season(0x8000, [4], 3, {4: 1}))
nm('1EAA: first 0x7FFF below last 0x8000: the range is run (two positions)', '1EAA', (0x7FFF, 0x8000, 3, 0xFF00), **season(0x7FFF, [4, 5], 3, {4: 1, 5: 1}))
nm1('1EAA: one position: first = last', 3, [4], 1, {4: 2})
nm1('1EAA: the list byte at DS:D7D5 + position, 16 bits: positions 0xFFFE, 0xFFFF', 0xFFFE, [4, 5], 1, {4: 2, 5: 2})
nm1('1EAA: the frame pointer is a word and the stores wrap: frame 0x0020 puts the counter at 0xFFC5 and the club at 0xFFFC', 1, [4], 1, {4: 3}, frame=0x0020)
nm1('1EAA: the stack above the arguments is the caller\'s: a list entry stored there (0xFFF4) stays', 1, [4], 1, {4: 3}, frame=0x0018)
nm1('1EAA: the season byte is read at the pointer + 1 of the state record: 2 records a move, 1 does not, 0 does, 0xFF does', 1, [4], 1, {4: 3}, state=0xFF)
nm1('1EAA: state byte 0', 1, [4], 1, {4: 3}, state=0)
nm('1EAA: the place of the first club is 1 for each call (the count starts at 1 in each call): levels 0 of the range 17 ...', '1EAA', (17, 18, 1, 0xFF00), **season(17, [4, 5], 1, {4: 1, 5: 1}, state=1))
nm('1EAA: club records at the pointer + 62 club - 62: the club 0 and the club 0xFF', '1EAA', (1, 2, 2, 0xFF00), **season(1, [0, 0xFF], 2, {0: 0, 0xFF: 1}))
nm('1EAA: the records at a pointer 0xFFC1 wrap in the region', '1EAA', (1, 1, 2, 0xFF00), **season(1, [3], 2, {3: 0}, off=0xFFC1))
nm('1EAA: the state record at the pointer 0xFFFF: byte +1 is at offset 0', '1EAA', (1, 1, 2, 0xFF00), **season(1, [3], 2, {3: 0}, offs=0xFFFF))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 25BC: every score against every value near the edges of the byte and the word
    scores = [0, 1, 0x7F, 0x80, 0xF0, 0xFE, 0xFF]
    values = [0, 1, 2, 0x0F, 0x10, 0x7F, 0x80, 0xFE, 0xFF, 0x100, 0x101, 0x1FF, 0x7FFF, 0x8000, 0xFEFF, 0xFF00, 0xFF01, 0xFF02, 0xFF7F, 0xFF80, 0xFFF0, 0xFFFE, 0xFFFF]
    for sc, v in itertools.product(scores, values):
        cases.append(case_25bc(rng, club=rng.choice([1, 2, 0x422]), value=v, score=sc))
    for club, off in itertools.product((0, 1, 0xFF, 0x100, 0x422, 0x1000, 0x8000, 0xFFFF), (0, 0x80, 0xFFC1, 0xFFC2, 0xFFFF)):
        cases.append(call('25BC', (club, 5, 0), club62=score(club, 3, off), offsets={'club62': off}, junk=club))
    # 21F0: shapes of lists against the sort
    for size, shape in itertools.product((1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 31, 64, 100), ('up', 'down', 'same', 'two', 'organ', 'rand')):
        clubs = list(range(1, size + 1))
        keys = {'up': lambda c: c * 2 % 256, 'down': lambda c: 255 - c, 'same': lambda c: 9, 'two': lambda c: c % 2 * 100, 'organ': lambda c: min(c, size - c) * 3,
                'rand': lambda c: rng.randrange(256)}[shape]
        cases.append(call('21F0', (1, size, 0xFFE4), **sorted_list(1, clubs, {c: keys(c) for c in clubs}), junk=size))
    for low, size in itertools.product((1, 2, 0x2827, 0x2828, 0x2829, 0x3000, 0x7000, 0x7F00), (1, 2, 3)):
        cases.append(case_21f0(rng, size=size, low=low))
    for low, high in ((5, 4), (2, 1), (10, 3), (3, 3), (0x2829, 0x2828), (0x3000, 0x3001), (0x3001, 0x3000), (20, 20), (17, 18)):
        window = list(range(1, 33))
        ds = {(TABLE + low - 16 + k) & 0xFFFF: window[k] for k in range(32)}
        club62 = {(record_at(C62_OFF, c) + SCORE) & 0xFFFF: (c * 29 + 3) & 0xFF for c in window}
        cases.append(call('21F0', (low, high, 0xFFE4), ds=ds, club62=club62, junk=low & 0xFF))
        club62 = {(record_at(C62_OFF, c) + SCORE) & 0xFFFF: 7 for c in window}
        cases.append(call('21F0', (low, high, 0xFFE4), ds=ds, club62=club62, junk=1 + high & 0xFF))
    for _ in range(40):
        cases.append(case_21f0(rng, size=rng.randrange(1, 60)))
    for off in OFFSETS:
        cases.append(call('21F0', (1, 6, 0xFFE4), **sorted_list(1, [1, 2, 3, 4, 5, 6], K6, off=off)))
    # 1EAA: the levels against the old levels, the season byte, the answers
    for new, old, state in itertools.product(LEVEL_BYTES + [5], LEVEL_BYTES, (1, 2)):
        cases.append(call('1EAA', (1, 2, new, 0xFF00), **season(1, [4, 5], new, {4: old, 5: old ^ 1}, state=state, answers=[0, 1]), junk=new))
    for level, answers in itertools.product((5, 0x105, 4, 6), ([0, 0, 0], [1, 1, 1], [0x100, 0xFF00, 1], [0xFF, 1, 0], [0x80, 0x180, 0x7F], [])):
        cases.append(call('1EAA', (3, 5, level, 0xFF00), **season(3, [7, 8, 7], level, {7: 2, 8: 6}, answers=answers), junk=level))
    for first, last in ((1, 1), (1, 2), (2, 1), (0, 0), (0xFFFF, 0xFFFF), (0xFFFE, 0xFFFF), (0xFFFF, 0), (0x8000, 0x8000), (0x7FFF, 0x8000), (0x8000, 0x7FFF), (0x100, 0xFF), (0xFF, 0x100), (176, 176), (97, 100)):
        clubs = [3 + k for k in range(max(0, min(last - first + 1, 6)))]
        cases.append(call('1EAA', (first, last, 2, 0xFF00), **season(first, clubs, 2, {3 + k: k for k in range(6)}), junk=first & 0xFF))
    for new, old, base in itertools.product((0, 1, 3, 6, 0x7F, 0x80, 0xFF), (0, 2, 5, 6, 0x81, 0xFF), (0, 0xFD, 0xFE, 0xFF)):
        if new != old:
            row = [(0xFE00 + sext8(new) - 0x5C) & 0xFFFF, (0xFE00 + sext8(old) - 0x64) & 0xFFFF]
            cases.append(call('1EAA', (1, 1, new, 0xFE00), **season(1, [9], new, {9: old}, frame=0xFE00, ss={row[0]: base, row[1]: base}), junk=base))
    for frame in range(0xFF00, 0xFFFF, 0x13):
        if stores_ok_1eaa(frame, [0, 1, 6]):
            cases.append(call('1EAA', (1, 3, 1, frame), **season(1, [4, 5, 6], 1, {4: 3, 5: 0, 6: 6}, frame=frame), junk=frame & 0xFF))
    for frame in range(0, 0x10000, 0x155):
        if stores_ok_1eaa(frame, [0, 1, 2, 3, 6]):
            cases.append(call('1EAA', (1, 3, 2, frame), **season(1, [4, 5, 6], 2, {4: 3, 5: 0, 6: 6}, frame=frame), junk=frame & 0xFF))
    for off, offs in itertools.product((0, 0x80, 0xFFC1, 0xFFFF, 0x8000), (0, 0xFFFE, 0xFFFF, 0x200)):
        cases.append(call('1EAA', (1, 2, 2, 0xFF00), **season(1, [3, 4], 2, {3: 0, 4: 5}, off=off, offs=offs), junk=1))
    for size, level in itertools.product((127, 128, 129, 255, 256, 257, 300), (1, 6)):          # the count is a word, the place its low byte
        cases.append(call('1EAA', (1, size, level, 0xFE00), **season(1, [3 + k % 4 for k in range(size)], level, {3: 0, 4: 2, 5: 5, 6: 6}, frame=0xFE00, state=1 + size % 2), junk=size))
    for _ in range(40):
        cases.append(case_1eaa(rng))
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
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': [list(c) for c in want['calls']], 'balanced': want['balanced'],
                    'changed': {k: [list(p) for p in v] for k, v in want['diff'].items()}})
    return {'task': 'T472', 'what': 'the answer (AX and DX), the calls to the stubbed callee and to the routine itself (names and the words read, in order) and the bytes written (data segment, regions, '
                                    'the routine\'s frame and the caller\'s stack) by 01EF:1EAA, 01EF:21F0 and 01EF:25BC run as machine code from the listing bytes',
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
    print(f'T472 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
