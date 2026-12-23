#!/usr/bin/env python3
"""T488: four squad routines read as machine code: `0AB9:8D6F` (the PLAYER DETAILS panel: F212 to F214), `1998:15FA` (the weekly loop that gives the injury step to the players of the clubs without a
fixture: F194), `1B55:20B1` (the setter of a (club, count) pair of the form state: F153) and `1B55:223F` (the per-match update of the form counters, the league table and the club record: F153, F159): the
listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee of `8D6F` and `15FA` a stub with scripted answers).

    python3 runs/T488/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls, the data segment, the regions, the stack), the instructions the cases
                                             execute and the record
    python3 runs/T488/check.py --record      write squad2-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't488_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'squad2-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = {'8D6F': [(1, 130), (2, 130)], '15FA': [(1, 14), (2, 14)], '20B1': [(1, 60), (2, 60)], '223F': [(1, 60), (2, 60)]}       # {routine: [(seed, calls)]}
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
        CACHE[key] = {'value': [got['ax'], got['dx']] if ORACLE.ENTRIES[name][7] else [got['ax']], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new, name, args)}
    return CACHE[key]


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'ss': bytes(out['ss'])}
    return {'value': list(value), 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new, name, args)}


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
BUFPTR = {0xDD5C: 0x34, 0xDD5D: 0x12, 0xDD5E: 0x78, 0xDD5F: 0x56}      # the panel's buffer `DS:DD5C`: the far pointer 0x5678:0x1234
BYTES = [0, 1, 2, 3, 4, 5, 0x14, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF]
WORDS = [0, 1, 2, 0xB, 0xC, 0x14, 0xFF, 0x100, 0x1234, 0x7F80, 0x8000, 0xFF01, 0xFFFF]
PLAYERS = [1, 2, 3, 0x10, 0xFF, 0x100, 0x101, 0x1111, 0x1112, 0x2000, 0x2001, 0x4444, 0x7FFF, 0x8000, 0xFFFF]
EVEN = [0, 2, 0x80, 0x8000, 0xFFC2, 0xFFF0, 0xFFF8, 0xFFFE, 0x7FFE, 0x1234]          # the offsets of tables whose words are read: even, so that no word is read across the end of the region
ANY = [0, 1, 2, 0x40, 0x7FFF, 0x8000, 0xFFC1, 0xFFF0, 0xFFF1, 0xFFF8, 0xFFFE]        # the offsets of tables read by bytes
PANEL = ORACLE.PANEL_STUBS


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


# ---- 8D6F: the panel

def panel_answer(rng, callee):
    if callee in ('1B55:483C', '1B55:485D'):
        return (word_pick(rng, WORDS), {'dx': word_pick(rng, WORDS)})
    if callee == '1B55:4DC2':
        return word_pick(rng, [0, 11, 12, 23, 24, 71, 0x7F, 0x1234, 0xFFFF])
    if callee == '24BC:04FA':
        return word_pick(rng, [0, 1, 5, 16, 32, 0x40, 0x7F, 0xFFFF])
    if callee == '1B55:4E0C':
        return word_pick(rng, [0, 1, 5, 0x7F, 0xFF, 0x100, 0x1201])
    if callee == '1B55:4E81':
        return word_pick(rng, [0, 1, 2, 0x7F, 0x80, 0xFF, 0x1280, 0xFF7F])
    if callee == '1B55:4EBF':
        return word_pick(rng, [0, 1, 7, 0xFF, 0x1234, 0xFFFF])
    if callee == '24BC:0259':
        return rng.choice([0, 1, 2, 0xFF, 0x100, 0x1200, 0x1201, rng.randrange(65536)])
    if callee == '1B55:5C6E':
        return word_pick(rng, [0, 1, 0xB, 0xC, 0xD, 0x100, 0xFFFF])
    return word_pick(rng, WORDS)


def panel_script(rng, over=None):
    """The answers of the 26 stubbed callees of `8D6F` (40 each, junk of the kinds each callee returns), the first ones of `over` {callee: [answers]} replacing the random ones."""
    script = {name: [panel_answer(rng, name) for _ in range(40)] for name in PANEL}
    for name, answers in (over or {}).items():
        script[name][:len(answers)] = answers
    return script


PANEL_TABLES = [(0x935B, 0, 0x60), (0x93A0, -0x80, 0x80), (0x93C2, -0x80, 0x80), (0x937C, 0, 0x100), (0x93E4, 0, 0x100)]        # the five index tables behind the words: (base, from, to)


def panel_state(rng, a, p8=None, p15=None, init=None, country=None, ds=None, over=None, off8=OFF['rows8'], off15=OFF['rows15'], offi=OFF['init'], offc=OFF['country'], tables=True):
    """The state of a call of `8D6F(a)`: the player row `p8` {byte: value} of `a` in the 8-byte rows, the contract row `p15` in the 15-byte rows, the initial and the country, the data segment's cells `ds`
    and the answers `over` of the stubs (the rest junk)."""
    data, rows8, rows15, inits, countries = {}, {}, {}, {}, {}
    at8, at15 = (off8 + (a << 3)) & 0xFFFF, (off15 + 15 * a) & 0xFFFF
    junk(rng, rows8, at8, 0, 8)
    junk(rng, rows15, at15, 0, 15)
    for k, v in (p8 or {}).items():
        put(rows8, at8 + k, v)
    for k, v in (p15 or {}).items():
        put(rows15, at15 + k, v)
    put(inits, offi + a, rng.randrange(256) if init is None else init)
    put(countries, offc + a, rng.randrange(256) if country is None else country)
    data.update(BUFPTR)
    if tables:
        for base, low, high in PANEL_TABLES:
            junk(rng, data, base, low, high)
    data.update(ds or {})
    return dict(ds=data, rows8=rows8, rows15=rows15, init=inits, country=countries, offsets={'rows8': off8, 'rows15': off15, 'init': offi, 'country': offc}, script=panel_script(rng, over))


def safe15(a, off15):
    """The contract row's offset with no word read across the end of the segment (the words at +0 and +2 of the row)."""
    return off15 if (off15 + 15 * a) & 0xFFFF not in (0xFFFF, 0xFFFD) else (off15 + 4) & 0xFFFF


