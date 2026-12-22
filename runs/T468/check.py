#!/usr/bin/env python3
"""T468: four routines of the club statistics screens, read as machine code: `01EF:198E` (the helper that stores a category's holder and value into the caller's frame), `01EF:19B7` (the team-statistics
panel), `01EF:1C5B` (the top-scorers panel) and `01EF:1D7A` (the statistics screen's entry): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee
a stub, the answers scripted; the fill `24BC:0222` and the helper `198E` run for real inside `19B7`).

    python3 runs/T468/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls to the callees, the data segment, the regions, the stack) and the record
    python3 runs/T468/check.py --record      write stats-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't468_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'stats-r0001.json'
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
    return {'ds': bytes(ORACLE.with_pointers(ds, spec['offsets'])), 'regions': regions, 'ss': bytes(ss), 'ax': spec['ax']}      # the harness writes the far pointers last


def live(name, args):
    """The stack bytes that are compared: from the bottom of the routine's frame up, but the saved bp and the return address (the routine writes under them only through its own frame)."""
    bp = bp_of(name)
    far = ORACLE.ENTRIES[name][2]
    bottom = 0 if name == '198E' else bp - ORACLE.ENTRIES[name][8]          # `198E` has no frame of its own: it writes into the caller's, anywhere in the stack
    return [(bottom, bp), (bp + 2 + (4 if far else 2), 0x10000)]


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

P8_OFF, P15_OFF, C62_OFF, C12_OFF, REC_OFF = 0x20, 0x40, 0x80, 0x100, 0x200          # the offsets the data segment's far pointers hold by default
OFFSETS = [0, 1, 2, 0x20, 0x7FFF, 0x8000, 0xFFF0, 0xFFF8, 0xFFFE, 0xFFFF]
WORDS = [0, 1, 2, 3, 0xFF, 0x100, 0x101, 0x7FFF, 0x8000, 0xFFFF]
TABLE, SCREEN, IDS, KIND, KIND2, GATE, DIVISION, LETTER, TITLE = 0xD7D5, 0xDD5C, 0xD5AA, 0x8708, 0x8716, 0xDE88, 0xDCB9, 0xA23C, 0xDCE6
FIELDS = {'hw': (2, 1), 'aw': (3, 1), 'hl': (6, 1), 'al': (7, 1), 'gf': (8, 2), 'ga': (0xA, 2)}          # the league record's fields: (offset, width)
KINDS = {'bestattack': 1, 'worstattack': 2, 'bestdefence': 3, 'worstdefence': 4, 'homewins': 5, 'homelosses': 6, 'awaywins': 7, 'awaylosses': 8}
FRAME12 = 0xFFEA          # bp of 19B7 at its entry in the harness (START - 2 - 2 - 2)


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


def word_(rng):
    return rng.choice(WORDS + [rng.randrange(65536), rng.randrange(65536)])


def stores_198e(args):
    """The addresses of the two word stores of `198E(idx, kind, value, frame)` on a stack that holds only its arguments (so that a case never stores over its own return address or at the end of the segment)."""
    ss = bytearray(0x10000)
    place_args(ss, args)
    bp = START - 8 - 4
    w = lambda a: ss[a & 0xFFFF] | ss[(a + 1) & 0xFFFF] << 8
    out = []
    for first, back in ((0xA, 0x16), (6, 0x26)):
        dx = w(bp + first)
        at = (w(bp + 4) + (w(bp + 8) * 2 & 0xFFFF) - back) & 0xFFFF
        out.append(at)
        ss[at], ss[(at + 1) & 0xFFFF] = dx & 0xFF, dx >> 8
    return out


def safe_198e(args):
    bp = START - 12
    return all(a != 0xFFFF and not ({a, (a + 1) & 0xFFFF} & set(range(bp, bp + 4))) for a in stores_198e(args))


def case_198e(rng, aim=None, kind=None):
    """`198E(idx, kind, value, frame)`; `aim` (store, address) makes that store land on the address (the arguments themselves, to see the second read after the first store)."""
    for _ in range(400 if aim else 100000):
        kind = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 0, 9, 0x10, 0x7FFF, 0x8000, 0x8003, 0xFFFF, rng.randrange(65536)]) if kind is None else kind
        frame = rng.choice([0xFFA0, 0xFFC0, 0xFFD0, 0xFF00, 0x8000, 0x1000, 0xFFFF, 0, 1, 0x0020, rng.randrange(65536)])
        if aim:
            frame = (aim[1] - 2 * kind + (0x16 if aim[0] == 1 else 0x26)) & 0xFFFF
        args = (word_(rng), kind, word_(rng), frame)
        if safe_198e(args):
            return call('198E', args, ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000))
    return None


