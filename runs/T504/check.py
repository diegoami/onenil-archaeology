#!/usr/bin/env python3
"""T504: twelve routines of the library segment `24BC` read as machine code: `18FF` (the timer-tick handler, entered at its register saves `18F7`), `194F` (the timer vector set or restore), `197C` (the timer rate), `1991`
(the timer reset), `19A6` (the wait), `19ED` (the text mode), `1A45`, `1AB7` and `1AD5` (the palette set-up), `1B08`, `1B1C` and `1B30` (the VGA graphics controller and the screen fill): the listing they are run from, the rule the
finding states (`model.py`) and the routines' machine code (every callee a stub with scripted answers, every port write recorded).

    python3 runs/T504/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the registers, the calls and port writes, the data segment, the regions, the stack), the instructions the cases
                                             execute and the record
    python3 runs/T504/check.py --record      write lib12-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't504_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES, PREFIX, ENTRY_SAVES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES, PINS_MODULE.PREFIX, PINS_MODULE.ENTRY_SAVES
RECORD = HERE / 'lib12-r0002.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = {'18FF': [(1, 160), (2, 160)], '194F': [(1, 50)], '197C': [(1, 50)], '1991': [(1, 40)], '19A6': [(1, 200), (2, 200), (3, 200)], '19ED': [(1, 60)], '1A45': [(1, 70)], '1AB7': [(1, 30)], '1AD5': [(1, 50)],
        '1B08': [(1, 50)], '1B1C': [(1, 50)], '1B30': [(1, 150), (2, 150)]}       # {routine: [(seed, calls)]}
NAMES = list(ORACLE.ENTRIES)
OPCODES = {0x50: 'push ax', 0x53: 'push bx', 0x51: 'push cx', 0x52: 'push dx', 0x56: 'push si', 0x57: 'push di', 0x1E: 'push ds', 0x06: 'push es'}          # the one-byte pushes of the handler's entry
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


def listing_problems(pins=None, cited=None, callees=None, prefix=None, read=read_listing, entry=None):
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
    name, address, saves = ENTRY_SAVES if entry is None else entry
    found = [m for line in read(name).splitlines() for m in [re.match(rf'^{address}\s+db ((?:[0-9A-F]{{2}} ?)+)', line)] if m]
    decoded = [OPCODES.get(int(b, 16), b) for b in found[0].group(1).split()] if len(found) == 1 else None
    if decoded != saves:
        problems.append(f'{name} {address}: the entry holds {decoded}, not {saves}')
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
    """The frame pointer of the routine at its entry (the call pushes the return address, 4 bytes for a far routine and 2 for a near one, and `enter` or `push bp` the old bp; the handler: the interrupt's 3 words, the 8
    register saves and bp)."""
    kind = ORACLE.ENTRIES[name][2]
    return START - 2 * ORACLE.ENTRIES[name][3] - {'far': 6, 'near': 4, 'handler': 18}[kind]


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
    regs = {'AX': spec['ax'], 'BX': ORACLE.INIT['bx'], 'CX': ORACLE.INIT['cx'], 'DX': ORACLE.INIT['dx'], 'SI': ORACLE.INIT['si'], 'DI': ORACLE.INIT['di'], 'ES': ORACLE.INIT['es'], 'BP': ORACLE.INIT['bp'],
            'DS': ORACLE.INIT['ds_handler'] if ORACLE.ENTRIES[name][2] == 'handler' else DS_SEG}
    return {'ds': bytes(ORACLE.with_pointers(ds, spec['offsets'])), 'regions': regions, 'ss': bytes(ss), 'regs': regs}      # the harness writes the far pointers last


def live(name, args):
    """The stack bytes that are compared: from the bottom of the routine's frame up to the saved bp, and from the arguments up (the callees' calls write below the frame: their return addresses and the words they
    are pushed)."""
    bp = bp_of(name)
    kind = ORACLE.ENTRIES[name][2]
    if kind == 'handler':
        return [(bp, 0x10000)]
    return [(bp - ORACLE.ENTRIES[name][7], bp), (bp + {'far': 6, 'near': 4}[kind], 0x10000)]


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
NEVER = {'value': None, 'calls': [], 'balanced': None, 'diff': {}}          # a routine that does not return in the instructions it may take (the wait of `19A6` that the answers never end)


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
    elif got['fault'] is not None:
        CACHE[key] = {'error': f'the interrupt {got["fault"]}'}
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
WORDS = [0, 1, 2, 0x7F, 0x80, 0xFF, 0x100, 0x1234, 0x7FFF, 0x8000, 0xFF01, 0xFFFF]
LOW_ZERO = [0, 0x100, 0x5500, 0xFF00, 0x1200]          # answers whose low byte is 0
LOW_SET = [1, 0xFF, 0x101, 0x1234, 0x5501, 0x80, 0xFFFF]      # answers whose low byte is not 0
LONGS = [0, 1, 2, 0xFFFF, 0x10000, 0x10001, 0x7FFF, 0x8000, 0x7FFFFFFF, 0x80000000, 0x80000001, 0xFFFFFFFF, 0xFFFFFFFE, 0x12345678, 0x0001FFFF, 0x00010000]
FLAGS = [0x0002, 0x0202, 0x0246, 0x0A97, 0x0003, 0x0483, 0x0AD7, 0x0212]        # flags words an interrupt can push (bit 1 set; no trap, no I/O privilege)
SEG = {'tick': 0x5000}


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


def dsw(ds, at, value):
    ds[at] = value & 0xFF
    ds[at + 1] = value >> 8 & 0xFF


def tick_words(tick, off, value):
    putw(tick, off, value & 0xFFFF)
    putw(tick, off + 2, value >> 16)


def intr_answer(rng, ax=None, bx=None, cx=None, dx=None, flags=None):
    """The answer of the interrupt stub: (AX, BX, CX, DX, flags) written into the record; the flags (and so AX) are left out once in nine."""
    return (word_pick(rng, WORDS) if ax is None else ax, word_pick(rng, WORDS) if bx is None else bx, word_pick(rng, WORDS) if cx is None else cx, word_pick(rng, WORDS) if dx is None else dx,
            word_pick(rng, WORDS) if flags is None and rng.random() > .12 else flags)


def intr_script(rng):
    """One answer of the interrupt stub: a record (nine in ten) or a plain AX."""
    return intr_answer(rng) if rng.random() < .85 else rng.randrange(65536)


AX_CHOICES = [0xBEEF, 0, 0xFFFF, 0x1234, 0x00FF, 0xFF00]


# ---- the timer: 18FF, 194F, 197C, 1991

def case_18ff(rng):
    tick_off = rng.choice(EVEN)
    ds = {}
    dsw(ds, 0xE0D8, rng.choice([0, 1, 2, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]))
    dsw(ds, 0xA4CC, rng.choice([0, 1, 2, 0x3F, 0x40, 0x40, 0x41, 0xFF, 0x100, 0xFFFF, 0x4000, rng.randrange(65536)]))
    tick = {}
    tick_words(tick, tick_off, rng.choice(LONGS + [rng.randrange(1 << 32)]))
    return call('18FF', (rng.choice(FLAGS), 0, ORACLE.RET_AT), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, offsets={'tick': tick_off}, tick=tick)


def case_194f(rng):
    ds = {}
    dsw(ds, 0xE0D4, rng.randrange(65536))
    dsw(ds, 0xE0D6, rng.randrange(65536))
    return call('194F', (word_pick(rng, [0, 1, 0xFF, 0x100, 0x101, 0x8000, 0x7F00, 0xFF00]),), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, script={'26B8:0094': [rng.randrange(65536)]})


def case_197c(rng):
    return call('197C', (word_pick(rng, WORDS + [0x4D3B, 0xB534, 0x0100, 0x3600]),), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000))


def case_1991(rng):
    ds = {}
    dsw(ds, 0xE0D4, rng.randrange(65536))
    dsw(ds, 0xE0D6, rng.randrange(65536))
    ds[0xE0DA] = rng.choice([0, 1, 2, 0xFF, rng.randrange(256)])
    ds[0xE0DB] = rng.randrange(1, 256)
    return call('1991', (), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, script={'26B8:0094': [rng.randrange(65536)]})


# ---- the wait: 19A6

def scaled_of(n, delay):
    return (n * 0x12 & 0xFFFF) * delay & 0xFFFF


def wait_script(rng, scaled, rich=True):
    """The answers of `0C58` (a key or a click): some 0 (maybe with the clock advanced), then maybe a non-zero low byte; the clock advances by amounts around the wait (so that it ends by the clock, by the key, or not at all)."""
    answers = []
    for _ in range(rng.choice([0, 0, 1, 2, 3, 5])):
        step = rng.choice([0, 1, 2, scaled, scaled + 1, scaled - 1 & 0xFFFF, 0x8000, 0xFFFF, 0x10000, rng.randrange(1 << 32), rng.randrange(40)])
        answers.append((rng.choice(LOW_ZERO), step) if rng.random() < .8 else rng.choice(LOW_ZERO))
    if rng.random() < .35:
        answers.append(rng.choice(LOW_SET) if rng.random() < .6 else (rng.choice(LOW_SET), rng.randrange(1 << 32)))
    return answers


def case_19a6(rng):
    tick_off = rng.choice(EVEN)
    n = word_pick(rng, [0, 1, 2, 0xA, 0xE38, 0xE39, 0x7FFF, 0x8000, 0xFFFF, 0x4000])
    delay = rng.choice([0, 1, 1, 2, 0x10, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds = {0xE0DA: delay, 0xE0DB: rng.randrange(1, 256)}
    tick = {}
    tick_words(tick, tick_off, rng.choice(LONGS + [rng.randrange(1 << 32)]))
    return call('19A6', (n,), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, script={'24BC:0C58': wait_script(rng, scaled_of(n, delay))}, offsets={'tick': tick_off}, tick=tick)


# ---- the screen: 19ED, 1A45, 1AB7, 1AD5, 1B08, 1B1C, 1B30

TEXT_ADDRESSES = [0xDE1A, 0xDE1B, 0xDE1C, 0xDE1D, 0xDE1E, 0xDE1F, 0xDE20, 0xDE21, 0xDE82, 0xDE83, 0xE0DC, 0xE0DD, 0xF872, 0xF873, 0xF874, 0xF875, 0xF876, 0xF877]


def case_19ed(rng):
    ds = {at: rng.randrange(1, 256) for at in TEXT_ADDRESSES}
    dsw(ds, 0xA528, rng.choice([0, 0xA000, 0xB800, 0xFFFF, 0x1234, rng.randrange(65536)]))
    return call('19ED', (), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, script={'26B8:00B2': [intr_script(rng)], '24BC:0D5F': [rng.randrange(65536)]})


def case_1a45(rng):
    script = {'26B8:00B2': [intr_script(rng) for _ in range(3)], '24BC:01C2': [rng.randrange(65536)], '24BC:1AD5': [rng.randrange(65536)]}
    return call('1A45', (), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), script=script)


def case_1ab7(rng):
    return call('1AB7', (), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), script={'26B8:00B2': [intr_script(rng)]})


def case_1ad5(rng):
    return call('1AD5', (word_pick(rng, WORDS), word_pick(rng, WORDS)), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), script={'26B8:00B2': [intr_script(rng)]})


def case_1b08(rng):
    return call('1B08', (word_pick(rng, WORDS),), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000))


def case_1b1c(rng):
    return call('1B1C', (word_pick(rng, WORDS),), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000))


def case_1b30(rng):
    ds = {}
    ds[0xE0DE] = rng.choice([0, 0, 1, 1, 2, 0x80, 0xFF, rng.randrange(256)])
    ds[0xE0DF] = rng.choice([0, 0, 1, rng.randrange(256)])
    dsw(ds, 0xE0DC, rng.choice([0, 0x50, 0xA0, 0x140, 0x8000, 0xFFFF, rng.randrange(65536)]))
    dsw(ds, 0xE0E0, rng.choice([0, 0x10, 0xFFFF, 0xFF00, 0x8000, rng.randrange(65536)]))
    dsw(ds, 0xE0E2, rng.choice([0xA000, 0xA0A0, 0, 0xFFFF, rng.randrange(65536)]))
    args = (word_pick(rng, [0, 1, 2, 0x19, 0x32, 0xC8, 0xC7, 0x1A, 0x100, 0x7FFF, 0x8000, 0xFFFF]), word_pick(rng, [0, 1, 2, 0x19, 0xC8, 0xC7, 0x32, 0x100, 0x7FFF, 0x8000, 0xFFFF]),
            word_pick(rng, [0, 1, 0xF, 0xFF, 0x100, 0x1FF, 0x8000, 0xFFFF]))
    return call('1B30', args, ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, script={'24BC:0222': [rng.randrange(65536)]})


CASES = {'18FF': case_18ff, '194F': case_194f, '197C': case_197c, '1991': case_1991, '19A6': case_19a6, '19ED': case_19ed, '1A45': case_1a45, '1AB7': case_1ab7, '1AD5': case_1ad5, '1B08': case_1b08, '1B1C': case_1b1c,
         '1B30': case_1b30}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


# ---- 18FF

def nh(claim, count=5, phase=7, clock=0x00020005, flags=0x0246, tick_off=0x40, seed=5, ax=0xBEEF, ds=None):
    """The handler: `DS:E0D8` = count, `DS:A4CC` = phase, the clock longword = clock (the pointer at tick_off)."""
    d = {}
    dsw(d, 0xE0D8, count)
    dsw(d, 0xA4CC, phase)
    d.update(ds or {})
    tick = {}
    tick_words(tick, tick_off, clock)
    nm(claim, '18FF', (flags, 0, ORACLE.RET_AT), ax=ax, junk=seed, ds=d, offsets={'tick': tick_off}, tick=tick)


nh('18FF: the delay word 5 is counted down (4), the phase 7 goes to 8 and the clock 0x00020005 is counted down (0x00020004); the registers and the flags are the interrupt\'s')
nh('18FF: ... the delay word 0 stays 0', count=0)
nh('18FF: ... the delay word 1 goes to 0', count=1)
nh('18FF: ... the delay word 0xFFFF goes to 0xFFFE (unsigned: it is not 0)', count=0xFFFF)
nh('18FF: ... the phase 0x40: it is set back to 1 and the clock is not touched', phase=0x40)
nh('18FF: ... the phase 0x3F goes to 0x40 and the clock is counted down', phase=0x3F)
nh('18FF: ... the phase 0x41 goes to 0x42 (only 0x40 is the end)', phase=0x41)
nh('18FF: ... the phase 0 goes to 1', phase=0)
nh('18FF: ... the phase 0xFFFF goes to 0', phase=0xFFFF)
nh('18FF: ... the clock 0 is not positive: it stays 0', clock=0)
nh('18FF: ... the clock 1 goes to 0', clock=1)
nh('18FF: ... the clock 0x00010000 goes to 0x0000FFFF (the borrow)', clock=0x10000)
nh('18FF: ... the clock 0x7FFFFFFF (the largest positive) goes to 0x7FFFFFFE', clock=0x7FFFFFFF)
nh('18FF: ... the clock 0x80000000 is negative: it stays', clock=0x80000000)
nh('18FF: ... the clock 0xFFFFFFFF is negative: it stays', clock=0xFFFFFFFF)
nh('18FF: ... the clock 0x00008000 (high word 0, low word above 0x7FFF) goes to 0x00007FFF', clock=0x8000)
nh('18FF: ... the clock 0x80000001 is negative (high word 0x8000): it stays', clock=0x80000001)
nh('18FF: ... the clock at the end of the segment (offset 0xFFFE: the high word is at offset 0)', clock=0x00030000, tick_off=0xFFFE)
nh('18FF: ... the flags word 0x0A97 comes back as the interrupt pushed it', flags=0x0A97)


# ---- 194F, 197C, 1991

def n4f(claim, flag, seed=5, ax=0xBEEF):
    nm(claim, '194F', (flag,), ax=ax, junk=seed, ds={0xE0D4: 0x34, 0xE0D5: 0x12, 0xE0D6: 0x78, 0xE0D7: 0x56}, script={'26B8:0094': [0x7777]})


n4f('194F: the flag 1: the timer vector (INT 0x1C) is set to 24BC:18F7 (`0094(0x1C, 0x24BC, 0x18F7)`), DI = 0x18F7', 1)
n4f('194F: ... the flag 0: the saved vector `DS:E0D6:E0D4` is put back (`0094(0x1C, 0x5678, 0x1234)`)', 0)
n4f('194F: ... the flag 0x100 has the low byte 0: put back', 0x100)
n4f('194F: ... the flag 0x0101 has the low byte 1: set', 0x101)
n4f('194F: ... the flag 0xFF: set', 0xFF)
nm('197C: the word 0x4D3B: port 0x43 := 0x36, port 0x40 := 0x3B then 0x4D (low byte first); AL = 0x4D', '197C', (0x4D3B,), junk=3)
nm('197C: ... the word 0xFFFF (the slowest rate)', '197C', (0xFFFF,), junk=4)
nm('197C: ... the word 0x0100: 0 then 1', '197C', (0x0100,), junk=5, ax=0x1234)
nm('1991: the timer is reset: `197C(0xFFFF)` (ports 0x43 := 0x36, 0x40 := 0xFF twice), `194F(0)` (`0094(0x1C, DS:E0D6, DS:E0D4)`) and `DS:E0DA` := 1', '1991', (), junk=3, ds={0xE0D4: 0x34, 0xE0D5: 0x12, 0xE0D6: 0x78, 0xE0D7: 0x56, 0xE0DA: 9}, script={'26B8:0094': [0x7777]})
nm('1991: ... `DS:E0DA` was 0 and becomes 1 (the byte after it is not touched)', '1991', (), junk=4, ds={0xE0DA: 0, 0xE0DB: 0x66}, script={'26B8:0094': [0x7778]})


# ---- 19A6

def nw(claim, n=1, delay=1, clock=100, answers=(), tick_off=0x40, seed=5, ax=0xBEEF):
    tick = {}
    tick_words(tick, tick_off, clock)
    nm(claim, '19A6', (n,), ax=ax, junk=seed, ds={0xE0DA: delay}, script={'24BC:0C58': list(answers)}, offsets={'tick': tick_off}, tick=tick)


nw('19A6: the wait of 1 * 18 * 1 = 18 ticks from the clock 100 (target 118): `0C58` answers 0 and the clock moves to 118 (not above: goes on), then to 119 (above): it returns', answers=[(0, 18), (0, 1)])
nw('19A6: ... a non-zero AL of `0C58` ends the wait at once (the answer is left in AX, DX holds the target\'s high word)', answers=[0x1201])
nw('19A6: ... AL = 0 with AH set (0x0100) is not a key: the loop goes on', answers=[0x0100, 0x0001])
nw('19A6: ... the key after two rounds', answers=[(0, 3), (0, 3), 0x55FF])
nw('19A6: ... the clock equal to the target (118) is not above it: the loop goes on (the answers hold one more tick)', answers=[(0, 18), (0, 1)], seed=6)
nw('19A6: ... the clock already above the target (the wait of 0): the first test after one answer 0 ends it', n=0, clock=100, answers=[(0, 1)])
nw('19A6: ... the wait of 0 with the clock not moving: the answers end and the loop never ends (not run to infinity)', n=0, answers=[0])
nw('19A6: ... the wait needs more answers than the script holds: it never ends', answers=[(0, 5)])
nw('19A6: ... the delay byte 3 scales the wait (3 * 18 * 2 = 108 ticks for n = 2)', n=2, delay=3, clock=1000, answers=[(0, 108), (0, 1)])
nw('19A6: ... the delay byte 0: the target is the clock', n=5, delay=0, clock=1000, answers=[0, (0, 1)])
nw('19A6: ... n * 18 is cut to a word before it is scaled (n = 0xE39: 0x10002 -> 2; delay 1: 2 ticks)', n=0xE39, delay=1, clock=0x50, answers=[(0, 2), (0, 1)])
nw('19A6: ... and cut to a word again after the scale (n = 0xFFFF: 0xFFEE, delay 0xFF: 0xFEFF12 -> 0xFF12 ticks)', n=0xFFFF, delay=0xFF, clock=0x10, answers=[(0, 0xFF12), (0, 1)])
nw('19A6: ... the clock near the end of the low word: the target\'s carry goes into the high word (0xFFF0 + 18 = 0x1 0002)', clock=0xFFF0, answers=[(0, 18), (0, 1)])
nw('19A6: ... the target 0x7FFFFFF0 + 18 = 0x80000002 is negative as a signed number: the clock 0x7FFFFFF0 is above it at the first test', clock=0x7FFFFFF0, answers=[0])
nw('19A6: ... the clock longword at the end of the segment (offset 0xFFFE)', clock=0x00030000, tick_off=0xFFFE, answers=[(0, 18), (0, 1)])
nw('19A6: ... the target wraps (the clock 0xFFFFFFF0 + 18 = 0x00000002 in 32 bits): the negative clock is below it and the answers end: it never ends', clock=0xFFFFFFF0, answers=[(0, 5)])


# ---- 19ED, 1A45, 1AB7, 1AD5

def screen(rng_seed=3):
    rng = random.Random(rng_seed)
    ds = {at: rng.randrange(1, 256) for at in TEXT_ADDRESSES}
    return ds


def n19(claim, video=0xB800, seed=5, ax=0xBEEF, answer=(0x0300, 0x0102, 0x0304, 0x0506, 0x0A46)):
    ds = screen()
    dsw(ds, 0xA528, video)
    nm(claim, '19ED', (), ax=ax, junk=seed, ds=ds, script={'26B8:00B2': [answer], '24BC:0D5F': [0x4242]})


n19('19ED: INT 10h with AX = 3 (text mode), the video segment `DS:A528` (0xB800) is stored as `DS:DE1C` and `DE20` (0 as `DE1A` and `DE1E`), the cursor is moved by `0D5F(0x1A, 1)`, the geometry words are set')
n19('19ED: ... the video segment 0 and 0xFFFF', video=0xFFFF)
n19('19ED: ... the interrupt answers a plain AX (no record written)', answer=0x1111)
nm('19ED: ... the data segment all zero before the call: the 18 bytes it writes are the only ones', '19ED', (), junk=6, blank=True, ds={0xA528: 0x00, 0xA529: 0xB8}, script={'26B8:00B2': [(1, 2, 3, 4, 5)], '24BC:0D5F': [7]})
nm('1A45: three INT 10h calls (AX = 0x1002 with DX = 0xA4CE and ES = DS; AX = 0x1201 with BL = 0x31; AX = 0x1013 with BX = 1), then `01C2(DS:A47C, DS:F575, 0x30)` and `1AD5(DS:F575)`', '1A45', (), junk=3,
   script={'26B8:00B2': [(0x1111, 0x2222, 0x3333, 0x4444, 0x5555), (0x6666, 0x7777, 0x8888, 0x9999, 0xAAAA), (0xBBBB, 0xCCCC, 0xDDDD, 0xEEEE, 0xFFFF)], '24BC:01C2': [0x1357], '24BC:1AD5': [0x2468]})
nm('1A45: ... the interrupt writes nothing: the later calls read the bytes the routine left in the record', '1A45', (), junk=4, script={'26B8:00B2': [7, 8, 9], '24BC:01C2': [1], '24BC:1AD5': [2]})
nm('1AB7: INT 10h with AX = 0x1200 and BL = 0x31', '1AB7', (), junk=3, script={'26B8:00B2': [(0x1200, 0x0031, 3, 4, 5)]})
nm('1AB7: ... the interrupt answers a plain AX', '1AB7', (), junk=4, script={'26B8:00B2': [0x3333]})
nm('1AD5: INT 10h with AX = 0x1012, BX = 0, CX = 0x10 (16 colour registers), ES:DX = the far pointer (0x2864:0xF578); ES takes the segment', '1AD5', (0x2864, 0xF578), junk=3, script={'26B8:00B2': [(0x1012, 0, 0x10, 0xF578, 0x246)]})
nm('1AD5: ... another pointer (0xA000:0xFFFF): the offset word is the last pushed', '1AD5', (0xA000, 0xFFFF), junk=4, script={'26B8:00B2': [0x4444]})


# ---- 1B08, 1B1C, 1B30

nm('1B08: port 0x3CE := 0 (set/reset), port 0x3CF := the low byte of the word (0x12), AL = 0x12, DX = 0x3CF', '1B08', (0x1234,), junk=3, ax=0xAA55)
nm('1B08: ... the word 0xFF00: the value 0', '1B08', (0xFF00,), junk=4)
nm('1B1C: port 0x3CE := 8 (bit mask), port 0x3CF := the low byte of the word (0x34)', '1B1C', (0x1234,), junk=3, ax=0xAA55)
nm('1B1C: ... the word 0xFFFF: the value 0xFF', '1B1C', (0xFFFF,), junk=4)


def n30(claim, args, linear=1, width=0x50, buf=(0x0010, 0xA000), seed=5, ax=0xBEEF, answer=0x4321):
    d = {0xE0DE: linear, 0xE0DF: 0x77}
    dsw(d, 0xE0DC, width)
    dsw(d, 0xE0E0, buf[0])
    dsw(d, 0xE0E2, buf[1])
    nm(claim, '1B30', args, ax=ax, junk=seed, ds=d, script={'24BC:0222': [answer]})


n30('1B30: a linear screen (`DS:E0DE` = 1): rows 0x19 from the row 0 (0 * 320 + the buffer 0xA000:0x0010): `0222(0xA000, 0x0010, 0x19 * 320 = 0x1F40, 0)`', (0, 0x19, 0))
n30('1B30: ... from the row 2, 3 rows, the fill 0xFF', (2, 3, 0xFF))
n30('1B30: ... the mode byte 0 is a planar screen: the fill word 0 goes to `0222` whatever the caller\'s fill is (0xFF)', (2, 3, 0xFF), linear=0)
n30('1B30: ... planar: ports 0x3CE := 8, 0x3CF := 0xFF, 0x3CE := 0, 0x3CF := the fill\'s low byte (0x12); the bytes from row * width (2 * 0x50) for 3 rows of 0x50, the fill word 0', (2, 3, 0x1234), linear=0)
n30('1B30: ... planar with the width 0x8000: the products pass 16 bits (DX takes the high word)', (3, 5, 1), linear=0, width=0x8000)
n30('1B30: ... linear: the products are cut to a word (0xC8 rows * 320 = 0xFA00; 0x100 rows * 320 = 0x14000 -> 0x4000)', (0x100, 0x100, 0x55), linear=1)
n30('1B30: ... the buffer offset wraps (0xFFF0 + 320)', (1, 1, 0), linear=1, buf=(0xFFF0, 0xB800))
n30('1B30: ... a linear screen with the mode byte 2 (any non-zero byte): the same as 1', (0, 2, 3), linear=2)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    # 18FF: the delay word, the phase and the clock
    for count, phase in itertools.product((0, 1, 2, 0x8000, 0xFFFF), (0, 1, 0x3F, 0x40, 0x41, 0xFFFF)):
        ds = {}
        dsw(ds, 0xE0D8, count)
        dsw(ds, 0xA4CC, phase)
        tick = {}
        tick_words(tick, 0x40, 0x00010002)
        cases.append(call('18FF', (FLAGS[count & 3], 0, ORACLE.RET_AT), junk=phase & 0xFF, ds=ds, tick=tick))
    for clock, tick_off in itertools.product(LONGS, (0x40, 0xFFFC, 0xFFFE, 0)):
        ds = {}
        dsw(ds, 0xE0D8, 3)
        dsw(ds, 0xA4CC, 9)
        tick = {}
        tick_words(tick, tick_off, clock)
        cases.append(call('18FF', (FLAGS[clock & 7], 0, ORACLE.RET_AT), junk=tick_off & 0xFF, ax=clock & 0xFFFF, ds=ds, offsets={'tick': tick_off}, tick=tick))
    # 194F: the flag word against its low byte
    for flag, ax in itertools.product((0, 1, 2, 0xFF, 0x100, 0x101, 0x1FF, 0x7F00, 0x8000, 0x8001, 0xFFFF), (0xBEEF, 0)):
        s = random.Random(flag + ax)
        ds = {}
        dsw(ds, 0xE0D4, s.randrange(65536))
        dsw(ds, 0xE0D6, s.randrange(65536))
        cases.append(call('194F', (flag,), junk=flag & 0xFF, ax=ax, ds=ds, script={'26B8:0094': [s.randrange(65536)]}))
    # 197C: the low and the high byte
    for lo, hi in itertools.product((0, 1, 0x36, 0x3B, 0x7F, 0x80, 0xFF), (0, 1, 0x4D, 0x7F, 0x80, 0xFF)):
        cases.append(call('197C', (hi << 8 | lo,), junk=lo, ax=hi << 8 | lo ^ 0xFFFF))
    # 1991: the delay byte
    for delay, ax in itertools.product((0, 1, 2, 0x80, 0xFF), (0xBEEF, 0xFF00)):
        s = random.Random(delay + ax)
        ds = {0xE0DA: delay, 0xE0DB: 0x66}
        dsw(ds, 0xE0D4, s.randrange(65536))
        dsw(ds, 0xE0D6, s.randrange(65536))
        cases.append(call('1991', (), junk=delay, ax=ax, ds=ds, script={'26B8:0094': [s.randrange(65536)]}))
    # 19A6: the count, the delay and the clock against the target
    clocks = [0, 0xFFFF, 0x10000, 0x7FFFFFF0, 0x80000000, 0xFFFFFFF0, 0xFFFFFFFF, 0x1234]
    for n, delay, clock in itertools.product((0, 1, 2, 0xE38, 0xE39, 0x7FFF, 0x8000, 0xFFFF), (0, 1, 2, 0xFF), clocks):
        scaled = scaled_of(n, delay)
        e = (n + delay + clock) % 3 - 1
        tick = {}
        tick_words(tick, 0x40, clock)
        cases.append(call('19A6', (n,), junk=delay, ds={0xE0DA: delay}, script={'24BC:0C58': [(0, scaled + e & 0xFFFFFFFF), (0, 1)]}, tick=tick))
    for answer, tick_off in itertools.product((0, 1, 0xFF, 0x100, 0x1200, 0x8000, 0xFF00), (0x40, 0xFFFE)):
        tick = {}
        tick_words(tick, tick_off, 0x00020001)
        cases.append(call('19A6', (2,), junk=answer & 0xFF, ds={0xE0DA: 1}, script={'24BC:0C58': [(0, 1), answer, 0]}, offsets={'tick': tick_off}, tick=tick))
    # 19ED: the video segment, the answer of the interrupt
    for video, answer in itertools.product((0, 1, 0xA000, 0xB800, 0xFFFF), (0, 0x1234, (1, 2, 3, 4, 5))):
        ds = screen(video)
        dsw(ds, 0xA528, video)
        cases.append(call('19ED', (), junk=video & 0xFF, ds=ds, script={'26B8:00B2': [answer], '24BC:0D5F': [video]}))
    # 1A45: each of the three interrupts answers a record or a plain AX
    for kinds in itertools.product((0, 1), repeat=3):
        s = random.Random(sum(k << i for i, k in enumerate(kinds)))
        answers = [intr_answer(s) if k else s.randrange(65536) for k in kinds]
        cases.append(call('1A45', (), junk=sum(kinds), script={'26B8:00B2': answers, '24BC:01C2': [s.randrange(65536)], '24BC:1AD5': [s.randrange(65536)]}))
    # 1AB7
    for kind in range(4):
        s = random.Random(kind)
        cases.append(call('1AB7', (), junk=kind, script={'26B8:00B2': [intr_answer(s) if kind & 1 else s.randrange(65536)]}))
    # 1AD5: the pointer
    for seg, off in itertools.product((0, 1, 0x2864, 0xA000, 0xFFFF), (0, 1, 0xF575, 0xFFFE, 0x8000)):
        s = random.Random(seg ^ off)
        cases.append(call('1AD5', (seg, off), junk=off & 0xFF, ax=seg, script={'26B8:00B2': [intr_script(s)]}))
    # 1B08, 1B1C: the low and the high byte
    for name in ('1B08', '1B1C'):
        for lo, hi in itertools.product((0, 1, 0x7F, 0x80, 0xFF, 0x55), (0, 0xFF, 0x12)):
            cases.append(call(name, (hi << 8 | lo,), junk=lo, ax=hi << 8 | lo ^ 0xFFFF))
    # 1B30: the mode byte, the rows, the width
    for mode, row, rows, width in itertools.product((0, 1, 2, 0xFF), (0, 1, 0x19, 0x100, 0x8000, 0xFFFF), (0, 1, 0xC8, 0x100, 0xFFFF), (0x50, 0x8000)):
        s = random.Random(mode * 7 + row + rows + width)
        ds = {0xE0DE: mode, 0xE0DF: s.randrange(1, 256)}
        dsw(ds, 0xE0DC, width)
        dsw(ds, 0xE0E0, s.choice([0, 0x10, 0xFFF0, 0x8000, 0x1234]))
        dsw(ds, 0xE0E2, s.choice([0xA000, 0xB800, 0xFFFF]))
        cases.append(call('1B30', (row, rows, s.choice([0, 0xF, 0xFF, 0x1234, 0xFFFF])), junk=mode, ds=ds, ax=s.randrange(65536), script={'24BC:0222': [s.randrange(65536)]}))
    for width in (0, 1, 0x140, 0xFFFF, 0x100):
        for row, rows in itertools.product((0, 3, 0xFFFF), (0, 3, 0x1000)):
            s = random.Random(width + row + rows)
            ds = {0xE0DE: 0, 0xE0DF: 5}
            dsw(ds, 0xE0DC, width)
            dsw(ds, 0xE0E0, s.randrange(65536))
            dsw(ds, 0xE0E2, s.randrange(65536))
            cases.append(call('1B30', (row, rows, s.randrange(65536)), junk=width & 0xFF, ds=ds, script={'24BC:0222': [s.randrange(65536)]}))
    for name in ('18FF', '19A6', '1B30'):
        for _ in range(40):
            cases.append(CASES[name](rng))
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
    saves = [int(ENTRY_SAVES[1], 16) + k for k in range(len(ENTRY_SAVES[2]))] if name == '18FF' else []          # the handler's entry: eight one-byte pushes before the routine's own first instruction
    return saves + [int(address, 16) for _, address, _ in CITED if lo <= int(address, 16) <= hi]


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
    return {'task': 'T504', 'what': 'the registers at the return ([AX, BX, CX, DX, SI, DI, ES, DS, BP], and the flags for the handler; null for a routine that does not return in the instructions it may take), the calls to the stubbed callees (names and '
                                    'the words read, in order) and the port writes (OUT, port, value) and the bytes written (data segment, regions, the routine\'s frame) by 24BC:18FF, 194F, 197C, 1991, 19A6, 19ED, 1A45, 1AB7, 1AD5, 1B08, 1B1C '
                                    'and 1B30 run as machine code from the listing bytes',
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
    print(f'T504 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