def case_8d6f(rng):
    a = rng.choice(PLAYERS + [rng.randrange(1, 65536)] * 3 + [0])
    age = rng.choice([0x10, 0x11, 0x12, 0x13, 0x1E, 0x23, rng.randrange(256)])
    p8 = {0: rng.choice([0, 1, 2, 0x10, rng.randrange(256)]), 1: age, 2: rng.choice([age - 5, age - 6, age - 4, age + 5, rng.randrange(256)]) & 0xFF, 6: pick(rng, [0, 1, 2, 0x12]), 7: pick(rng, [0, 0, 1, 2, 0x12])}
    p15 = {k: pick(rng, BYTES) for k in (4, 5, 6, 7, 8, 9, 0xC, 0xD, 0xE)}
    p15[0xB] = rng.choice([0, 0xFF, 0x7E, 0x01, rng.randrange(256)])
    if rng.random() < .3:
        p15[8] = 0
    over = {}
    count = word_pick(rng, [0, 0xB, 0xC, 0xD, 0xFFFF])
    over['1B55:5C6E'] = [count]
    shown = rng.random() < .5
    data = {0xD18: rng.choice([0, 1, 1, 1, 7]), 0xD075: rng.choice([0, 0, 0, 1, 0xFF])}
    putw(data, 0xD6E6, p8[0] if shown else (p8[0] ^ rng.choice([1, 0x100, 0x1000])))
    putw(data, 0xCF5E, a if rng.random() < .5 else rng.randrange(65536))
    putw(data, 0xCF5E + 10, a if rng.random() < .5 else rng.randrange(65536))
    putw(data, (0xD146 + 0x28 * shown + 2 * count) & 0xFFFF, rng.choice([0x37, 0x38, 0x1388 + 0x37, 0x1389 + 0x37, 0x8037, 0x8038, 0x7FFF, rng.randrange(65536)]))
    off15 = safe15(a, word_pick(rng, ANY))
    return call('8D6F', (a,), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000),
                **panel_state(rng, a, p8, p15, init=rng.choice([None, 0, 0xFF]), ds=data, over=over, off8=word_pick(rng, ANY), off15=off15, offi=word_pick(rng, ANY), offc=word_pick(rng, ANY)))


# ---- 15FA: the weekly loop over the clubs

def loop_state(rng, week, active, squads, rows, answers, off=None, off15=None, offr=None, offf=None):
    """The state of a call of `15FA()`: the state record's first byte `week` (the calendar's column is `3 * week`), the clubs `active` (calendar byte 0: the others hold junk), the squads `squads` {club: [slot
    words]} (the first 20), the contract rows `rows` {player: (byte +7, byte +8)} and the answers of `13F9`."""
    off = OFF['club62'] if off is None else off
    off15 = OFF['rows15'] if off15 is None else off15
    offr = OFF['rec'] if offr is None else offr
    offf = OFF['fix'] if offf is None else offf
    rec, fix, club62, rows15 = {}, {}, {}, {}
    junk(rng, rec, offr, 0, 6)
    put(rec, offr, week)
    for club in range(1, 0xB1):
        put(fix, offf + club * 0xAE + 3 * week - 0xB0, 0 if club in active else rng.randrange(1, 256))
    for club, slots in squads.items():
        at = record_at(off, club)
        junk(rng, club62, at, 0, 0x3E)
        for k in range(25):          # the slot words (the bytes up to +0x31): zero but the ones given
            putw(club62, at + 2 * k, slots[k] if k < len(slots) else 0)
    for player, (b7, b8) in rows.items():
        at = (off15 + 15 * player) & 0xFFFF
        junk(rng, rows15, at, 0, 15)
        put(rows15, at + 7, b7)
        put(rows15, at + 8, b8)
    return dict(rec=rec, fix=fix, club62=club62, rows15=rows15, offsets={'rec': offr, 'fix': offf, 'club62': off, 'rows15': off15}, script={'1998:13F9': list(answers) + [0] * (3600 - len(answers))})


def case_15fa(rng):
    week = rng.choice([0, 1, 2, 0x14, 0x55, 0x56, 0xFF, rng.randrange(256)])
    active = set(rng.sample(range(1, 0xB1), rng.randrange(0, 5)) + rng.choice([[], [1], [0xB0], [1, 0xB0]]))
    pool = rng.sample(PLAYERS + [4, 5, 6, 7], rng.randrange(1, 8))
    squads = {club: [rng.choice(pool + [0]) for _ in range(rng.choice([3, 20, 20, 25]))] for club in active}
    rows = {p: (rng.randrange(256), rng.choice([0, 0, 0, 1, 0xFF, rng.randrange(256)])) for p in pool}
    answers = [rng.choice([0, 1, 0x100, 0x1200, 0x1201, 0xFF, rng.randrange(65536)]) for _ in range(500)]
    return call('15FA', (), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **loop_state(rng, week, active, squads, rows, answers, off=pick(rng, EVEN, 65536) & 0xFFFE,
                off15=word_pick(rng, ANY), offr=word_pick(rng, ANY), offf=word_pick(rng, ANY)))