def case_19b7(rng, b=None, arg=None, ties=True):
    """The team-statistics panel on division `b` of the byte at `arg - 1` of the caller's frame."""
    b = rng.choice([0, 1, 2, 3, 4, 5, 0x7F, 0x80, 0x81, 0xFF, rng.randrange(256), rng.randrange(1, 8)]) if b is None else b
    while True:
        off12, offr = rng.choice(OFFSETS + [rng.randrange(65536)]), rng.choice(OFFSETS + [rng.randrange(65536)])
        palette = rng.sample([0, 1, 2, 3, 5, 0x7F, 0x80, 0xB0, 0xFF, rng.randrange(256)], rng.randrange(2, 7))
        if all(((off12 + 12 * c - 12 + k) & 0xFFFF) != 0xFFFF for c in palette + [0, 0xFF] for k in (8, 0xA)):
            break
    arg = rng.choice([0xFFF8, 0xFFFF, 0xFFF1, 0x1000, 0x8000, 0, 1, rng.randrange(65536), rng.randrange(0xFEC1, 0xFFEB)]) if arg is None else arg
    if 0xFE80 <= (arg - 1) & 0xFFFF < 0xFEC0 or FRAME12 <= (arg - 1) & 0xFFFF < FRAME12 + 4:          # the bytes under the frame (the calls' own pushes) and the saved bp and return address are not modelled
        arg = 0xFFF8
    club12, rec, ds = {}, {}, {}
    small = [0, 0, 1, 2, 3, 0x7F, 0x80, 0xFF]
    big = [0, 1, 2, 3, 0xFE, 0xFF, 0x100, 0x101, 0x7FFF, 0x8000, 0xFFFF]
    for c in palette + [0, 0xFF]:
        at = off12 + 12 * c - 12
        junk(rng, club12, at, 0, 12)
        for name, (field, width) in FIELDS.items():
            v = rng.choice(big if width == 2 else small) if ties else rng.randrange(1 << 8 * width)
            putw(club12, at + field, v) if width == 2 else put(club12, at + field, v)
    low = ((b - 1) * 16 + 1) & 0xFFFF
    for k in range(16):
        ds[(low + k + TABLE) & 0xFFFF] = rng.choice(palette + palette + [rng.randrange(256)])
    s = sext8((b - 1) & 0xFF)
    junk(rng, rec, offr + 4 * s, 0x20, 0x4C)
    for i in range(1, 5):
        put(rec, offr + 4 * s + i + 0x2F, rng.choice([0, 0, rng.choice(palette), rng.randrange(256)]))
        put(rec, offr + 4 * s + i + 0x43, rng.choice([0, 1, 2, 0xFF, rng.randrange(256)]))
    return call('19B7', (arg,), ds=ds, ss={(arg - 1) & 0xFFFF: b}, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'club12': off12, 'rec': offr}, junk=rng.randrange(1000), club12=club12, rec=rec)


def case_1c5b(rng, s=None, pids=None):
    """The top-scorers panel of the division word `s` (its low byte, signed, selects the 20 player ids)."""
    s = rng.choice([0, 1, 2, 3, 4, 0x7F, 0x80, 0xFF, 0x100, 0x17F, 0x1FF, 0xFFFF, rng.randrange(65536)]) if s is None else s
    off8, off15 = rng.choice(OFFSETS + [rng.randrange(65536)]), rng.choice(OFFSETS + [rng.randrange(65536)])
    p8, p15, ds = {}, {}, {}
    for row in range(1, 21):
        player = rng.choice([0, 1, 2, 3, 7, 0xFF, 0x100, 0x1FFF, 0x2000, 0x2001, 0x4000, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536), rng.randrange(65536)]) if pids is None else pids[row - 1]
        putw(ds, IDS + 0x28 * sext8(s) + 2 * row, player)
        me = off8 + 8 * player
        junk(rng, p8, me, -1, 9)
        position = rng.choice([0, 1, 2, 3, 4, 5, 0xD, 0xFF, 0x80, rng.randrange(256)])
        put(p8, me + 6, position)
        ds[(KIND + position) & 0xFFFF] = rng.randrange(1, 256)
        ds[(KIND2 + position) & 0xFFFF] = rng.randrange(1, 256)
        junk(rng, p15, off15 + 15 * player, -1, 16)
    return call('1C5B', (s, rng.choice([0xFFF0, 0, 0x1234, rng.randrange(65536)])), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'p8': off8, 'p15': off15}, junk=rng.randrange(1000), p8=p8, p15=p15)


