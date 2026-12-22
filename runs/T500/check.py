#!/usr/bin/env python3
"""T500: nine routines of the library segment `24BC` read as machine code: `092B` and `098F` (the mouse), `0D5F` (the BIOS cursor), `126D` (the printer test), `12CD`, `1304` and `1389` (file create and open by name),
`13FA` (the current-drive test) and `1485` (the allocator): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee a stub with scripted answers).

    python3 runs/T500/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the registers, the calls, the data segment, the regions, the stack), the instructions the cases
                                             execute and the record
    python3 runs/T500/check.py --record      write lib-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't500_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES, PREFIX = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES, PINS_MODULE.PREFIX
RECORD = HERE / 'lib-r0002.json'          # the newest record (lib-r0001.json is the earlier run, kept as written)
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = {'092B': [(1, 70), (2, 70)], '098F': [(1, 200), (2, 200), (3, 200)], '0D5F': [(1, 40)], '126D': [(1, 60)], '12CD': [(1, 80), (2, 80)], '1304': [(1, 80), (2, 80)], '1389': [(1, 100), (2, 100)],
        '13FA': [(1, 40)], '1485': [(1, 120), (2, 120)]}       # {routine: [(seed, calls)]}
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


def text_of(read, name, address):
    return [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in read(name).splitlines() if line.startswith(address + '  ')]


def listing_problems(pins=None, cited=None, callees=None, prefix=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed, a stubbed callee whose return is not what the stub pops (less what its own instructions push)."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited) + (PREFIX if prefix is None else prefix):
        found = text_of(read, name, address)
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    for name, seg, address, at, text, own, extra in (CALLEES if callees is None else callees):
        body = routine_lines(read(name), address)
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in (body or []) if line.startswith(at + '  ')]
        if found != [text]:
            problems.append(f'{seg}:{address} in {name}: the return {at} is {found}, not {text!r}')
        stub = ORACLE.STUBS.get((int(seg, 16), int(own, 16)))
        m = re.match(r'(retf?)(?: (0x[0-9a-f]+|\d+))?$', text)
        pops = (int(m.group(2), 0) if m and m.group(2) else 0) - extra
        if stub is None or m is None or stub[1] != pops or stub[3] != (m.group(1) == 'retf') or stub[2] != stub[1] // 2 or MODEL.POPS.get(stub[0]) != stub[2]:
            problems.append(f'{seg}:{own}: the stub {stub} does not pop what {text!r} pops less {extra}')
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
    """The frame pointer of the routine at its entry (the far call pushes the return address and `enter` or `push bp` the old bp)."""
    return START - 2 * ORACLE.ENTRIES[name][3] - 6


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
    regs = {'AX': spec['ax'], 'BX': ORACLE.INIT['bx'], 'CX': ORACLE.INIT['cx'], 'DX': ORACLE.INIT['dx'], 'SI': ORACLE.INIT['si'], 'DI': ORACLE.INIT['di'], 'ES': ORACLE.INIT['es']}
    return {'ds': bytes(ORACLE.with_pointers(ds, spec['offsets'])), 'regions': regions, 'ss': bytes(ss), 'regs': regs}      # the harness writes the far pointers last


def live(name, args):
    """The stack bytes that are compared: from the bottom of the routine's frame up to the saved bp, and from the arguments up (the callees' calls write below the frame: their return addresses and the words they
    are pushed)."""
    bp = bp_of(name)
    return [(bp - ORACLE.ENTRIES[name][7], bp), (bp + 6, 0x10000)]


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
NEVER = {'value': None, 'calls': [], 'balanced': None, 'diff': {}}          # a routine that does not return in the instructions it may take (the retry of `12CD` that the answers never end)


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [AX, BX, CX, DX, SI, DI, ES], None for a routine that does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'], spec['offsets'], st['regs']['AX'], spec['steps'])
    if got.get('error') == 'did not return':
        CACHE[key] = NEVER
    elif 'error' in got:
        CACHE[key] = got
    elif got['fault'] is not None or got['ds_reg'] != DS_SEG:
        CACHE[key] = {'error': f'the interrupt {got["fault"]} or DS {got["ds_reg"]}'}
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'ss': bytes(got['ss'])}
        CACHE[key] = {'value': got['regs'], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new, name, args)}
    return CACHE[key]


def rule(name, args, st_spec, model):
    st = build_state(name, args, st_spec)
    value, calls, out = model.rule(name, list(args), st, st_spec['script'])
    if value is None:
        return NEVER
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
EVEN = [0, 2, 0x40, 0x80, 0x8000, 0xFFC2, 0xFFF0, 0xFFF8, 0xFFFC, 0xFFFE, 0x7FFE, 0x1234, 0xFF00]          # the offsets of records whose words are read or written: even, so that no word is across the end of the region
STR_OFFS = [0, 1, 0x100, 0x1234, 0x8000, 0xFFAF, 0xFFB0, 0xFFB1, 0xFFF0, 0xFFFE, 0xFFFF]                   # the offsets of strings (bytes only: they may cross the end of the region and wrap)
STR_LENS = [0, 1, 2, 0x10, 0x4F, 0x50, 0x51, 0x52, 0x80, 0xA0, 0xFF]
WORDS = [0, 1, 2, 0x7F, 0x80, 0xFF, 0x100, 0x1234, 0x7FFF, 0x8000, 0xFF01, 0xFFFF]
LOW_ZERO = [0, 0x100, 0x5500, 0xFF00, 0x1200]          # answers whose low byte is 0
LOW_SET = [1, 0xFF, 0x101, 0x1234, 0x5501, 0x80, 0xFFFF]      # answers whose low byte is not 0
SEG = {'rec': 0x4000, 'tick': 0x5000, 'src': 0x6000}


def put(table, at, value):
    table[at & 0xFFFF] = value & 0xFF


def putw(table, at, value):
    put(table, at, value)
    put(table, at + 1, value >> 8)


def junk(rng, table, at, low, high):
    """Nonzero junk in the bytes `at + low ... at + high - 1` (so that a read or a write at a wrong place shows)."""
    for d in range(low, high):
        put(table, at + d, rng.randrange(1, 256))


def word_pick(rng, values):
    return rng.choice(values + [rng.randrange(65536)])


def answers(rng, count, values=WORDS):
    return [word_pick(rng, values) for _ in range(count)]


def dsw(ds, at, value):
    ds[at] = value & 0xFF
    ds[at + 1] = value >> 8 & 0xFF


def string(rng, src, off, length, cover=None):
    """A Pascal string at `off` in the region `src`: the length byte and nonzero junk for the bytes after it (a few more than the routine copies, so that a longer copy shows)."""
    put(src, off, length)
    junk(rng, src, off, 1, min(length, cover or 0x50) + 4)


# ---- the mouse: 092B and 098F

def tick_words(tick, off, value):
    putw(tick, off, value & 0xFFFF)
    putw(tick, off + 2, value >> 16)


def intr_answer(rng, ax=None, bx=None, cx=None, dx=None, flags=None):
    """The answer of the interrupt stub: (AX, BX, CX, DX, flags) written into the record; the flags (and so AX) are left out once in nine."""
    return (word_pick(rng, WORDS) if ax is None else ax, word_pick(rng, WORDS) if bx is None else bx, word_pick(rng, WORDS) if cx is None else cx, word_pick(rng, WORDS) if dx is None else dx,
            word_pick(rng, WORDS) if flags is None and rng.random() > .12 else flags)


def case_092b(rng):
    rec_off = rng.choice(EVEN)
    tick_off = rng.choice(EVEN)
    rec, tick = {}, {}
    junk(rng, rec, rec_off, 0, 9)
    tick_words(tick, tick_off, rng.choice([0, 1, 0xFFFF, 0x10000, 0x12345678, 0xFFFFFFFF, rng.randrange(1 << 32)]))
    answer = intr_answer(rng, ax=rng.choice([0xFFFF, 0xFFFF, 0, 1, 0xFFFE, 0x7FFF, 0xFF, 0xFF00, rng.randrange(65536)]), bx=rng.choice([0, 1, 2, 3, 0xFF, 0x100, 0x1FF, rng.randrange(65536)]))
    script = {'26B8:00B2': [answer], '24BC:08E5': [rng.randrange(65536)], '24BC:08C0': [rng.randrange(65536)]}
    return call('092B', (SEG['rec'], rec_off), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), script=script, offsets={'tick': tick_off}, rec=rec, tick=tick)


def mouse_state(rng, rec_off, tick_off, installed, prev, prev6, delay, stamp, now):
    rec, tick = {}, {}
    junk(rng, rec, rec_off, 0, 9)
    put(rec, rec_off + 7, installed)
    put(rec, rec_off + 5, prev)
    put(rec, rec_off + 6, prev6)
    tick_words(rec, rec_off, stamp)
    tick_words(tick, tick_off, now)
    return dict(rec=rec, tick=tick, ds={0xE0DA: delay, 0xDE8C: 0x34, 0xDE8D: 0x12}, offsets={'tick': tick_off})


def threshold(delay, prev6):
    """The repeat delay `098F` compares with: the 16-bit product, signed."""
    p = delay * prev6
    return p - 0x10000 if p & 0x8000 else p


def case_098f(rng):
    rec_off = rng.choice(EVEN)
    tick_off = rng.choice(EVEN)
    installed = rng.choice([0, 1, 1, 1, 1, 2, 0xFF])
    prev = rng.choice([0, 1, 2, 3, 4, 7, 0xFF, rng.randrange(256)])
    prev6 = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    delay = rng.choice([0, 1, 2, 0x7F, 0x80, 0xFF, 0x10, rng.randrange(256)])
    same = rng.random() < .65
    buttons = prev if same else rng.choice([rng.randrange(8), prev ^ 1, prev + 0x100, rng.randrange(65536), (prev + 1) & 0xFF])
    stamp = rng.randrange(1 << 32)
    thr = threshold(delay, prev6)
    diff = thr + rng.choice([-1, 0, 1, 2, -2, rng.randrange(-5, 6), rng.randrange(-300, 300), 0x10000, -0x10000, 0x7FFF0000, rng.randrange(1 << 32)]) + (rng.choice([0, 0, 0, 1, -1, 0x7FFF, 0x8000, 0xFFFF]) << 16)
    now = stamp + diff & 0xFFFFFFFF
    x = rng.choice([0, 0x45, 0x46, 0x47, 0x81, 0x82, 0x83, 0x280, 0xFFFF, 0x100, rng.randrange(65536)])
    y = rng.choice([0, 0x4F, 0x50, 0x51, 0x77, 0x78, 0x79, 0x1DF, 0xFFFF, 0x100, rng.randrange(65536)])
    bits = [rng.choice(LOW_ZERO + LOW_SET) for _ in range(3)]
    script = {'26B8:00B2': [intr_answer(rng, bx=buttons, cx=x, dx=y)], '24BC:0259': bits, '24BC:08C0': [rng.randrange(65536)]}
    return call('098F', (SEG['rec'], rec_off), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), script=script, **mouse_state(rng, rec_off, tick_off, installed, prev, prev6, delay, stamp, now))


# ---- the BIOS cursor, the printer and the drive

def case_0d5f(rng):
    a, b = word_pick(rng, WORDS), word_pick(rng, WORDS)
    script = {'26B8:00B2': [intr_answer(rng) if rng.random() < .8 else rng.randrange(65536)]}
    return call('0D5F', (a, b), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), script=script)


def case_126d(rng):
    status = rng.choice([rng.randrange(256), 0x90, 0x80, 0x88, 0xC0, 0xA0, 0x98, 0xD0, 0x00, 0x10, 0x08, 0xFF, 0x7F, 0x81, 0x84, 0x82])
    answer = intr_answer(rng, ax=status << 8 | rng.choice([0, 0x55, 0xFF]))
    script = {'26B8:00B2': [answer if rng.random() < .9 else rng.randrange(65536)], '24BC:066F': [rng.randrange(65536)]}
    return call('126D', (), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), script=script)


def case_13fa(rng):
    drive = rng.choice([0, 1, 2, 3, 0x7F, 0x80, 0xFF, 0x101, rng.randrange(256)])
    answer = intr_answer(rng, ax=drive | rng.choice([0, 0x1900, 0xFF00, rng.randrange(256) << 8]))
    script = {'26B8:00A7': [answer if rng.random() < .9 else rng.randrange(65536)]}
    return call('13FA', (), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), script=script)


# ---- the file calls: 12CD, 1304 and 1389

def name_state(rng, length=None, off=None, cover=None):
    """The Pascal string of a file name at `off` of the region `src`."""
    off = rng.choice(STR_OFFS) if off is None else off
    src = {}
    string(rng, src, off, rng.choice(STR_LENS) if length is None else length, cover)
    return off, src


def io_answers(rng, retries, final, initial=None):
    """The answers of the file call: (AX, the word DS:DF02): `retries` times 0x98, then `final`."""
    return [(rng.randrange(65536), 0x98) for _ in range(retries)] + [(rng.randrange(65536), final)]


def case_12cd(rng):
    off, src = name_state(rng)
    mode = rng.random()
    retries = rng.choice([0, 0, 1, 2, 5])
    final = rng.choice([0, 0, 5, 0x97, 0x99, 0x9800, 0x0198, 0xFFFF, rng.randrange(65536)])
    queue = io_answers(rng, retries, final)
    if mode < .1:
        queue = queue[:-1] or [(1, None)]          # the answers end while DF02 is 0x98 (or leave it as it was)
    elif mode < .2:
        queue = [(rng.randrange(65536), None) for _ in range(rng.choice([1, 2]))]
    elif mode < .25:
        queue = [rng.randrange(65536) for _ in range(rng.choice([1, 2]))]
    elif mode < .4:
        queue = [(None, final)]
    ds = {}
    dsw(ds, 0xDF02, rng.choice([0, 0x98, 0x98, 0x99, 5, rng.randrange(65536)]))
    return call('12CD', (SEG['src'], off), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), ds=ds, script={'24BC:10A4': queue}, steps=3000, src=src)


def case_1304(rng):
    off, src = name_state(rng)
    final = rng.choice([0, 0, 0, 1, 5, 0x98, 0x100, 0xFFFF, rng.randrange(65536)])
    mode = rng.random()
    queue = [(rng.randrange(65536) if mode < .75 else None, final)] if mode < .85 else ([rng.randrange(65536)] if mode < .93 else [])
    ds = {}
    dsw(ds, 0xDF02, rng.choice([0, 0, 0x98, 5, rng.randrange(65536)]))
    return call('1304', (SEG['src'], off), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), ds=ds, script={'24BC:12CD': queue}, src=src)


def case_1389(rng):
    off, src = name_state(rng)
    opened = rng.choice(LOW_SET + LOW_ZERO)
    ds = {0xA3F1: rng.choice([0, 1, 1, 0xFF, 0x80, rng.randrange(256)])}
    script = {name: [rng.randrange(65536)] for name in ('24BC:0637', '24BC:11E1', '24BC:1054', '26C9:0B53', '26C9:0BD2')}
    script['24BC:1341'] = [opened]
    return call('1389', (SEG['src'], off, word_pick(rng, WORDS), word_pick(rng, WORDS), word_pick(rng, WORDS)), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), ds=ds, script=script, src=src)


# ---- the allocator

def case_1485(rng):
    var_off = rng.choice([o for o in EVEN if o != 0xFFFE])          # (`les di, es:[di]` at 0xFFFE would read its segment across the end of the segment: a fault on the machine)
    size = word_pick(rng, [0, 1, 0x100, 0xFA0, 0x1ea4, 0x7A88, 0xFFFF, 0x8000])
    avail_lo = rng.choice([size, size - 1, size + 1, 0, 0xFFFF, 0x8000, rng.randrange(65536)]) & 0xFFFF
    avail_hi = rng.choice([0, 0, 0, 1, 9, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)])
    block = (rng.randrange(65536), rng.choice([0, 0x1234, 0x4000, 0xFFFF, rng.randrange(65536)]))
    rec = {}
    junk(rng, rec, var_off, 0, 4)
    script = {'26C9:0303': [(avail_lo, avail_hi) if rng.random() > .1 else rng.randrange(65536)], '24BC:039D': [rng.choice(LOW_ZERO + LOW_SET)], '26C9:0116': [rng.randrange(65536)],
              '26C9:028A': [block if rng.random() > .15 else rng.randrange(65536)], '24BC:0222': [rng.randrange(65536)]}
    return call('1485', (SEG['rec'], var_off, size), ax=rng.choice([0xBEEF, 0, 0xFFFF]), junk=rng.randrange(1000), script=script, rec=rec)


CASES = {'092B': case_092b, '098F': case_098f, '0D5F': case_0d5f, '126D': case_126d, '12CD': case_12cd, '1304': case_1304, '1389': case_1389, '13FA': case_13fa, '1485': case_1485}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def rec_bytes(rec, off, installed=1, prev=0, prev6=0, stamp=0):
    """The mouse record at `off`: bytes 0-3 the stamp, byte 5 the last buttons, byte 6 the repeat count, byte 7 the flag; byte 4 junk."""
    rec.update({(off + k) & 0xFFFF: 0x11 + k for k in range(9)})
    tick_words(rec, off, stamp)
    rec.update({off + 5: prev, off + 6: prev6, off + 7: installed})


def nmouse(claim, answer, bits=(0, 0, 0), installed=1, prev=0, prev6=9, delay=2, stamp=100, now=100, off=0x80, tick_off=0x40, ax=0xBEEF, seed=5, move=0x7777):
    """`098F(rec)`: INT 33h answers `answer` (AX, BX, CX, DX, flags); `bits` the answers of `0259`; the record at `off` (stamp, prev, prev6, installed); the clock `now`."""
    rec, tick = {}, {}
    rec_bytes(rec, off, installed, prev, prev6, stamp)
    tick_words(tick, tick_off, now)
    nm(claim, '098F', (SEG['rec'], off), ax=ax, junk=seed, ds={0xE0DA: delay, 0xDE8C: 0x34, 0xDE8D: 0x12}, script={'26B8:00B2': [answer], '24BC:0259': list(bits), '24BC:08C0': [move]}, offsets={'tick': tick_off}, rec=rec, tick=tick)


# ---- 092B

def n92(claim, answer, off=0x80, tick_off=0x40, now=0x00030002, seed=5, ax=0xBEEF):
    rec, tick = {}, {}
    rec.update({off + k: 0x21 + k for k in range(9)})
    tick_words(tick, tick_off, now)
    nm(claim, '092B', (SEG['rec'], off), ax=ax, junk=seed, script={'26B8:00B2': [answer], '24BC:08E5': [0x1111], '24BC:08C0': [0x2222]}, offsets={'tick': tick_off}, rec=rec, tick=tick)


n92('092B: the reset answers AX = 0xFFFF (a driver): byte 7 := 1, byte 4 := BX low (2 buttons), the range call (0, 0x1DF, 0, 0x27F), the move (0x64, 0x64), the clock in bytes 0-3, byte 5 := 0', (0xFFFF, 2, 0x55, 0x66, 0x1234))
n92('092B: ... AX = 0: no driver: byte 7 := 0 (the other steps are the same)', (0, 2, 0x55, 0x66, 0x1234))
n92('092B: ... AX = 0xFFFE is not 0xFFFF: byte 7 := 0', (0xFFFE, 3, 0, 0, 0))
n92('092B: ... BX = 0x1FF: byte 4 takes the low byte 0xFF', (0xFFFF, 0x1FF, 0, 0, 0xABCD))
n92('092B: ... the record at the end of the segment (offset 0xFFFC): byte 7 wraps to offset 3', (0xFFFF, 2, 0, 0, 0), off=0xFFFC, now=0xFFFFFFFF)
n92('092B: ... the clock pointer at offset 0xFFFE: the high word is read at offset 0', (0xFFFF, 2, 0, 0, 0), tick_off=0xFFFE, now=0x89ABCDEF)


# ---- 098F

nmouse('098F: byte 7 = 0 (no driver): nothing is called and the registers are the entry\'s (ES:DI the record)', (1, 2, 3, 4, 5), installed=0)
nmouse('098F: a new button state (BX = 1, byte 5 = 0): byte 5 := 1, byte 6 := 5, the test of button 1 (`0259(1, 1)`) answers 1: key code 2, the pointer moved to (0x64, 0x64), the clock stamped', (0x1111, 1, 0x80, 0x60, 0x2222), bits=(1, 0, 0), prev=0)
nmouse('098F: ... the answer 0 of button 1 and 1 of button 2 give key code 1', (0x1111, 2, 0x80, 0x60, 0x2222), bits=(0, 1, 1), prev=0)
nmouse('098F: ... button 3 alone gives key code 0x20', (0x1111, 4, 0x80, 0x60, 0x2222), bits=(0, 0, 1), prev=0)
nmouse('098F: ... the answer 0x100 has the low byte 0: not pressed', (0x1111, 4, 0x80, 0x60, 0x2222), bits=(0x100, 0x100, 0x100), prev=0)
nmouse('098F: the same buttons (BX = byte 5 = 1) and the clock more than byte 6 * DS:E0DA past the stamp (diff 11 > 10): repeat: byte 6 := 1 and key code 2', (0x1111, 1, 0x80, 0x60, 0x2222), bits=(1, 0, 0), prev=1, prev6=5, delay=2, stamp=100, now=111)
nmouse('098F: ... diff 10 is not more than 10: no repeat, byte 6 stays 5, the position (x 0x80, y 0x60) is inside: nothing', (0x1111, 1, 0x80, 0x60, 0x2222), bits=(1, 1, 1), prev=1, prev6=5, delay=2, stamp=100, now=110)
nmouse('098F: ... no repeat but the pointer is left of 0x46: key code 7 (buttons do not count without a fresh press)', (0x1111, 1, 0x45, 0x60, 0x2222), bits=(1, 1, 1), prev=1, prev6=5, delay=2, stamp=100, now=105)
nmouse('098F: ... x = 0x46 is not left: y = 0x4F is above 0x50: key code 5', (0x1111, 0, 0x46, 0x4F, 0x2222), prev=0, prev6=0, delay=2, stamp=100, now=100)
nmouse('098F: ... x = 0x83 is right of 0x82: key code 8', (0x1111, 0, 0x83, 0x60, 0x2222), prev=0, delay=2)
nmouse('098F: ... x = 0x82 is inside, y = 0x79 is below 0x78: key code 6', (0x1111, 0, 0x82, 0x79, 0x2222), prev=0, delay=2)
nmouse('098F: ... y = 0x78 and x = 0x46 are inside: nothing is called after the tests', (0x1111, 0, 0x46, 0x78, 0x2222), prev=0, delay=2)
nmouse('098F: the delay product 0x80 * 0x80 = 0x4000 (positive): diff 0x4001 is a repeat, 0x4000 is not', (0, 1, 0x80, 0x60, 0), bits=(1, 0, 0), prev=1, prev6=0x80, delay=0x80, stamp=0, now=0x4001)
nmouse('098F: ... the product 0xFF * 0xFF = 0xFE01 is negative as a signed word (the listing\'s `cdq` is `cwd` here: DX = 0xFFFF): every diff above -0x1FF is a repeat (diff 0)', (0, 1, 0x80, 0x60, 0), bits=(1, 0, 0), prev=1, prev6=0xFF, delay=0xFF, stamp=500, now=500)
nmouse('098F: ... the same with the clock before the stamp by 0x200 (diff -0x200 is not above -0x1FF): not a repeat', (0, 1, 0x80, 0x60, 0), bits=(1, 0, 0), prev=1, prev6=0xFF, delay=0xFF, stamp=0x1000, now=0x1000 - 0x200)
nmouse('098F: ... the borrow of the 32-bit difference: the clock 0x00010000 and the stamp 0x0000FFFF (diff 1)', (0, 1, 0x80, 0x60, 0), bits=(1, 0, 0), prev=1, prev6=0, delay=0, stamp=0xFFFF, now=0x10000)
nmouse('098F: ... a high word of the difference of 1 is a repeat whatever the low words', (0, 1, 0x80, 0x60, 0), bits=(1, 0, 0), prev=1, prev6=5, delay=2, stamp=0x10, now=0x10 + 0x10000 - 100)
nmouse('098F: ... BX = 0x101 is not byte 5 = 1: a fresh press (byte 5 := 1, byte 6 := 5)', (0, 0x101, 0x80, 0x60, 0), bits=(1, 0, 0), prev=1)
nmouse('098F: the record at the end of the segment (offset 0xFFF8) and the clock pointer at 0xFFFE', (0x1111, 1, 0x80, 0x60, 0x2222), bits=(1, 0, 0), prev=0, off=0xFFF8, tick_off=0xFFFE, now=0x12345678)


# ---- 0D5F, 126D, 13FA

nm('0D5F: INT 10h with AH = 2, BH = 0, DH = the low byte of the first word pushed (0x1A), DL = that of the last (1)', '0D5F', (0x1A, 1), script={'26B8:00B2': [(0x0203, 0x0004, 0x0005, 0x0006, 0xF202)]}, junk=3)
nm('0D5F: ... the high bytes of the words are dropped', '0D5F', (0x1234, 0xABCD), script={'26B8:00B2': [(1, 2, 3, 4, 5)]}, junk=4)
for status, claim in ((0x90, '126D: status 0x90 (not busy, selected): the answer 1, no message'), (0x10, '126D: ... bit 7 clear (busy): "printer not ready"'), (0xD0, '126D: ... bit 6 set: "printer not ready"'),
                      (0xB0, '126D: ... bit 5 set: "printer not ready"'), (0x98, '126D: ... bit 3 set (I/O error) with bits 7 and 6, 5 clear: "printer off line"'), (0xC8, '126D: ... bit 6 wins over bit 3: "printer not ready"'),
                      (0x91, '126D: ... bit 0 (time out) alone is not tested: the answer 1'), (0x94, '126D: ... bit 2 alone is not tested: the answer 1'), (0x00, '126D: ... status 0: "printer not ready"')):
    nm(claim, '126D', (), script={'26B8:00B2': [(status << 8 | 0x34, 0xB1, 0xC1, 0xD1, 0xF1F1)], '24BC:066F': [0x1357]}, junk=status)
nm('126D: ... INT 17h writes nothing (a scalar answer): the status is the 2 the routine stored: "printer not ready"', '126D', (), script={'26B8:00B2': [0x4444], '24BC:066F': [0x1357]}, junk=7)
nm('13FA: DOS function 0x19 returns the drive in AL: 1 (B:) is a floppy: the answer 1', '13FA', (), script={'26B8:00A7': [(0x1901, 0, 0, 0, 0xAAAA)]}, junk=3)
nm('13FA: ... drive 0 (A:) is a floppy', '13FA', (), script={'26B8:00A7': [(0x1900, 0, 0, 0, 0x0001)]}, junk=4)
nm('13FA: ... drive 2 (C:) is not: the answer 0', '13FA', (), script={'26B8:00A7': [(0x1902, 0, 0, 0, 0x0001)]}, junk=5)
nm('13FA: ... drive 0xFF is not (the byte is compared unsigned)', '13FA', (), script={'26B8:00A7': [(0x19FF, 0, 0, 0, 0x0001)]}, junk=6)


# ---- 12CD, 1304, 1389

def nstring(length, off=0x100, seed=5):
    rng = random.Random(seed)
    src = {}
    string(rng, src, off, length)
    return src


nm('12CD: the name is cut to 0x50, pushed as (ss, buffer, 0x3C00) to `10A4`; DF02 = 0 ends it', '12CD', (SEG['src'], 0x100), src=nstring(8), script={'24BC:10A4': [(0x1234, 0)]}, junk=1)
nm('12CD: ... DF02 = 0x98 repeats the call (drive not ready), then 0 ends it', '12CD', (SEG['src'], 0x100), src=nstring(8), script={'24BC:10A4': [(1, 0x98), (2, 0x98), (3, 0)]}, junk=2)
nm('12CD: ... a name of 0x51 bytes is cut to 0x50', '12CD', (SEG['src'], 0x100), src=nstring(0x51), script={'24BC:10A4': [(1, 0)]}, junk=3)
nm('12CD: ... a name of 0x4F bytes is not cut', '12CD', (SEG['src'], 0x100), src=nstring(0x4F), script={'24BC:10A4': [(1, 0)]}, junk=3)
nm('12CD: ... the empty name', '12CD', (SEG['src'], 0x100), src=nstring(0), script={'24BC:10A4': [(1, 0)]}, junk=3)
nm('12CD: ... a name across the end of the segment wraps to offset 0', '12CD', (SEG['src'], 0xFFF0), src=nstring(0x30, 0xFFF0), script={'24BC:10A4': [(1, 0)]}, junk=3)
nm('12CD: ... the answers end while DF02 is 0x98: the retry never ends (no return in the instructions it may take)', '12CD', (SEG['src'], 0x100), src=nstring(3), script={'24BC:10A4': [(1, 0x98), (2, 0x98)]}, junk=3, steps=3000)
nm('12CD: ... a scalar answer leaves DF02 as it was (0x98 at the start): the retry never ends', '12CD', (SEG['src'], 0x100), src=nstring(3), script={'24BC:10A4': [7]}, ds={0xDF02: 0x98, 0xDF03: 0}, junk=3, steps=3000)
nm('12CD: ... DF02 = 0x0198 is not 0x98', '12CD', (SEG['src'], 0x100), src=nstring(3), script={'24BC:10A4': [(1, 0x198)]}, junk=3)
nm('1304: DF02 = 0 after `12CD`: the answer 1 (AH is the stub\'s)', '1304', (SEG['src'], 0x100), src=nstring(5), script={'24BC:12CD': [(0x7700, 0)]}, junk=1)
nm('1304: ... DF02 = 5: the answer 0', '1304', (SEG['src'], 0x100), src=nstring(5), script={'24BC:12CD': [(0x7701, 5)]}, junk=2)
nm('1304: ... DF02 = 0x100 is not 0: the answer 0', '1304', (SEG['src'], 0x100), src=nstring(5), script={'24BC:12CD': [(0x7701, 0x100)]}, junk=2)
nm('1389: the open fails (AL = 0): the answer 0 and nothing else is called', '1389', (SEG['src'], 0x100, 0x4321, 0x8765, 0x1111), src=nstring(5), script={'24BC:1341': [0x7700]}, junk=1, ds={0xA3F1: 1})
nm('1389: ... the open succeeds with the note off (DS:A3F1 = 0): `11E1(ptr, word)` and `1054()`, the answer 1', '1389', (SEG['src'], 0x100, 0x4321, 0x8765, 0x1111), src=nstring(5), script={'24BC:1341': [0x7701]}, junk=2, ds={0xA3F1: 0})
nm('1389: ... with the note on: "loading " + the name is shown by `0637` first', '1389', (SEG['src'], 0x100, 0x4321, 0x8765, 0x1111), src=nstring(5), script={'24BC:1341': [0x7701]}, junk=3, ds={0xA3F1: 1})
nm('1389: ... the answer of `1341` with AL = 0 but AH set (0x0100) is a failure', '1389', (SEG['src'], 0x100, 0x4321, 0x8765, 0x1111), src=nstring(5), script={'24BC:1341': [0x0100]}, junk=4, ds={0xA3F1: 0})
nm('1389: ... a name of 0x52 bytes is cut to 0x50', '1389', (SEG['src'], 0x100, 0x4321, 0x8765, 0x1111), src=nstring(0x52), script={'24BC:1341': [0x7701]}, junk=5, ds={0xA3F1: 1})


# ---- 1485

def n85(claim, avail=(0x1000, 0), size=0x100, ask=0, block=(0x1234, 0x5678), off=0x40, seed=5, ax=0xBEEF):
    rec = {off + k: 0x31 + k for k in range(4)}
    nm(claim, '1485', (SEG['rec'], off, size), ax=ax, junk=seed, script={'26C9:0303': [avail], '24BC:039D': [ask], '26C9:0116': [0x5151], '26C9:028A': [block], '24BC:0222': [0x6262]}, rec=rec)


n85('1485: the size 0x100 fits the free block 0x1000: the word pushed to `039D` is 0 (AH = the size\'s high byte 1: 0x0100), no stop; `028A(size)` gives the block, its address is stored in the variable, the block is cleared (address, size, 0)')
n85('1485: ... the size equal to the free block: not larger (0)', avail=(0x100, 0), size=0x100)
n85('1485: ... one more than the free block: larger (1), the answer of `039D` 0: no stop', avail=(0xFF, 0), size=0x100)
n85('1485: ... `039D` answers 1: the stop `0116` is called with AX = 0', avail=(0xFF, 0), size=0x100, ask=1)
n85('1485: ... the answer 0x0100 has the low byte 0: no stop', avail=(0xFF, 0), size=0x100, ask=0x100)
n85('1485: ... the free block above 64 KiB (high word 1): never larger', avail=(0, 1), size=0xFFFF)
n85('1485: ... the high word 0x8000 is negative as a signed word: always larger', avail=(0xFFFF, 0x8000), size=0x10)
n85('1485: ... the high word 0x7FFF is positive: not larger', avail=(0, 0x7FFF), size=0xFFFF)
n85('1485: ... the variable at the end of the segment (offset 0xFFFC)', off=0xFFFC)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    # 092B: the answer of the reset against 0xFFFF, the button count
    for ax, bx in itertools.product((0xFFFF, 0xFFFE, 0x7FFF, 0, 0xFF00, 1), (0, 1, 2, 3, 0xFF, 0x100, 0x1FF, 0xFFFF)):
        s = random.Random(ax ^ bx)
        rec, tick = {}, {}
        junk(s, rec, 0x80, 0, 9)
        tick_words(tick, 0x40, s.randrange(1 << 32))
        cases.append(call('092B', (SEG['rec'], 0x80), junk=bx & 0xFF, ax=ax ^ 0x55, script={'26B8:00B2': [(ax, bx, 1, 2, 3)]}, rec=rec, tick=tick))
    for rec_off, tick_off in itertools.product((0, 0xFFF8, 0xFFFC, 0xFFFE, 0x8000), (0, 0xFFFC, 0xFFFE, 0x40, 0x1234)):
        s = random.Random(rec_off ^ tick_off)
        rec, tick = {}, {}
        junk(s, rec, rec_off, 0, 9)
        tick_words(tick, tick_off, s.randrange(1 << 32))
        cases.append(call('092B', (SEG['rec'], rec_off), junk=tick_off & 0xFF, script={'26B8:00B2': [intr_answer(s, ax=0xFFFF)]}, offsets={'tick': tick_off}, rec=rec, tick=tick))
    for _ in range(10):
        cases.append(case_092b(rng))
    # 098F: the buttons against byte 5, byte 7, the threshold and the clock difference
    for installed, prev, buttons in itertools.product((0, 1, 2), (0, 1, 3, 0xFF), (0, 1, 3, 0xFF, 0x100, 0x101)):
        s = random.Random(installed * 7 + prev + buttons)
        cases.append(call('098F', (SEG['rec'], 0x80), junk=prev, script={'26B8:00B2': [intr_answer(s, bx=buttons, cx=0x90, dx=0x60)], '24BC:0259': [1, 1, 1], '24BC:08C0': [3]},
                          **mouse_state(s, 0x80, 0x40, installed, prev, 5, 2, 1000, 1011)))
    for delay, prev6 in itertools.product((0, 1, 2, 0x80, 0xFE, 0xFF), (0, 1, 5, 0x80, 0xFF)):
        thr = threshold(delay, prev6)
        for e in (-1, 0, 1):
            s = random.Random(delay * 300 + prev6 + e)
            stamp = s.randrange(1 << 32)
            now = (stamp + thr + e) & 0xFFFFFFFF
            cases.append(call('098F', (SEG['rec'], 0x80), junk=prev6, script={'26B8:00B2': [intr_answer(s, bx=1, cx=0x90, dx=0x60)], '24BC:0259': [1, 0, 0], '24BC:08C0': [3]},
                              **mouse_state(s, 0x80, 0x40, 1, 1, prev6, delay, stamp, now)))
    for hi, lo_pair in itertools.product((0, 1, 2, 0xFFFF, 0xFFFE, 0x7FFF, 0x8000, 0x8001), ((0, 1), (1, 0), (0xFFFF, 0), (0, 0xFFFF), (5, 5), (0xFFFE, 1))):
        s = random.Random(hi * 9 + lo_pair[0] * 3 + lo_pair[1])
        stamp = (s.randrange(0x10000) << 16) | lo_pair[0]
        now = (stamp + (hi << 16) + (lo_pair[1] - lo_pair[0])) & 0xFFFFFFFF
        cases.append(call('098F', (SEG['rec'], 0x80), junk=hi & 0xFF, script={'26B8:00B2': [intr_answer(s, bx=2, cx=0x90, dx=0x60)], '24BC:0259': [0, 1, 0], '24BC:08C0': [3]},
                          **mouse_state(s, 0x80, 0x40, 1, 2, 3, 0x20, stamp, now)))
    for hi, e in itertools.product((0, 1, 0xFFFF, 0xFFFE, 0x7FFF, 0x8000, 0x8001, 2), (-1, 0, 1)):
        s = random.Random(hi * 5 + e)
        stamp = s.randrange(1 << 32)
        now = (stamp + threshold(0xFF, 0xFF) + e + (hi << 16)) & 0xFFFFFFFF
        cases.append(call('098F', (SEG['rec'], 0x80), junk=hi & 0xFF, script={'26B8:00B2': [intr_answer(s, bx=2, cx=0x90, dx=0x60)], '24BC:0259': [0, 1, 0], '24BC:08C0': [3]},
                          **mouse_state(s, 0x80, 0x40, 1, 2, 0xFF, 0xFF, stamp, now)))
    for x, y, fresh in itertools.product((0x45, 0x46, 0x47, 0x81, 0x82, 0x83, 0, 0xFFFF), (0x4F, 0x50, 0x51, 0x77, 0x78, 0x79, 0, 0xFFFF), (0, 1)):
        if (x, y) in ((0x46, 0x50), (0x82, 0x78), (0x47, 0x51)) or rng.random() < .55:
            s = random.Random(x ^ y ^ fresh)
            cases.append(call('098F', (SEG['rec'], 0x80), junk=fresh, script={'26B8:00B2': [intr_answer(s, bx=3, cx=x, dx=y)], '24BC:0259': [fresh, 0, fresh], '24BC:08C0': [3]},
                              **mouse_state(s, 0x80, 0x40, 1, 3 if fresh else 3, 5, 2, 100, 100 + 11 * fresh)))
    for bits in itertools.product((0, 1, 0x100, 0x101), repeat=3):
        if rng.random() < .35:
            s = random.Random(sum(bits))
            for prev, now in ((0, 100), (7, 112), (7, 108)):
                cases.append(call('098F', (SEG['rec'], 0x80), junk=sum(bits) & 0xFF, script={'26B8:00B2': [intr_answer(s, bx=prev, cx=0x90, dx=0x60)], '24BC:0259': list(bits), '24BC:08C0': [3]},
                                  **mouse_state(s, 0x80, 0x40, 1, prev, 5, 2, 100, now)))
    for rec_off, tick_off in itertools.product((0, 0xFFF8, 0xFFFE, 0x8000), (0, 0xFFFC, 0xFFFE)):
        s = random.Random(rec_off ^ tick_off)
        cases.append(call('098F', (SEG['rec'], rec_off), junk=tick_off & 0xFF, script={'26B8:00B2': [intr_answer(s, bx=1, cx=0x10, dx=0x60)], '24BC:0259': [1, 0, 0], '24BC:08C0': [3]},
                          **mouse_state(s, rec_off, tick_off, 1, 0, 5, 2, 100, 100)))
    for _ in range(40):
        cases.append(case_098f(rng))
    # 0D5F
    for a, b in itertools.product((0, 1, 0x1A, 0xFF, 0x100, 0x1234), (0, 1, 0x50, 0xFF, 0x100, 0xFFFF)):
        s = random.Random(a ^ b)
        cases.append(call('0D5F', (a, b), junk=b & 0xFF, script={'26B8:00B2': [intr_answer(s)]}))
    # 126D: the status byte, every value
    for status in range(256):
        s = random.Random(status)
        cases.append(call('126D', (), junk=status, ax=status * 257, script={'26B8:00B2': [(status << 8 | s.randrange(256), 1, 2, 3, status * 3)], '24BC:066F': [s.randrange(65536)]}))
    # 13FA: the drive
    for drive, ah in itertools.product((0, 1, 2, 3, 0x7F, 0x80, 0xFE, 0xFF), (0, 0x19, 0xFF)):
        cases.append(call('13FA', (), junk=drive, ax=ah << 8, script={'26B8:00A7': [(ah << 8 | drive, 5, 6, 7, ah << 8 | 0x46)]}))
    # 12CD, 1304, 1389: the name's length against 0x50, its place against the segment end
    for length, off in itertools.product(STR_LENS, STR_OFFS):
        s = random.Random(length * 7 + off)
        src = {}
        string(s, src, off, length)
        cases.append(call('12CD', (SEG['src'], off), junk=length, src=src, script={'24BC:10A4': [(s.randrange(65536), 0)]}))
        cases.append(call('1304', (SEG['src'], off), junk=length, src=src, script={'24BC:12CD': [(s.randrange(65536), s.choice([0, 1]))]}))
        cases.append(call('1389', (SEG['src'], off, 1, 2, 3), junk=length, src=src, ds={0xA3F1: length & 1}, script={'24BC:1341': [s.choice([0, 1, 0x100])]}))
    # 12CD: the retries against the answers
    for retries, final, initial in itertools.product((0, 1, 3, 7), (0, 0x98, 0x99, 0x0198, 0x9800, 1), (0, 0x98)):
        s = random.Random(retries * 99 + final + initial)
        src = {}
        string(s, src, 0x100, 6)
        ds = {}
        dsw(ds, 0xDF02, initial)
        cases.append(call('12CD', (SEG['src'], 0x100), junk=retries, ds=ds, src=src, steps=3000, script={'24BC:10A4': io_answers(s, retries, final)}))
    # 1304: DF02 against 0
    for value, initial in itertools.product((0, 1, 0x100, 0xFF, 0x8000, 0xFFFF), (0, 5)):
        s = random.Random(value + initial)
        src = {}
        string(s, src, 0x100, 6)
        ds = {}
        dsw(ds, 0xDF02, initial)
        cases.append(call('1304', (SEG['src'], 0x100), junk=value & 0xFF, ds=ds, src=src, script={'24BC:12CD': [(s.randrange(65536), value)]}))
        cases.append(call('1304', (SEG['src'], 0x100), junk=value & 0xFF, ds=ds, src=src, script={'24BC:12CD': [s.randrange(65536)]}))
    # 1389: the open's answer against the note
    for answer, verbose in itertools.product((0, 1, 0x100, 0x101, 0xFF, 0xFF00, 0x8000), (0, 1, 0xFF, 0x80)):
        s = random.Random(answer + verbose)
        src = {}
        string(s, src, 0x100, 6)
        cases.append(call('1389', (SEG['src'], 0x100, 0x1234, 0x5678, answer), junk=verbose, ds={0xA3F1: verbose}, src=src, ax=answer ^ 0xFFFF,
                          script={'24BC:1341': [answer], '24BC:0637': [s.randrange(65536)], '24BC:11E1': [s.randrange(65536)], '24BC:1054': [s.randrange(65536)], '26C9:0B53': [1], '26C9:0BD2': [2]}))
    # 1485: the size against the free block, the high word's sign, the answer of the question
    values = [0, 1, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF]
    for size, lo, hi in itertools.product((0, 1, 0x100, 0x1FF, 0x8000, 0xFFFF), values, (0, 1, 0x7FFF, 0x8000, 0x8001, 0xFFFE, 0xFFFF)):
        if size in (lo, lo + 1, lo - 1) or rng.random() < .12:
            rec = {}
            junk(rng, rec, 0x40, 0, 4)
            cases.append(call('1485', (SEG['rec'], 0x40, size), junk=size & 0xFF, script={'26C9:0303': [(lo, hi)], '24BC:039D': [rng.choice([0, 1, 0x100])], '26C9:0116': [1], '26C9:028A': [(0x1111, 0x2222)], '24BC:0222': [3]}, rec=rec))
    for ask in (0, 1, 0x100, 0x101, 0xFF00, 0xFFFF):
        for size in (0x0100, 0x7F01):
            rec = {}
            junk(rng, rec, 0x40, 0, 4)
            cases.append(call('1485', (SEG['rec'], 0x40, size), junk=ask & 0xFF, script={'26C9:0303': [(5, 0)], '24BC:039D': [ask], '26C9:0116': [0x7777], '26C9:028A': [(0x3333, 0x4444)], '24BC:0222': [0x5555]}, rec=rec))
    for block, off in itertools.product(((0, 0), (1, 0), (0xFFFF, 0xFFFF), (0x1234, 0x5678)), (0, 0xFFFC, 0x8000)):
        rec = {}
        junk(rng, rec, off, 0, 4)
        cases.append(call('1485', (SEG['rec'], off, 0x200), junk=off & 0xFF, script={'26C9:0303': [(0x1000, 0)], '24BC:039D': [0], '26C9:028A': [block]}, rec=rec))
    for _ in range(40):
        cases.append(case_1485(rng))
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
DEAD = {}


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
    return {'task': 'T500', 'what': 'the registers at the return ([AX, BX, CX, DX, SI, DI, ES]; null for a routine that does not return in the instructions it may take), the calls to the stubbed callees (names and the words '
                                    'read, in order) and the bytes written (data segment, regions, the routine\'s frame) by 24BC:092B, 098F, 0D5F, 126D, 12CD, 1304, 1389, 13FA and 1485 run as machine code from the listing bytes',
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
    print(f'T500 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