# ---- 20B1: the setter of a (club, count) pair

def setter_state(rng, club, level, link, off=OFF['club62'], offr=OFF['rec'], index=1):
    """The state of a call of `20B1(count, index, link)`: the caller's argument at `ss:link + 6` (the club), its club record's level byte (+0x37) and junk around the cells it writes."""
    club62, rec, ss = {}, {}, {}
    at = record_at(off, club)
    junk(rng, club62, at, 0, 0x3E)
    put(club62, at + 0x37, level)
    junk(rng, rec, offr + 4 * sext8(level) + index, 0x2C, 0x48)
    putw(ss, link + 6, club)
    return dict(club62=club62, rec=rec, ss=ss, offsets={'club62': off, 'rec': offr})


def case_20b1(rng):
    club = word_pick(rng, [0, 1, 2, 0x42, 0x4000, 0x4235, 0xFFFF])
    level = rng.choice([0, 1, 2, 3, 4, 5, 7, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    index = word_pick(rng, [0, 1, 2, 3, 4, 5, 0xFFFF])
    link = rng.choice([0x8000, 0x7000, 0x1000, 0xFFE8, 0xFFFA, 0xFFFB, 0xFF00, rng.randrange(0x1000, 0xF000)])
    count = word_pick(rng, [0, 1, 4, 0xFF, 0x100, 0x1234, 0xFFFF])
    off, offr = pick(rng, EVEN, 65536) & 0xFFFE, word_pick(rng, ANY)
    return call('20B1', (count, index, link), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), **setter_state(rng, club, level, link, off, offr, index))


# ---- 223F: the per-match update

def match_state(rng, winner, loser, venue, loser_venue, off=OFF['club62'], offf=OFF['form'], off12=OFF['t12'], points=2, seed_bytes=None):
    """The state of a call of `223F(winner, loser, venue, loser_venue, _)`: the form entries and the table rows of the two clubs (junk, or the bytes `seed_bytes` {region: {offset: byte}}), the club
    record of the winner and the win's points `DS:DCE0`."""
    form, t12, club62, ds = {}, {}, {}, {}
    for club in {winner, loser}:
        junk(rng, form, offf + 0x2E * club, -0x22, 0x2E - 0x22)
        junk(rng, t12, off12 + 12 * club, -0x10, 4)
        junk(rng, t12, off12 + 12 * club, 0, 12)
    junk(rng, club62, (off + 0x3E * winner - 9) & 0xFFFF, -2, 4)
    junk(rng, t12, off12 + 12 * winner + venue - 0xB, -1, 2)
    junk(rng, t12, off12 + 12 * loser + loser_venue - 7, -1, 2)
    for key, cells in (seed_bytes or {}).items():
        {'form': form, 't12': t12, 'club62': club62}[key].update(cells)
    ds[0xDCE0] = points
    return dict(ds=ds, form=form, t12=t12, club62=club62, offsets={'club62': off, 'form': offf, 't12': off12})


def case_223f(rng):
    clubs = [1, 2, 3, 0x20, 0xB0, 0x100, 0x2000, 0x4000, 0x4235, 0xFFFF]
    winner = word_pick(rng, clubs)
    loser = winner if rng.random() < .1 else word_pick(rng, clubs)
    venue, loser_venue = rng.choice([(1, 2), (2, 1), (1, 1), (2, 2), (0, 0), (3, 4), (0xFFFF, 0x8000), (rng.randrange(65536), rng.randrange(65536))])
    return call('223F', (winner, loser, venue, loser_venue, rng.randrange(65536)), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000),
                **match_state(rng, winner, loser, venue, loser_venue, off=pick(rng, EVEN, 65536) & 0xFFFE, offf=word_pick(rng, ANY), off12=word_pick(rng, ANY), points=rng.choice([0, 1, 2, 3, 0xFF, rng.randrange(256)])))


CASES = {'8D6F': case_8d6f, '15FA': case_15fa, '20B1': case_20b1, '223F': case_223f}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


# ---- 8D6F

DEF8 = {0: 5, 1: 0x1A, 2: 0x15, 6: 3, 7: 4}                      # a player of 26 whose club is 5 (the club shown), position 3, first position 4
DEF15 = {4: 7, 5: 8, 6: 10, 7: 12, 8: 14, 9: 6, 0xB: 0, 0xC: 20, 0xD: 1, 0xE: 5}
DEFANS = {'1B55:724A': [0x0701] * 3, '1B55:483C': [(1000, {'dx': 0})], '1B55:485D': [(0x4240, {'dx': 0x000F})], '1B55:4DC2': [70, 70], '24BC:04FA': [5, 6], '1B55:4E0C': [2, 3], '1B55:4E81': [1],
          '1B55:4EBF': [3, 3], '24BC:0259': [0] * 8, '1B55:5C6E': [3], '232A:052F': [0x1111, 0x2222, 0x3333, 0x4444, 0x5555]}