def effects_ec4(rng, last):
    """The answers of the command read (`0EC4`): the byte it changes (DE88), the selection through its pointer; the last one ends the screen."""
    out = []
    for k in range(rng.randrange(1, 5)):
        e = {}
        if rng.random() < .7:
            e['ds'] = {GATE: rng.choice([0, 2, 3, 4, 0xE, 0xF, 0x10, 0xFF, 5, 6, 0xD])}
        if rng.random() < .6:
            e['ptr'] = rng.choice([0, 1, 2, 5, 0x7F, 0x80, 0x81, 0xFF, rng.randrange(256)])
        out.append((rng.choice([0, 1, 0x100, 0xFFFF, rng.randrange(65536)]), e))
    out.append((rng.choice([0, 0x100, 5]), {'ds': {GATE: 1}, **({'ptr': rng.randrange(256)} if rng.random() < .5 else {})}))
    return out


def case_1d7a(rng, gate=None, answer=None):
    """The statistics screen's entry: the gate on byte 0 of the state record, the division the screen opens on, the loop on the command byte."""
    b0 = rng.choice([0, 1, 8, 9, 10, 0xFF, rng.randrange(256), rng.randrange(256)]) if gate is None else gate
    b4 = rng.choice([0, 1, 2, 5, 0xFF, rng.randrange(256)])
    off, off62 = rng.choice(OFFSETS + [rng.randrange(65536)]), rng.choice(OFFSETS + [rng.randrange(65536)])
    club = rng.choice([0, 0, 1, 2, 7, 0xFF, 0x80, rng.randrange(256)])
    rec, c62, ds = {}, {}, {}
    junk(rng, rec, off, 0, 8)
    put(rec, off, b0)
    put(rec, off + 4, b4)
    ds[(DIVISION + b4) & 0xFFFF] = club
    ds[(DIVISION + b4 + 1) & 0xFFFF] = rng.randrange(1, 256)
    junk(rng, c62, off62 + 0x3E * club - 7, -1, 2)
    put(c62, off62 + 0x3E * club - 7, rng.choice([0, 1, 2, 3, 4, 0x7F, 0x80, 0xFE, 0xFF, rng.randrange(256)]))
    for d in range(0, 256, 17):
        ds[(LETTER + d) & 0xFFFF] = rng.randrange(1, 256)
    ds[GATE] = rng.choice([0, 1, 2, 5, 0xE, 0xF, 0x10, rng.randrange(256)])
    script = {'0098': [rng.choice([0, 0x100, 0xFF00, 1, 0x101, 0xFFFF, rng.randrange(65536)]) if answer is None else answer],
              '0EC4': effects_ec4(rng, True),
              '099B': [(0, {'ds': {GATE: rng.choice([0, 1, 2, 0xE, 0xF, 3])}}) if rng.random() < .3 else 0 for _ in range(5)],
              '4694': [(0, {'ptr': rng.randrange(256)}) if rng.random() < .2 else 0 for _ in range(5)]}
    if answer is None and rng.random() < .75:
        script['0098'] = [rng.choice([0, 0x100, 0xFF00, 0x7700])]
    return call('1D7A', (), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234, 0xFF00, 0x00FF]), offsets={'rec': off, 'club62': off62}, script=script, junk=rng.randrange(1000), rec=rec, club62=c62)


CASES = {'198E': case_198e, '19B7': case_19b7, '1C5B': case_1c5b, '1D7A': case_1d7a}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def panel(b=1, table=(), clubs=None, form=None, arg=0xFFF8, off12=C12_OFF, offr=REC_OFF, ds=None, ss=None, **kw):
    """The state of a call of `19B7(arg)`: the division byte `b` at `arg - 1`; `table` the club ids of the roster slots of the division (the first is the slot 16 (b - 1) + 1, DS:D7D5 + slot); `clubs`
    {id: {field: value}} (the league record at the pointer + 12 id - 12, FIELDS); `form` {row: (club, count)} (the state record's rows of the division)."""
    club12, rec, dsw = {}, {}, {}
    low = ((b - 1) * 16 + 1) & 0xFFFF
    for k, c in enumerate(table):
        dsw[(low + k + TABLE) & 0xFFFF] = c
    for c, fields in (clubs or {}).items():
        for field, v in fields.items():
            at, width = FIELDS[field]
            (putw if width == 2 else put)(club12, off12 + 12 * c - 12 + at, v)
    for row, (c, n) in (form or {}).items():
        put(rec, offr + 4 * sext8(b - 1) + row + 0x2F, c)
        put(rec, offr + 4 * sext8(b - 1) + row + 0x43, n)
    return dict(ds={**dsw, **(ds or {})}, ss={(arg - 1) & 0xFFFF: b, **(ss or {})}, offsets={'club12': off12, 'rec': offr}, club12=club12, rec=rec, **kw)


def nm19(claim, arg=0xFFF8, **kw):
    nm(claim, '19B7', (arg,), **panel(arg=arg, **kw))