def n8(claim, a=7, p8=None, p15=None, ds=None, over=None, seed=5, **kw):
    """`8D6F(a)`: the player's row and contract row (the defaults above with `p8`, `p15`), the data segment's cells `ds` (the defaults: `DS:0D18` = 1, `DS:0D075` = 0, the club shown (`DS:D6E6`) the player's
    club, the two cells `DS:CF5E` and `DS:CF68` not his number) and the answers `over` {stub: [answers]} (the defaults above)."""
    rng = random.Random(seed)
    row8, row15 = {**DEF8, **(p8 or {})}, {**DEF15, **(p15 or {})}
    data = {0xD18: 1, 0xD075: 0}
    putw(data, 0xD6E6, row8[0])
    putw(data, 0xCF5E, 0x1111)
    putw(data, 0xCF5E + 10, 0x2222)
    data.update(ds or {})
    nm(claim, '8D6F', (a,), **panel_state(rng, a, row8, row15, ds=data, over={**DEFANS, **(over or {})}, **kw))


def cell_at(address, value):
    cell = {}
    putw(cell, address, value)
    return cell


def word_cell(count, shown, value):
    """The cell `DS:D146 + 0x28 * shown + 2 * count` of the table the last value reads, set to `value`."""
    cell = {}
    putw(cell, 0xD146 + 0x28 * shown + 2 * count, value)
    return cell


n8('8D6F: the id 0 stops after the copy of the stored screen: `232A:052F(ds, 0x6734, ds, 0xDD5C)` is the only call, nothing is written, AX keeps its high byte and its low byte is 1', 0)
n8('8D6F: a player of 26 (the club shown, first position 4, 14 energy), no tick: the calls in the order of the code, the frame holds the row pointers, the count 3 (the answer of `5C6E`) and the value (the data\'s word `DS:D146 + 0x28 + 6` less 0x37)')
n8('8D6F: the initial word handed to `26C9:0C6F` is the id\'s high byte over the initial byte (AH is not cleared): the id 0x1207 and the byte 0x41 give 0x1241', 0x1207, init=0x41, off15=0x20)
n8('8D6F: the player row is at `8 * id` from `DS:D7BA` and the contract row at `15 * id` from `DS:D7BE`, both as 16-bit offsets: the id 0x2000 reads the row of the id 0 (8 * 0x2000 = 0x10000)', 0x2000, off15=0x40)
n8('8D6F: the id 0x1112: 15 * 0x1112 = 0x1000E, the contract row at the pointer + 0xE', 0x1112)
n8('8D6F: the id 0xFFFF reads the rows 8 and 15 bytes below their pointers', 0xFFFF, off15=0x80)
n8('8D6F: the position string is `DS:8724 + 0x13 * p8[6]`: 0x12 gives 0x8724 + 0x156; the country string `DS:9A2C + 16 * country`: 0xFF gives 0x9A2C + 0xFF0', p8={6: 0x12}, country=0xFF)
n8('8D6F: a player of 17 (not over 0x11): no first position and no value (no second and third `724A`, no `485D`, no `0F95`)', p8={1: 0x11, 2: 0x0C})
n8('8D6F: a player of 18: the first position (`041B` at 3, 35 with the colour `724A(id, p8[7])` gave) and the value `485D(id)` through `0F95` at 12, 38 are drawn', p8={1: 0x12, 2: 0x0C})
n8('8D6F: "(Retiring this year)" (`039D` at 11, 32 of the string `cs:8D54`) is drawn when the age is p8[2] + 5 ...', p8={1: 0x1A, 2: 0x15})
n8('8D6F: ... and when it is more (p8[2] + 6)', p8={1: 0x1B, 2: 0x15})
n8('8D6F: ... and not at p8[2] + 4', p8={1: 0x19, 2: 0x15})
n8('8D6F: the confidence index is `24BC:04FA(sign, p15[6] as a signed byte, 0, 0x20)`: p15[6] = 0xFF gives DX = 0xFFFF and AX = 0xFFFF; the bar (`034B` at +0x33A) is drawn below 0x20 as a signed byte: its length is (p15[6] + 1) / 2 toward zero: 0',
   p15={6: 0xFF})
n8('8D6F: the confidence 0x80 is -128 (not over-confident): the bar length is (-128 + 1) / 2 = -63 (0xFFC1)', p15={6: 0x80})
n8('8D6F: the confidence 0x1F draws the bar (length 16); 0x20 does not', p15={6: 0x1F})
n8('8D6F: the confidence 0x20: no bar at +0x33A (the compare is signed: `jge`)', p15={6: 0x20})
n8('8D6F: the confidence 0x21 draws no bar', p15={6: 0x21})
n8('8D6F: with p15[8] = 0 (injured) the fitness word is the table `DS:93A0` at the index 0, and its bar is `034B(colour 0x40, 04FA(sign, p15[0xE], 0, 0x10))`', p15={8: 0, 0xE: 0x90})
n8('8D6F: with p15[8] = 0 the energy word is `DS:93C2` at 0 and its bar `(p15[8] + 1) / 2` = 0', p15={8: 0, 0xE: 5}, over={'24BC:04FA': [5, 9]})
n8('8D6F: otherwise the fitness word is `DS:93A0 + p15[7]` as a signed byte (0x80 = -128: `DS:9320`) and its bar is `(p15[7] + 1) / 2` as a signed byte: -63', p15={7: 0x80, 8: 3})
n8('8D6F: the energy is `DS:93C2 + p15[8]` as a signed byte: 0xFF = -1 reads `DS:93C1`; its bar is 0', p15={7: 0x7F, 8: 0xFF})
n8('8D6F: the energy 0x7F: `DS:9441`, bar 64 (a signed byte, 0x7F + 1 = 128, / 2)', p15={7: 5, 8: 0x7F})
n8('8D6F: the hardness word and bar take only the low byte of `4E0C`\'s answer (0x1202 -> 2)', over={'1B55:4E0C': [0x1202, 0x1203]})
n8('8D6F: the contract word is `DS:0BBC + 11 * p15[0xD]` (0xFF: 0xBBC + 0xAF5), the games remaining `p15[0xC]` as a number at 12, 19', p15={0xD: 0xFF, 0xC: 0xFF})
n8('8D6F: a keeper (p8[7] = 0): the two lines of the table are built in the second buffer (`0B53`, `07C9`, `0BD2` twice) and printed ending on 20, 27 and 21, 27', p8={7: 0})
n8('8D6F: a field player: the numbers p15[5] and the word p15[2..3] are printed ending on 20, 27 and 21, 27 from the first buffer', p8={7: 9})
n8('8D6F: the table routine `1998:0B9E` is called twice with the first position, p15[5] and p15[4], then the first position and the words p15[2..3] and p15[0..1]', p8={7: 5}, p15={4: 0x11, 5: 0x22})
n8('8D6F: the foot is `DS:0BB0 + 6 * 4E81(id)` as a signed byte: the answer 0x80 is -128 (0xBB0 - 768)', over={'1B55:4E81': [0xFF80]})
n8('8D6F: the leadership word is `DS:93E4 + 4EBF(id)` as a word; its bar is `4EBF * 10 >> 3` on 16 bits: the answer 0xFFFF gives (0xFFF6 >> 3) = 0x1FFE', over={'1B55:4EBF': [0xFFFF, 0xFFFF]})
n8('8D6F: the leadership answer 7: bar 70 >> 3 = 8', over={'1B55:4EBF': [7, 7]})
n8('8D6F: the club\'s name: `1B55:0EE3(p8[0], 2, 0x20)`, and the near routine `8B0B(id)` (the lower half) is called before it', p8={0: 0xFF})
n8('8D6F: `DS:DD64` is set to the word 0xE (the colour) before the ticks', ds={0xDD64: 0x77, 0xDD65: 0x66})
n8('8D6F: no tick (every `0259` answers AL = 0): the 7 calls with the bits 4, 8, 2, 3, 5, 6, 1 and the byte p15[0xB] (a bit-test), then the stored screen `DS:3EB0` (bit 1 clear)', p15={0xB: 0x5A})
n8('8D6F: every bit set: the 6 ticks `039D(cs:0x8D6D, row, 0x35)` at the rows 14, 15, 16, 19, 20, 21 and no copy of `DS:3EB0`', p15={0xB: 0xFF}, over={'24BC:0259': [1] * 8})
n8('8D6F: the tick of the injured (row 17) is drawn when p15[8] = 0, whatever the bit', p15={8: 0})
n8('8D6F: only the low byte of `0259`\'s answer counts (0x100 is no tick, 0x01 is)', over={'24BC:0259': [0x100, 0x1200, 1, 0x1201, 0x100, 1, 0x100, 0]})
n8('8D6F: `DS:0D18` = 0 ends the routine after the ticks: AX is the answer of the last `0259` when its low byte is not 0 ...', ds={0xD18: 0}, over={'24BC:0259': [0] * 6 + [0x1203]})
n8('8D6F: ... or the answer of `052F(ds, 0x3EB0, ...)` when it is 0', ds={0xD18: 0}, over={'232A:052F': [0x1111, 0x9999]})
n8('8D6F: the club is the one shown (`DS:D6E6` = p8[0]): the cell is `DS:CF5E + 10` and holds the id: `052F(ds, 0x1D38, ds, 0xDD5C)` follows', ds=cell_at(0xCF5E + 10, 7))
n8('8D6F: the club shown differs (the word `DS:D6E6` has a high byte): the cell is `DS:CF5E`, which is not the id: no `1D38`', ds={0xD6E7: 1, **cell_at(0xCF5E + 10, 7)})
n8('8D6F: the club shown differs and the cell `DS:CF5E` is the id: `1D38` is drawn', ds={0xD6E7: 1, **cell_at(0xCF5E, 7)})
n8('8D6F: `DS:D075` set ends the routine after `1D38`: AX is the answer of that `052F` (0x3333)', ds={0xD075: 1, **cell_at(0xCF5E + 10, 7)})
n8('8D6F: `DS:D075` set, the cell not the id: AX is the cell (0x2222)', ds={0xD075: 0xFF})
n8('8D6F: a count below 0xC from `1B55:5C6E` (3) does not look at the status: the stored screen `DS:6358` follows and the value word is `DS:D146 + 0x28 * shown + 2 * count - 0x37`', ds=word_cell(3, 1, 0x37 + 0x100))
n8('8D6F: count 0xC (`jb` is not taken) and the bit 3 of the status 0: the routine ends after the `0259(3, p15[0xB])`: AX the answer', over={'1B55:5C6E': [0xC], '24BC:0259': [0, 0, 0, 0, 0, 0, 1, 0x1200]})
n8('8D6F: count 0xC and the bit 3 set (the answer 1): the screen and the value follow', over={'1B55:5C6E': [0xC], '24BC:0259': [0, 0, 0, 0, 0, 0, 1, 1]}, ds=word_cell(0xC, 1, 0x37 + 5))
n8('8D6F: the value is the word minus 0x37 as a word: 0x1388 stays, 0x1389 loses 0x2710', ds=word_cell(3, 1, 0x1388 + 0x37))
n8('8D6F: the word 0x1389 + 0x37: 0x1389 - 0x2710 = 0xEC79', ds=word_cell(3, 1, 0x1389 + 0x37))
n8('8D6F: the compare is signed: the value 0x8000 stays', ds=word_cell(3, 1, 0x8037))
n8('8D6F: a word below 0x37: the value wraps (0x30 - 0x37 = 0xFFF9), negative as a signed word, and is kept', ds=word_cell(3, 1, 0x30))
n8('8D6F: the club is not the one shown (`DS:D6E6` = 5, p8[0] = 6): the value reads the first row of the table (`DS:D146 + 2 * count`: 0x77)', p8={0: 6}, ds={**word_cell(3, 0, 0x37 + 0x77)})
n8('8D6F: the frame holds the pointers (bp-8, bp-6, bp-0xC, bp-0xA), the count (bp-4) and the value (bp-2); the count here is 0xFFFF and the cell is `DS:D146 + 0x28 * shown + 0x1FFFE` wrapped', over={'1B55:5C6E': [0xFFFF], '24BC:0259': [0] * 6 + [1, 1]}, ds=word_cell(0xFFFF, 1, 0x1234))