FOUR = [1, 2, 3, 4] * 4
TEAMS = {1: dict(gf=10, ga=5, hw=3, aw=1, hl=0, al=2), 2: dict(gf=7, ga=2, hw=4, aw=1, hl=1, al=2), 3: dict(gf=10, ga=9, hw=3, aw=2, hl=2, al=1), 4: dict(gf=8, ga=9, hw=1, aw=0, hl=2, al=0)}


def aim198(store, address, kind=2, idx=0x1111, value=0x2222):
    """A call of `198E` whose first (`store` 1) or second (2) store lands on `address`."""
    frame = (address - 2 * kind + (0x16 if store == 1 else 0x26)) & 0xFFFF
    return (idx, kind, value, frame)


nm('198E: the holder (the first word pushed) is stored at frame + 2 * kind - 0x16 and the value (the third) at frame + 2 * kind - 0x26, both whole words; the call pops 8 bytes', '198E', (0x0305, 3, 0x1234, 0xFF00))
nm('198E: kind 0 stores at frame - 0x16 and frame - 0x26', '198E', (0x0305, 0, 0x1234, 0xFF00))
nm('198E: kind 8, the last category, stores the holder at frame - 6 and the value at frame - 0x16', '198E', (0x0305, 8, 0x1234, 0xFF00))
nm('198E: the kind is doubled in 16 bits: 0x8001 stores where 1 does', '198E', (0x0305, 0x8001, 0x1234, 0xFF00))
nm('198E: the frame is a word and the stores wrap at 16 bits (frame 0x0010, kind 0 stores at 0xFFFA and 0xFFEA)', '198E', (0x0305, 0, 0x1234, 0x0010))
nm('198E: AX ends as 2 * kind and DX as the value', '198E', (0x0305, 5, 0xBEEF, 0xFF00))
nm('198E: the first store over the value word: the second store writes the holder (the value word was overwritten)', '198E', aim198(1, START - 6))
nm('198E: the first store over the kind word: the second store goes where the changed kind points', '198E', aim198(1, START - 4, kind=3, idx=0x0004))
nm('198E: the first store over the frame word: the second store goes where the changed frame points', '198E', aim198(1, START - 8, kind=3, idx=0xFF40))
nm('198E: the second store over the kind word (nothing is read after it)', '198E', aim198(2, START - 4))
nm('198E: the stack above the arguments is the caller\'s: a store there stays', '198E', (0x0305, 4, 0x1234, 0xFFF0 + 0x16 - 8))

nm19('19B7: the eight categories on four clubs: best attack (the most goals for), worst attack (the fewest), best defence (the fewest against), worst defence (the most), the most home wins, home defeats, away wins, away defeats; a tie keeps the first club',
     b=1, table=FOUR, clubs=TEAMS)
nm19('19B7: a tie keeps the club met first: three equal clubs hold every category they could hold, only the first is called', b=1, table=[7, 8, 9] * 5 + [7],
     clubs={7: dict(gf=4, ga=4, hw=1, aw=1, hl=1, al=1), 8: dict(gf=4, ga=4, hw=1, aw=1, hl=1, al=1), 9: dict(gf=4, ga=4, hw=1, aw=1, hl=1, al=1)})
nm19('19B7: the maxima start at 0, so a club with only zeros holds none of them, and the minima start at 0xFF, so it holds worst attack and best defence', b=1, table=[5] * 16, clubs={5: {}})
nm19('19B7: the minima start at 0xFF as words: 0xFF itself is not held (not below), 0xFE is', b=1, table=[1, 2] * 8, clubs={1: dict(gf=0xFF, ga=0xFF), 2: dict(gf=0xFE, ga=0xFE)})
nm19('19B7: a goal count above 0xFF is never below the start of the minima (0x100 not held) but is the maximum', b=1, table=[1, 2] * 8, clubs={1: dict(gf=0x100, ga=0x100), 2: dict(gf=0x1FF, ga=0x1FF)})
nm19('19B7: the goals are unsigned words: 0x8000 is more than 0x7FFF and 0xFFFF the most', b=1, table=[1, 2, 3] * 5 + [1], clubs={1: dict(gf=0x7FFF, ga=0x7FFF), 2: dict(gf=0x8000, ga=0x8000), 3: dict(gf=0xFFFF, ga=0xFFFF)})
nm19('19B7: the byte fields are home wins +2 (kind 5), home defeats +6 (kind 6), away wins +3 (kind 7), away defeats +7 (kind 8): four clubs each larger in one field', b=1, table=[1, 2, 3, 4] * 4,
     clubs={1: dict(hw=9), 2: dict(hl=8), 3: dict(aw=7), 4: dict(al=6)})