# ---- 15FA

def n15(claim, week, active, squads, rows, answers, seed=5, **kw):
    rng = random.Random(seed)
    nm(claim, '15FA', (), **loop_state(rng, week, active, squads, rows, answers, **kw))


n15('15FA: no club without a fixture: the 176 clubs are walked (the club counter ends at 0xB0), no call: AX is 176 * 0xAE (0x77A0), DX is 3 * the week', 5, set(), {}, {}, [])
n15('15FA: the clubs whose calendar byte at `D7CA + club * 0xAE + 3 * week - 0xB0` is 0 are visited: club 3 has players 1, 2, 3: `13F9(player)` is called for each whose contract byte +8 is 0; a nonzero AL copies byte +7 to byte +8',
    5, {3}, {3: [1, 2, 3]}, {1: (0x21, 0), 2: (0x22, 0), 3: (0x23, 0)}, [1, 0, 0x1201])
n15('15FA: a player whose byte +8 is not 0 is not asked (no call)', 5, {3}, {3: [1, 2]}, {1: (0x21, 4), 2: (0x22, 0)}, [1])
n15('15FA: an empty slot (word 0) is skipped', 5, {3}, {3: [0, 2, 0, 0]}, {2: (0x22, 0)}, [1])
n15('15FA: the 20 slots are walked and the 21st word is not read', 5, {3}, {3: [1] * 20 + [2]}, {1: (0x21, 4), 2: (0x22, 0)}, [1])
n15('15FA: the 20th slot is walked', 5, {3}, {3: [0] * 19 + [2]}, {2: (0x22, 0)}, [1])
n15('15FA: the clubs 1 and 176 are walked (the loop is a do-while from 1 to 0xB0)', 5, {1, 0xB0}, {1: [1], 0xB0: [2]}, {1: (0x31, 0), 2: (0x32, 0)}, [1, 1])
n15('15FA: AX at the end is the last answer with its low byte replaced by the byte +7 copied (club 176, slot 20, answer 0x1201)', 5, {0xB0}, {0xB0: [0] * 19 + [2]}, {2: (0x32, 0)}, [0x1201])
n15('15FA: AX at the end after an answer with AL = 0 is that answer (0x1200)', 5, {0xB0}, {0xB0: [0] * 19 + [2]}, {2: (0x32, 0)}, [0x1200])
n15('15FA: the week 0x55 (the calendar column 255) and any nonzero byte skips the club', 0x55, {2}, {2: [1]}, {1: (0x21, 0)}, [1])
n15('15FA: the contract rows are 15 bytes at `15 * player` as a word: the id 0x1112 is at the offset 0xE', 5, {2}, {2: [0x1112, 0xFFFF]}, {0x1112: (0x41, 0), 0xFFFF: (0x42, 0)}, [1, 1])
n15('15FA: the calendar pointer at 0xFFC0 and the club records at 0xFFC2: the offsets wrap in their segments', 5, {1, 2}, {1: [1], 2: [2]}, {1: (0x31, 0), 2: (0x32, 0)}, [1, 1], off=0xFFC2, offf=0xFFC0)
n15('15FA: the same player in two clubs: the first copy makes his byte +8 nonzero, the second visit asks no more', 5, {1, 2}, {1: [4], 2: [4]}, {4: (0x44, 0)}, [1])


nm('15FA: every club visited with no player: 176 passes of 20 empty slots, no call', '15FA', (), **loop_state(random.Random(5), 5, set(range(1, 0xB1)), {c: [0] * 20 for c in range(1, 0xB1)}, {}, []))
nm('15FA: every club visited, every slot a player whose byte +8 is 0 and every answer 0: 3,520 calls', '15FA', (), **loop_state(random.Random(5), 5, set(range(1, 0xB1)), {c: list(range(1, 21)) for c in range(1, 0xB1)}, {p: (p, 0) for p in range(1, 21)}, []))


# ---- 20B1

def n20(claim, club, level, count, index, link=0x8000, seed=5, **kw):
    rng = random.Random(seed)
    nm(claim, '20B1', (count, index, link), **setter_state(rng, club, level, link, index=index, **kw))