nm19('19B7: the byte fields are unsigned: 0x80 beats 0x7F, 0xFF the most', b=1, table=[1, 2, 3] * 5 + [1], clubs={1: dict(hw=0x7F, hl=0x7F, aw=0x7F, al=0x7F), 2: dict(hw=0x80, hl=0x80, aw=0x80, al=0x80), 3: dict(hw=0xFF, hl=0xFF, aw=0xFF, al=0xFF)})
nm19('19B7: the goals words are +8 and +0xA of the league record: a record with the high bytes set beside', b=1, table=[1, 2] * 8, clubs={1: dict(gf=0x0301, ga=0x0402), 2: dict(gf=0x0302, ga=0x0401)})
nm19('19B7: division 0: the byte before the roster window wraps (the first slot 0xFFF1 is above the last 0), nothing is scanned, the holders stay 0 and nothing of the table is drawn', b=0, table=FOUR, clubs=TEAMS)
nm19('19B7: division 2 scans the slots 17 to 32 (DS:D7D5 + 17 ...)', b=2, table=FOUR, clubs=TEAMS)
nm19('19B7: division 0x81 scans the slots 0x801 to 0x810', b=0x81, table=FOUR, clubs=TEAMS)
nm19('19B7: division 0xFF scans the slots 0xFF1 to 0x1000', b=0xFF, table=FOUR, clubs=TEAMS)
nm19('19B7: the slot byte 0 is the club 0 (the record at the pointer - 12): it is held like any other club, but a holder 0 is drawn as no holder', b=1, table=[0] * 16, clubs={0: dict(gf=5, ga=5, hw=5, aw=5, hl=5, al=5)})
nm19('19B7: a club id above 0x7F is a byte (0xB0 is the record 0xB0 * 12 - 12 from the pointer)', b=1, table=[0xB0] * 16, clubs={0xB0: dict(gf=3, ga=2, hw=1, aw=2, hl=3, al=1)})
nm19('19B7: the records are at the pointer + 12 * id - 12 wrapped at 16 bits (pointer 0xFFF4, club 1)', b=1, table=[1] * 16, clubs={1: dict(gf=3, ga=2, hw=1, aw=2, hl=3, al=1)}, off12=0xFFF4)
nm19('19B7: the form panel draws the rows whose club byte (+0x2F + 4 (division - 1) + row) is not 0: 0EE3(club, row + 0x10, 0x3E), 07C9 of the count (+0x43), 0283; a row with a count 0 is drawn, a club 0 is not',
     b=1, table=FOUR, clubs=TEAMS, form={1: (9, 4), 2: (0, 7), 3: (5, 0), 4: (6, 255)})
nm19('19B7: division 3 reads the rows at +8', b=3, table=FOUR, clubs=TEAMS, form={1: (9, 4), 2: (8, 7), 3: (5, 3), 4: (6, 255)})
nm19('19B7: division 0x81: the signed byte 0x80 reads the rows at -512', b=0x81, table=FOUR, clubs=TEAMS, form={1: (9, 4), 2: (8, 7), 3: (5, 3), 4: (6, 255)})
nm19('19B7: division 0: the form rows are at -4 (the byte 0xFF is signed)', b=0, table=FOUR, clubs=TEAMS, form={1: (9, 4), 2: (8, 7), 3: (5, 3), 4: (6, 255)})
nm19('19B7: the division byte is at the caller\'s frame - 1 (arg 0: the byte at 0xFFFF of the stack segment)', arg=0, b=1, table=FOUR, clubs=TEAMS)
nm19('19B7: the byte is read again for the form panel: the frame under it was cleared by then (arg - 1 = bp - 0x24 holds the first value word: 0 after the fill, division 0xFF - 1 ...)', arg=0xFFC7, b=2, table=FOUR, clubs=TEAMS,
     form={1: (9, 4), 2: (8, 7), 3: (5, 3), 4: (6, 255)})
nm19('19B7: the record the form panel reads is at the pointer in DS:D7D2 (offset 0xFFFE, rows wrap)', b=1, table=FOUR, clubs=TEAMS, offr=0xFFFE, form={1: (9, 4), 2: (8, 7), 3: (5, 3), 4: (6, 255)})

DIGITS = [0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88, 0x99, 0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF, 0x12, 0x13, 0x14, 0x15, 0x16]


def scorers(s=0, pids=None, off8=P8_OFF, off15=P15_OFF, positions=None, goals=None, glyphs=None, ds=None, **kw):
    """The state of a call of `1C5B(s, frame)`: the 20 player ids of the page (the byte of `s`, signed, times 40 above DS:D5AA), each with its position byte (+6), glyph byte (+0), goals (the 15-byte record's +5)."""
    pids = pids or list(range(0x100, 0x114))
    p8, p15, dsw = {}, {}, {}
    for row in range(1, 21):
        pid = pids[row - 1]
        putw(dsw, IDS + 0x28 * sext8(s) + 2 * row, pid)
        position = (positions or [row % 7] * 20)[row - 1]
        put(p8, off8 + 8 * pid + 6, position)
        put(p8, off8 + 8 * pid, (glyphs or DIGITS)[row - 1])
        put(p15, off15 + 15 * pid + 5, (goals or DIGITS[::-1])[row - 1])
        dsw[(KIND + position) & 0xFFFF] = (0x41 + position) & 0xFF
        dsw[(KIND2 + position) & 0xFFFF] = (0x61 + position) & 0xFF
    return dict(ds={**dsw, **(ds or {})}, offsets={'p8': off8, 'p15': off15}, p8=p8, p15=p15, **kw)


nm('1C5B: twenty rows, each with the seven calls 0C6F(kind byte, SS, buffer, kind2 byte), 041B(...), 44DC(SS, buffer, id), 039D, 07C9(SS, buffer, 0, goals), 0283, 0EE3(glyph byte, row + 3, 0x12); the ids are the words at DS:D5AA + 2 row',
   '1C5B', (0, 0xFFF0), **scorers())
nm('1C5B: the division word\'s low byte, signed, times 0x28 is added: 2 reads the ids 80 bytes up', '1C5B', (2, 0xFFF0), **scorers(s=2))
nm('1C5B: the low byte is signed: 0x80 reads 128 * 40 bytes down', '1C5B', (0x80, 0xFFF0), **scorers(s=0x80))
nm('1C5B: only the low byte of the word counts: 0x102 reads like 2', '1C5B', (0x102, 0xFFF0), **scorers(s=0x102))
nm('1C5B: the word 0xFFFF is the byte -1: the ids 40 bytes down', '1C5B', (0xFFFF, 0xFFF0), **scorers(s=0xFFFF))
nm('1C5B: the second word pushed (the caller\'s frame) is not used', '1C5B', (0, 0x1234), **scorers())
nm('1C5B: the 8-byte record is at the pointer + 8 * id wrapped at 16 bits (id 0x2000 is the record at the pointer, 0x2001 the next)', '1C5B', (0, 0xFFF0),
   **scorers(pids=[0x2000, 0x2001] * 10))
nm('1C5B: the 15-byte record is at the pointer + 15 * id wrapped at 16 bits (id 0x1112 * 15 = 0x1000E)', '1C5B', (0, 0xFFF0), **scorers(pids=[0x1112, 0x1111] * 10, off15=0xFFF8))
nm('1C5B: the position byte indexes DS:8708 and DS:8716 (0xFF reaches 0x8807 and 0x8815)', '1C5B', (0, 0xFFF0), **scorers(positions=[0xFF] * 20))
nm('1C5B: the id word is the whole word: 0xFFFF is the record at the pointer - 8', '1C5B', (0, 0xFFF0), **scorers(pids=[0xFFFF] * 20))
nm('1C5B: the stack frame holds the row (20 at the end) and the last id', '1C5B', (0, 0xFFF0), **scorers(pids=[0x0100 + k for k in range(20)]))


def screen(b0=9, b4=0, club=0, level=0, ec4=None, p099=None, p4694=None, p0098=0, ax=0xBEEF, off=REC_OFF, off62=C62_OFF, ds=None, **kw):
    """The state of a call of `1D7A()`: byte 0 (the gate) and byte 4 of the state record, the club whose division the screen opens on (DS:DCB9 + byte 4) with the byte +0x37 (the level) of its 62-byte
    record `level`, the answers of the callees (`p0098` None: none scripted)."""
    rec, c62 = {}, {}
    put(rec, off, b0)
    put(rec, off + 4, b4)
    put(c62, off62 + 0x3E * club - 7, level)
    return dict(ds={(DIVISION + b4) & 0xFFFF: club, **(ds or {})}, ax=ax, offsets={'rec': off, 'club62': off62}, rec=rec, club62=c62,
                script={'0098': [] if p0098 is None else [p0098], '0EC4': ec4 or [(0, {'ds': {GATE: 1}})], '099B': p099 or [], '4694': p4694 or []}, **kw)