n20('20B1: the club is the word at `ss:link + 6` (the caller\'s argument): club 5, level 2 (byte +0x37 of its record), index 3, count 9: the state record\'s byte `+0x2F + 4 * 2 + 3` gets 5 and `+0x43 + 4 * 2 + 3` gets 9; AX = 8, DX = 3', 5, 2, 9, 3)
n20('20B1: the level is a signed byte: 0xFF is -1 (the cells 4 bytes lower)', 5, 0xFF, 9, 3)
n20('20B1: the level 0x80 is -128: 512 bytes lower; AX is -512 as a word', 5, 0x80, 9, 3)
n20('20B1: the level 0x7F: AX is 508', 5, 0x7F, 9, 3)
n20('20B1: only the low bytes of the club and of the count are stored', 0x105, 2, 0x1234, 3)
n20('20B1: the index is a word: 0xFFFF steps one byte back', 5, 2, 9, 0xFFFF)
n20('20B1: the club is a word and 62 * club - 62 is taken at 16 bits (club 0x4235)', 0x4235, 2, 9, 1)
n20('20B1: club 0: the record 62 bytes below the pointer', 0, 3, 9, 1)
n20('20B1: the link at 0xFFFA: `ss:link + 6` wraps to the offset 0', 5, 2, 9, 1, link=0xFFFA)
n20('20B1: the club record and the state record at the ends of their segments', 5, 2, 9, 1, off=0xFFC2, offr=0xFFF0)
n20('20B1: the link overlapping the pushed words (the club is then the count word)', 5, 2, 9, 1, link=0xFFE8)


# ---- 223F

def n22(claim, winner, loser, venue, loser_venue, seed=5, **kw):
    rng = random.Random(seed)
    nm(claim, '223F', (winner, loser, venue, loser_venue, 0x5A5A), **match_state(rng, winner, loser, venue, loser_venue, **kw))


n22('223F: a home win of club 5 over club 7 (venues 1 and 1): the winner\'s form entry (46 bytes at `DS:DCC0`): the counters +0xD (wins in a row) and +0x13 (games without a defeat) rise, +0x11 and +0xF are reset; the loser\'s mirror (+0xF and +0x11 rise, +0xD and +0x13 reset); the winner\'s table row: byte +1 gains `DS:DCE0` and byte +1 + venue rises; the loser\'s row byte +5 + its venue rises; the winner\'s club record byte +0x35 gains 2; AX = 12 * the loser, DX = its venue', 5, 7, 1, 1)
n22('223F: an away win (the venue 2) of the winner against the loser\'s venue 2', 5, 7, 2, 2)
n22('223F: the loser\'s venue is its own argument (1) and not the winner\'s (2)', 5, 7, 2, 1)
n22('223F: the same club as winner and loser: the winner\'s writes come first, then the loser\'s on the same entry', 5, 5, 1, 1)
n22('223F: a counter at 0xFF steps to 0', 5, 7, 1, 1, seed_bytes={'form': {(OFF['form'] + 0x2E * 5 - 0x21): 0xFF}})
n22('223F: the points added are the byte `DS:DCE0` (0xFF: the cell wraps)', 5, 7, 1, 1, points=0xFF)
n22('223F: the club numbers are words: 0x2E * club, 12 * club and 0x3E * club wrap at 16 bits (0x4235 and 0x4000)', 0x4235, 0x4000, 1, 2)
n22('223F: the venue words are added whole: 0xFFFF steps one cell back', 5, 7, 0xFFFF, 0xFFFF)
n22('223F: the table at the end of its segment', 5, 7, 1, 1, off12=0xFFF5, offf=0xFFF0)