END = (0, {'ds': {GATE: 1}})
nm('1D7A: byte 0 of the record below 9: 0098(1, CS, 0x1D50) is called with the flag 1 (the AH of AX stays), and its answer AL nonzero ends the routine at once', '1D7A', (), **screen(b0=8, p0098=1))
nm('1D7A: byte 0 of 9 or more: the flag is 0', '1D7A', (), **screen(b0=9, p0098=1))
nm('1D7A: the pushed word keeps the AH the routine was entered with (AX = 0xBE00 | flag)', '1D7A', (), **screen(b0=3, p0098=1, ax=0xBE77))
nm('1D7A: only AL of the answer counts: 0xFF00 goes on', '1D7A', (), **screen(b0=3, p0098=0xFF00))
nm('1D7A: an answer of 0098 the script does not give is 0 (the harness\'s default): the screen goes on', '1D7A', (), **screen(b0=3, p0098=None))
nm('1D7A: AL 0 goes on: 0085(), five 4694(SS, bp - 4), then the screen loop', '1D7A', (), **screen(b0=3, p0098=0))
nm('1D7A: no club to open on (DS:DCB9 + byte 4 is 0): the selection is 1', '1D7A', (), **screen(b4=3, club=0, level=9))
nm('1D7A: a club: the selection is the byte at +0x37 of the club\'s 62-byte record (the pointer + 0x3E * club - 7) plus 1', '1D7A', (), **screen(b4=3, club=2, level=4))
nm('1D7A: the selection is a byte: 0xFF + 1 is 0', '1D7A', (), **screen(b4=3, club=2, level=0xFF))
nm('1D7A: selection 0: the word 0xFFFF goes to 1C5B and the letter byte is read at DS:A23C - 1 with AH 0xFF', '1D7A', (), **screen(b4=3, club=2, level=0xFF))
nm('1D7A: selection 0x81: the letter and the title are those of the signed byte 0x80 (DS:A23C - 128, DS:DCE6 - 2048), the AH 0xFF', '1D7A', (), **screen(b4=3, club=2, level=0x80))
nm('1D7A: selection 5: 041B(letter byte, DS, DS:DCE6 + 16 * 4, 1, 0x29, DS, 0xDD5C), 1C5B(4, bp), 19B7(bp)', '1D7A', (), **screen(b4=3, club=2, level=4))
nm('1D7A: the command byte DE88 is 2 after the keyboard read of the first pass: it is set to 6 before 0EC4', '1D7A', (), **screen(ds={GATE: 2}))
nm('1D7A: the command byte 0xE and 0xF become 5, 0xD and 0x10 stay', '1D7A', (), **screen(ds={GATE: 0xE}, ec4=[(0, {'ds': {GATE: 0xF}}), (0, {'ds': {GATE: 0xD}}), (0, {'ds': {GATE: 0x10}}), END]))
nm('1D7A: the loop goes round until DE88 is 1 after 0EC4: three passes, the selection changed through the pointer each time', '1D7A', (),
   **screen(ec4=[(0, {'ptr': 3}), (0, {'ptr': 0x82, 'ds': {GATE: 4}}), (0, {'ptr': 7, 'ds': {GATE: 1}})]))
nm('1D7A: DE88 equal to 1 before 0EC4 and left alone: one pass', '1D7A', (), **screen(ds={GATE: 1}, ec4=[(0, {})]))
nm('1D7A: a command byte set by 099B (the keyboard poll) is tested after 0EC4 only if 0EC4 leaves it', '1D7A', (), **screen(p099=[(0, {'ds': {GATE: 1}})], ec4=[(0, {})]))
nm('1D7A: the screen buffer pointers DS:DD5C and DS:DD58 go to 0A12 as (segment, offset) of each', '1D7A', (), **screen(ds={0xDD5C: 0x34, 0xDD5D: 0x12, 0xDD5E: 0x78, 0xDD5F: 0x56, 0xDD58: 0xBC, 0xDD59: 0x9A, 0xDD5A: 0xF0, 0xDD5B: 0xDE}))
nm('1D7A: the gate byte is read at the pointer in DS:D7D2 (offset 0xFFFF wraps for byte 4 at 3)', '1D7A', (), **screen(b0=1, b4=0, off=0xFFFC, p0098=0))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 198E: every store landing on the arguments and above, every kind and frame on the edges
    for store, address, kind in itertools.product((1, 2), range(START - 8, START + 2), (1, 5, 8, 0x8002, 0)):
        for _ in range(8):
            c = case_198e(rng, aim=(store, address), kind=kind)
            if c:
                cases.append(c)
                break
    for kind, frame in itertools.product((0, 1, 2, 8, 9, 0x7FFF, 0x8000, 0xFFFF), (0, 1, 0x16, 0x26, 0x27, 0x8000, 0xFFD0, 0xFFE9, 0xFFFF, 0xFF00)):
        for idx, value in ((0x1234, 0x5678), (0xFFFF, 0), (0, 0xFFFF)):
            if safe_198e((idx, kind, value, frame)):
                cases.append(call('198E', (idx, kind, value, frame), junk=kind))
    # 19B7: the divisions and the caller's pointer
    for b, arg in itertools.product((0, 1, 2, 3, 0x10, 0x7F, 0x80, 0x81, 0xFF), (0xFFF8, 0, 0x1000, 0xFFFF)):
        cases.append(case_19b7(rng, b=b, arg=arg))
    for at in list(range(FRAME12 - 0x30, FRAME12)) + list(range(FRAME12 + 4, FRAME12 + 8)) + list(range(FRAME12 - 0x120, FRAME12 - 0x30, 5)):           # the byte the pointer reads lies in the routine's own frame
        cases.append(case_19b7(rng, b=rng.choice([1, 2, 3, 0x80]), arg=at + 1))
    for _ in range(40):
        cases.append(case_19b7(rng, ties=False))
    values = {1: [0, 1, 0x7F, 0x80, 0xFE, 0xFF], 2: [0, 1, 0xFE, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFF]}
    for field, (_, width) in FIELDS.items():
        for v1, v2 in itertools.product(values[width], repeat=2):
            cases.append(call('19B7', (0xFFF8,), **panel(b=1, table=[1, 2] * 8, clubs={1: {field: v1}, 2: {field: v2}}, junk=width)))
            cases.append(call('19B7', (0xFFF8,), **panel(b=1, table=[2, 1, 3] * 5 + [2], clubs={1: {field: v1}, 2: {field: v2}, 3: {field: v1}}, junk=width)))
    for b, rows in itertools.product((0, 1, 2, 3, 0x7F, 0x80, 0x81, 0xFF), ({1: (1, 0), 2: (0, 1), 3: (0xFF, 0xFF), 4: (7, 9)}, {1: (0, 0), 2: (0, 0), 3: (0, 0), 4: (1, 1)}, {2: (3, 3)})):
        cases.append(call('19B7', (0xFFF8,), **panel(b=b, table=FOUR, clubs=TEAMS, form=rows)))
    # 1C5B: the page words, the ids and the offsets
    for s in (0, 1, 2, 0x3F, 0x7F, 0x80, 0x81, 0xFF, 0x100, 0x101, 0x17F, 0x180, 0xFFFF, 0x8000):
        cases.append(case_1c5b(rng, s=s))
    for pid, off in itertools.product((0, 1, 7, 0x1111, 0x1112, 0x2000, 0x2001, 0x2AAA, 0x2AAB, 0x4444, 0x4445, 0x7FFF, 0x8000, 0xFFFF), (0, 0x40, 0xFFF0, 0xFFF1, 0xFFF8, 0xFFFF, 0x8000)):
        cases.append(call('1C5B', (1, 0xFFF0), **scorers(s=1, pids=[pid] * 20, off8=off, off15=off)))
    for position in (0, 1, 2, 0x7F, 0x80, 0xFE, 0xFF):
        cases.append(call('1C5B', (0, 0xFFF0), **scorers(positions=[position] * 20)))
    # 1D7A: the gate, the selection, the command byte
    for b0, answer in itertools.product((0, 1, 8, 9, 10, 0xFF), (0, 1, 0x100, 0xFF00, 0xFFFF, 0x0101)):
        for ax in (0xBEEF, 0, 0xFF00):
            cases.append(call('1D7A', (), **screen(b0=b0, p0098=answer, ax=ax)))
    for club, prev in itertools.product((0, 3, 0xFF), (0, 1, 4, 0x7E, 0x7F, 0x80, 0xFD, 0xFE, 0xFF)):
        cases.append(call('1D7A', (), **screen(b4=1, club=club, level=prev)))
    for v in list(range(0x12)) + [0x20, 0xFF]:
        cases.append(call('1D7A', (), **screen(ds={GATE: v}, ec4=[(0, {}), (0, {}), END])))
        cases.append(call('1D7A', (), **screen(ds={GATE: v}, p099=[(0, {'ds': {GATE: v}}), (0, {})], ec4=[(0, {}), END])))
        cases.append(call('1D7A', (), **screen(ds={GATE: 0}, p099=[(0, {'ds': {GATE: v}})], ec4=[(0, {}), (0, {}), END])))
        cases.append(call('1D7A', (), **screen(ds={GATE: 0}, ec4=[(0, {'ds': {GATE: v}}), END])))
    for sel in (0, 1, 2, 4, 5, 0x7F, 0x80, 0x81, 0xFF):
        cases.append(call('1D7A', (), **screen(ec4=[(0, {'ptr': sel}), (0, {'ptr': sel ^ 0x80}), END], p4694=[(0, {'ptr': 0x33})])))
    for off, off62 in itertools.product((0, 0xFFFC, 0xFFFF, 0x8000), (0, 0x40, 0xFFC1, 0xFFFF, 0x8000)):
        cases.append(call('1D7A', (), **screen(b4=2, club=3, level=6, off=off, off62=off62)))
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
    return {'task': 'T468', 'what': 'the answer (198E: AX and DX), the calls to the stubbed callees and the watched ones (names and the words read, in order; 0EC4 adds the command byte), the answers used and the bytes '
                                    'written (data segment, regions, the routine\'s frame and the caller\'s stack) by 01EF:198E, 01EF:19B7, 01EF:1C5B and 01EF:1D7A run as machine code from the listing bytes',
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
    print(f'T468 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