def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    # 8D6F: the age against the retirement limit and the limit of 17
    for age, low in itertools.product((0x10, 0x11, 0x12, 0x13, 0xFF), (-6, -5, -4, 0)):
        s = random.Random(age ^ low)
        cases.append(call('8D6F', (9,), junk=age, **panel_state(s, 9, {1: age, 2: (age + low) & 0xFF if low else 0}, {}, ds={0xD18: 0})))
    # the signed bytes of the contract row: confidence, fitness, energy against the injured branch
    for c6, c7, c8 in itertools.product(BYTES, (0, 1, 0x7F, 0x80, 0xFF), (0, 1, 0x7F, 0x80, 0xFF)):
        s = random.Random(c6 * 31 + c7 * 7 + c8)
        cases.append(call('8D6F', (11,), junk=c6, **panel_state(s, 11, {1: 0x20}, {6: c6, 7: c7, 8: c8, 0xE: c6 ^ c7}, ds={0xD18: 0})))
    # the keeper branch and the positions
    for first, plays in itertools.product((0, 1, 0x12, 0xFF), (0, 1, 0x12, 0xFF)):
        s = random.Random(first * 3 + plays)
        cases.append(call('8D6F', (12,), junk=first, **panel_state(s, 12, {1: 0x12, 6: plays, 7: first}, {}, ds={0xD18: 0})))
    # the ticks: every combination of the answers of the seven bit-tests and the last one
    for mask in range(256):
        s = random.Random(mask)
        answers = [0x100 if not mask >> k & 1 else 0x0101 for k in range(8)]
        cases.append(call('8D6F', (13,), junk=mask, **panel_state(s, 13, {1: 0x20}, {8: mask & 1, 0xB: mask}, ds={0xD18: 1, 0xD075: 1}, over={'24BC:0259': answers, '1B55:5C6E': [0xC]})))
    # the tail: the flags, the cell of the club shown, the count against 0xC and the status bit, the value word against the limits
    for d18, d075, shown, equal, count, bit3, word in itertools.product((0, 1), (0, 1), (0, 1), (0, 1, 2), (0, 0xB, 0xC, 0xD, 0xFFFF), (0, 1), (0x37, 0x1388 + 0x37, 0x1389 + 0x37, 0x8036, 0x8037, 0x8038, 0xFFFF)):
        if not shown and word != 0x37 + 0x1388 and (count, bit3) != (0xC, 1):
            continue
        s = random.Random(d18 * 3 + count)
        data = {0xD18: d18, 0xD075: d075}
        putw(data, 0xD6E6, 5 if shown else 6)
        putw(data, 0xCF5E + 10 * shown, (7, 8, 0x107)[equal])
        putw(data, 0xD146 + 0x28 * shown + 2 * count, word)
        answers = [0x100] * 6 + [1, bit3]
        cases.append(call('8D6F', (7,), junk=count, **panel_state(s, 7, {0: 5, 1: 0x20}, {}, ds=data, over={'24BC:0259': answers, '1B55:5C6E': [count]})))
    # the ids against the pointers
    for a, off8, off15 in itertools.product((0x1111, 0x2000, 0x2001, 0x7FFF, 0xFFFF), (0, 0xFFF8, 0xFFFF), (0, 0xFFF1, 0xFFF4)):
        s = random.Random(a ^ off8)
        cases.append(call('8D6F', (a,), junk=1, **panel_state(s, a, {1: 0x20}, {}, off8=off8, off15=safe15(a, off15), ds={0xD18: 0})))
    for _ in range(60):
        cases.append(case_8d6f(rng))
    # 15FA: every week byte against the calendar pointer and the wrap, the answers of the injury step
    for week, offf in itertools.product((0, 1, 0x55, 0x56, 0xFF), (0, 0xFFC0, 0xFFFF)):
        s = random.Random(week ^ offf)
        cases.append(call('15FA', (), junk=week, **loop_state(s, week, {1, 0xB0}, {1: [1, 2, 0, 3], 0xB0: [3] * 20 + [1]}, {1: (5, 0), 2: (6, 3), 3: (7, 0)}, [0x1201, 0x1200, 0, 1] * 8, offf=offf)))
    for _ in range(16):
        cases.append(case_15fa(rng))
    # 20B1: every level byte against the index, the link
    for level, index in itertools.product((0, 1, 2, 3, 4, 7, 0x7F, 0x80, 0xFE, 0xFF), (0, 1, 2, 3, 4, 5, 0xFFFF)):
        s = random.Random(level ^ index)
        cases.append(call('20B1', (0x1234, index, 0x8000), junk=level, **setter_state(s, 7, level, 0x8000, index=index)))
    for link, club in itertools.product((0, 6, 0xFFD6, 0xFFD8, 0xFFD9, 0xFFDA, 0xFFDB, 0xFFDC, 0xFFDD, 0xFFE8, 0xFFEA, 0xFFEC, 0xFFEE, 0xFFF0, 0xFFFA, 0xFFFB, 0xFFFC), (0, 1, 0x4235, 0xFFFF)):
        s = random.Random(link ^ club)
        cases.append(call('20B1', (9, 2, link), junk=1, **setter_state(s, club, 2, link, index=2)))
    for _ in range(30):
        cases.append(case_20b1(rng))
    # 223F: the venues against the winner and the loser, the counters at their limits
    for venue, loser_venue, same in itertools.product((0, 1, 2, 3, 0xFFFF), (0, 1, 2, 3, 0xFFFF), (0, 1)):
        s = random.Random(venue ^ loser_venue)
        cases.append(call('223F', (5, 5 if same else 6, venue, loser_venue, 0), junk=venue, **match_state(s, 5, 5 if same else 6, venue, loser_venue)))
    for fill, points in itertools.product((0, 1, 0xFE, 0xFF), (0, 1, 2, 0xFE, 0xFF)):
        cells = {}
        for k in (-0x21, -0x1F, -0x1D, -0x1B):
            for club in (5, 6):
                put(cells, OFF['form'] + 0x2E * club + k, fill)
        t12 = {}
        for cell in (OFF['t12'] + 12 * 5 + 1 - 0xB, OFF['t12'] + 12 * 5 - 0xB, OFF['t12'] + 12 * 6 + 2 - 7):
            put(t12, cell, fill)
        s = random.Random(fill ^ points)
        cases.append(call('223F', (5, 6, 1, 2, 0), junk=fill, **match_state(s, 5, 6, 1, 2, points=points, seed_bytes={'form': cells, 't12': t12, 'club62': {(OFF['club62'] + 0x3E * 5 - 9): fill}})))
    for _ in range(30):
        cases.append(case_223f(rng))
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
DEAD = {'8D6F': ['8E55', '8E58', '8E5C', '8E5E']}          # the instructions no input reaches: `mov al, 0 / or al, al / je 8E61` always jumps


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
    return {'task': 'T488', 'what': 'the answer (AX, and DX but for 8D6F), the calls to the stubbed callees (names and the words read, in order) and the bytes written (data segment, regions, '
                                    'the routine\'s frame) by 0AB9:8D6F, 1998:15FA, 1B55:20B1 and 1B55:223F run as machine code from the listing bytes',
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
    print(f'T488 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
