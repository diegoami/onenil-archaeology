#!/usr/bin/env python3
"""T508: seven routines of the library segment `24BC` read as machine code: `1C96` and `1CEC` (the string draw of the linear screen and the one that chooses the screen), `1D87` (the video refresh switch), `1DDA` (the processor and video
test), `1E4F` (the shut-down screen), `1E8A` (the exit procedure) and `1EEE` (the library's initialisation): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee a stub with
scripted answers).

    python3 runs/T508/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees, the instructions of the two callees whose effect a stub reproduces), the rule
                                             against the machine code on the named calls, on seeded random states and on the boundary calls (the registers, the calls, the data segment, the regions, the stack), the
                                             instructions the cases execute and the record
    python3 runs/T508/check.py --record      write lib7-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't508_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, READ, CALLEES, PREFIX = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.READ, PINS_MODULE.CALLEES, PINS_MODULE.PREFIX
RECORD = HERE / 'lib7-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = {'1C96': [(1, 150), (2, 150)], '1CEC': [(1, 150), (2, 150), (3, 100)], '1D87': [(1, 60)], '1DDA': [(1, 120)], '1E4F': [(1, 60)], '1E8A': [(1, 80)], '1EEE': [(1, 100)]}       # {routine: [(seed, calls)]}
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


def listing_problems(pins=None, cited=None, callees=None, prefix=None, read=read_listing, reads=None):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed, a stubbed callee whose return is not what the stub pops (less what its own instructions push), an instruction of the two callees whose effect a stub reproduces (`READ`) that changed."""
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
    for name, seg, address, text in (READ if reads is None else reads):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {seg}:{address}: {found} is not {text!r}')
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
    """The frame pointer of the routine at its entry (the call pushes the return address, 4 bytes for a far routine and 2 for a near one, and `enter` or `push bp` the old bp)."""
    kind = ORACLE.ENTRIES[name][2]
    return START - 2 * ORACLE.ENTRIES[name][3] - {'far': 6, 'near': 4}[kind]


def call(name, args=(), ds=None, ss=None, ax=0xBEEF, script=None, offsets=None, junk=0, blank=False, steps=None, cx=None, cpu='386', vga=True, **regions):
    """A call: `ds` {address: byte} (whole addresses), `ss` {address: byte} (stack segment addresses; the arguments are pushed after them), regions by name {index: byte}, `offsets` {pointer: the offset its far
    pointer holds}, `ax` and `cx` the values of AX and CX at the entry (CX: the library's initial value when None), `cpu` and `vga` the processor and the video memory of `1DDA`, `junk` the seed of the stack's junk, `blank` the data segment all zero before `ds` (the tables then hold nothing but what the call sets), `steps` the
    instructions the run may take (the routine's default)."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'ax': ax, 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {}), 'blank': blank, 'steps': steps, 'cx': ORACLE.INIT['cx'] if cx is None else cx, 'cpu': cpu, 'vga': vga}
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
    regs = {'AX': spec['ax'], 'BX': ORACLE.INIT['bx'], 'CX': spec['cx'], 'DX': ORACLE.INIT['dx'], 'SI': ORACLE.INIT['si'], 'DI': ORACLE.INIT['di'], 'ES': ORACLE.INIT['es'], 'BP': ORACLE.INIT['bp'],
            'DS': DS_SEG}
    return {'ds': bytes(ORACLE.with_pointers(ds, regions, spec['offsets'])), 'regions': regions, 'ss': bytes(ss), 'regs': regs, 'cpu': spec['cpu'], 'vga': spec['vga']}      # the harness writes the far pointers last


def live(name, args):
    """The stack bytes that are compared: from the bottom of the routine's frame up to the saved bp, and from the arguments up (the callees' calls write below the frame: their return addresses and the words they
    are pushed)."""
    bp = bp_of(name)
    kind = ORACLE.ENTRIES[name][2]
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


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [AX, BX, CX, DX, SI, DI, ES, DS, BP]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'], spec['offsets'], st['regs']['AX'], spec['steps'], st['cpu'], st['vga'], st['regs']['CX'])
    if 'error' in got:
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


# ---------------------------------------------------------------- the generators

WORDS = [0, 1, 2, 0x7F, 0x80, 0xFF, 0x100, 0x1234, 0x7FFF, 0x8000, 0xFF01, 0xFFFF]
LENGTHS = [0, 1, 2, 3, 0x20, 0x4F, 0x50, 0x51, 0x52, 0x80, 0xFF]          # the length byte of a string (the routines cut it to 0x50)
POINTER_WORDS = [0, 0, 1, 0x100, 0x8000, 0xFF00, 0x1234, 0xA000]
AX_CHOICES = [0xBEEF, 0, 0xFFFF, 0x1234, 0x00FF, 0xFF00]
CX_CHOICES = [0xBABE, 0, 1, 0xFFFF, 0x1234, 0x00FF, 0xFF00, 0x8001, 0x0101]


def put(table, at, value):
    table[at & 0xFFFF] = value & 0xFF


def dsw(ds, at, value):
    ds[at] = value & 0xFF
    ds[at + 1] = value >> 8 & 0xFF


def word_pick(rng, values):
    return rng.choice(values + [rng.randrange(65536)])


def intr_answer(rng, ax=None, bx=None, cx=None, dx=None, flags=None):
    """The answer of the interrupt stub: (AX, BX, CX, DX, flags) written into the record; the flags (and so AX) are left out once in nine."""
    return (word_pick(rng, WORDS) if ax is None else ax, word_pick(rng, WORDS) if bx is None else bx, word_pick(rng, WORDS) if cx is None else cx, word_pick(rng, WORDS) if dx is None else dx,
            word_pick(rng, WORDS) if flags is None and rng.random() > .12 else flags)


def intr_script(rng):
    """One answer of the interrupt stub: a record (nine in ten) or a plain AX."""
    return intr_answer(rng) if rng.random() < .85 else rng.randrange(65536)


def answers(rng, *names):
    """One plain AX answer for each stub named."""
    return {name: [rng.randrange(65536)] for name in names}


def string_arg(rng, length=None, where=None):
    """A string for a routine that copies one: (segment, offset, where it lies, {offset: byte}): the length byte, then 0x61 nonzero bytes (so that a copy of more than the cut length shows); in the region `str` (offsets that wrap
    at the end of the segment among them), in the data segment or in the stack segment."""
    where = where or rng.choice(['str', 'str', 'str', 'ds', 'ss'])
    n = rng.choice(LENGTHS + [rng.randrange(256)]) if length is None else length
    off = {'str': rng.choice([0, 1, 0x100, 0x1234, 0x8000, 0xFF9C, 0xFFB0, 0xFFF0, 0xFFFE, 0xFFFF]), 'ds': rng.choice([0x2000, 0x3FF0, 0x6000, 0x9000]), 'ss': rng.choice([0x2000, 0x4000, 0xC000])}[where]
    cells = {(off + k) & 0xFFFF: rng.randrange(1, 256) for k in range(1, 0x62)}
    cells[off] = n
    return {'str': 0x5000, 'ds': DS_SEG, 'ss': ORACLE.SS_SEG}[where], off, where, cells


def put_string(where, cells, ds):
    """The keyword arguments of `call` that hold a string made by `string_arg` (the data segment's bytes go into `ds`)."""
    if where == 'ds':
        ds.update(cells)
        return {}
    return {'ss': cells} if where == 'ss' else {'str': cells}


# ---- the string draws: 1C96, 1CEC

def case_1c96(rng, length=None, where=None):
    seg, off, where, cells = string_arg(rng, length, where)
    ds = {}
    dsw(ds, 0xE0EE, rng.choice(POINTER_WORDS + [rng.randrange(65536)]))
    dsw(ds, 0xE0F0, rng.choice(POINTER_WORDS + [rng.randrange(65536)]))
    dsw(ds, 0xE0E0, word_pick(rng, [0, 0x10, 0xFFFF, 0xFF00]))
    dsw(ds, 0xE0E2, word_pick(rng, [0xA000, 0, 0xFFFF]))
    args = (seg, off, word_pick(rng, WORDS), word_pick(rng, WORDS), word_pick(rng, [0, 1, 0xC7, 0xC8, 0x199, 0x7FFF, 0x8000, 0xFFFF]), word_pick(rng, [0, 8, 0x13F, 0x140, 0x8000, 0xFFFF]), word_pick(rng, [0, 8, 0x280, 0x8000]))
    kw = put_string(where, cells, ds)
    return call('1C96', args, ax=rng.choice(AX_CHOICES), cx=rng.choice(CX_CHOICES), junk=rng.randrange(1000), ds=ds, script={'24BC:1BE8': [rng.randrange(65536)]}, **kw)


def case_1cec(rng, length=None, where=None):
    seg, off, where, cells = string_arg(rng, length, where)
    ds = {}
    ds[0xE0DE] = rng.choice([0, 0, 1, 1, 2, 0x80, 0xFF, rng.randrange(256)])
    ds[0xE0DF] = rng.randrange(1, 256)
    for at in (0xE0EA, 0xE0EC):
        dsw(ds, at, rng.choice(POINTER_WORDS + [rng.randrange(65536)]))
    dsw(ds, 0xE0DC, rng.choice([0, 0x50, 0xA0, 0x140, 0x8000, 0xFFFF, rng.randrange(65536)]))
    ds[0xE0E8] = rng.choice([0, 8, 0x10, 0xFF, rng.randrange(256)])
    dsw(ds, 0xE0E0, word_pick(rng, [0, 0x10, 0xFFFF, 0xFF00]))
    dsw(ds, 0xE0E2, word_pick(rng, [0xA000, 0, 0xFFFF]))
    args = (seg, off, word_pick(rng, WORDS), word_pick(rng, WORDS), word_pick(rng, [0, 1, 0x18, 0x32, 0xC7, 0x7FFF, 0x8000, 0xFFFF]), word_pick(rng, [0, 1, 0x4F, 0x50, 0x8000, 0xFFFF]))
    script = {'24BC:1C96': [rng.randrange(65536)], '24BC:1B83': [rng.randrange(65536) for _ in range(2)], '24BC:1B97': [rng.randrange(65536)]}
    kw = put_string(where, cells, ds)
    return call('1CEC', args, ax=rng.choice(AX_CHOICES), cx=rng.choice(CX_CHOICES), junk=rng.randrange(1000), ds=ds, script=script, **kw)


# ---- the video refresh switch, the processor and video test, the shut-down screen, the exit procedure, the initialisation

def case_1d87(rng):
    return call('1D87', (word_pick(rng, [0, 1, 0xFF, 0x100, 0x101, 0x8000]),), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), script={'26B8:00B2': [intr_script(rng)]})


def case_1dda(rng):
    off = rng.choice([0, 0xFF, 0x100, 0x101, 0x1234, 0x8000, 0xFFFF])
    cell = {off - 0x100 & 0xFFFF: rng.choice([0, 0x7A, 0x85, rng.randrange(256)])}
    script = {'24BC:06BE': [rng.randrange(65536) for _ in range(2)], '24BC:1D87': [rng.randrange(65536) for _ in range(2)], '26B8:00B2': [intr_script(rng)], '24BC:19ED': [rng.randrange(65536) for _ in range(2)]}
    return call('1DDA', (), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), script=script, offsets={'screen': off}, cpu=rng.choice(['386', '386', '386', '286', '8086']), vga=rng.random() < .7, screen=cell)


def case_1e4f(rng):
    ds = {0xDE30: rng.choice([0, 0, 1, 0x50, 0xFF, rng.randrange(256)]), 0xDE31: rng.randrange(1, 256)}
    return call('1E4F', (), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, script=answers(rng, '24BC:1AB7', '24BC:19ED', '24BC:036D', '24BC:0D5F', '26C9:0878', '26C9:07E5'))


def case_1e8a(rng):
    ds = {0xA44A: rng.choice([0, 0, 1, 2, 0xFF, rng.randrange(256)]), 0xA44B: rng.randrange(1, 256)}
    for at in (0xDEFA, 0xDEFC, 0xF920, 0xF922, 0xA50C, 0xA50E):
        dsw(ds, at, rng.randrange(65536))
    script = {'26C9:0C44': [(rng.randrange(2),)], **answers(rng, '24BC:1991', '26B8:0094', '26C9:08A4', '24BC:1E4F')}
    return call('1E8A', (), ax=rng.choice(AX_CHOICES), junk=rng.randrange(1000), ds=ds, script=script)


INIT_WORDS = (0xA524, 0xA522, 0xA50C, 0xA50E, 0xDE26, 0xDE28, 0xE0DC, 0xDE84, 0xDE86, 0xE0E0, 0xE0E2, 0xE0EA, 0xE0EC, 0xE0EE, 0xE0F0, 0xF920, 0xF922, 0xA51C, 0xA51E)          # the words `1EEE` reads or writes


def case_1eee(rng):
    ds = {}
    for at in INIT_WORDS:
        dsw(ds, at, rng.choice([0, rng.randrange(1, 65536), rng.randrange(1, 65536)]))
    ds[0xE0DA], ds[0xE0DB] = rng.choice([0, 1, 2, rng.randrange(1, 256)]), rng.randrange(1, 256)
    script = {'26C9:181A': [(rng.randrange(65536), rng.randrange(65536)) if rng.random() < .8 else rng.randrange(65536)], '26C9:0B6D': [rng.randrange(65536) for _ in range(3)], **answers(rng, '24BC:1485', '24BC:141F', '26C9:0A12', '24BC:1DDA', '24BC:092B', '24BC:0CA0', '24BC:1A45')}
    return call('1EEE', (), ax=rng.choice(AX_CHOICES), cx=rng.choice(CX_CHOICES), junk=rng.randrange(1000), ds=ds, script=script)


CASES = {'1C96': case_1c96, '1CEC': case_1cec, '1D87': case_1d87, '1DDA': case_1dda, '1E4F': case_1e4f, '1E8A': case_1e8a, '1EEE': case_1eee}


def random_case(rng, name):
    return CASES[name](rng)


def random_cases():
    cases = []
    for name in NAMES:
        for seed, count in FUZZ[name]:
            rng = random.Random(seed * 1000 + sum(map(ord, name)))
            cases += [random_case(rng, name) for _ in range(count)]
    return cases


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def pstr(off, text):
    """The bytes of a Pascal string (the length byte, the characters) at the offset `off` ({offset: byte}, offsets wrap at 16 bits)."""
    return {off & 0xFFFF: len(text), **{off + 1 + k & 0xFFFF: ord(c) for k, c in enumerate(text)}}


def raw(off, length, fill=0x41):
    """A string whose length byte is `length` (any byte) and whose 0x61 following bytes are `fill`, `fill` + 1 ... ."""
    return {off & 0xFFFF: length, **{off + 1 + k & 0xFFFF: fill + k & 0xFF for k in range(0x61)}}


# ---- 1C96: the string draw of the linear screen

def n96(claim, text='HI', off=0x10, a=0x0F, b=0x01, y=2, x=8, w=16, font=(0x0340, 0x0B00), screen=(0x0010, 0xA000), where='str', cx=None, seed=5, answer=0x4321, cells=None):
    ds = {}
    dsw(ds, 0xE0EE, font[0])
    dsw(ds, 0xE0F0, font[1])
    dsw(ds, 0xE0E0, screen[0])
    dsw(ds, 0xE0E2, screen[1])
    cells = pstr(off, text) if cells is None else cells
    seg = {'str': 0x5000, 'ds': DS_SEG, 'ss': ORACLE.SS_SEG}[where]
    kw = put_string(where, cells, ds)
    nm(claim, '1C96', (seg, off, a, b, y, x, w), ax=0xBEEF, cx=cx, junk=seed, ds=ds, script={'24BC:1BE8': [answer]}, **kw)


n96('1C96: the string "HI" at 5000:0010 with the font pointer DS:E0EE:E0F0 = 0B00:0340 (not nil): the string is copied into the frame (`ss:bp-0x52`) and `1BE8(0B00, 0340, ss, frame, 0x0B0F, 0x0B01, 16, 0xA000, 0x10 + 2 * 320 + 8)` is called: the two bytes are pushed with the high byte of AX (0x0B: the high byte of the or of the pointer\'s words)')
n96('1C96: ... both words of the pointer 0: nothing is called (AX = 0, the frame holds the copy)', font=(0, 0))
n96('1C96: ... only the first word 0 (offset 0): the pointer is not nil', font=(0, 0x0B00))
n96('1C96: ... only the second word 0 (segment 0): the pointer is not nil, the high byte of AX is 0x03', font=(0x0340, 0))
n96('1C96: ... the empty string: the length 0 is copied (nothing else; SI is the offset + 1, DI the frame + 1)', text='', font=(0, 0))
n96('1C96: ... a string of 0x50 characters is copied whole', cells=raw(0x10, 0x50))
n96('1C96: ... a string of length 0x51 is cut to 0x50 (the frame holds 0x50 and the 0x50 characters; SI is after them)', cells=raw(0x10, 0x51))
n96('1C96: ... the length 0x4F is not cut', cells=raw(0x10, 0x4F))
n96('1C96: ... the length byte 0xFF is cut to 0x50', cells=raw(0x10, 0xFF), font=(0, 0))
n96('1C96: ... the string at the end of the segment (offset 0xFFFC) goes on at offset 0 (the offsets wrap at 16 bits)', text='WRAP!', off=0xFFFC)
n96('1C96: ... the string in the data segment (the pointer holds the data segment\'s paragraph)', text='DATA', off=0x3000, where='ds')
n96('1C96: ... the string in the stack segment', text='STACK', off=0x3000, where='ss')
n96('1C96: ... the position y * 320 + x is cut to 16 bits (y = 0x200: 0x28000 -> 0x8000) and added to the offset of `DS:E0E0` (0xFFF0: the sum wraps)', y=0x200, x=0x10, screen=(0xFFF0, 0xB800))
n96('1C96: ... a negative y (0xFFFF) is the signed product: -320 + x', y=0xFFFF, x=0x20)
n96('1C96: ... the bytes a and b are the low bytes of their words (0x1234, 0xABCD)', a=0x1234, b=0xABCD)
n96('1C96: ... the entry\'s CX (0x0101) does not reach the return: CX = 0 and AX = 0 whatever it was', font=(0, 0), cx=0x0101)


# ---- 1CEC: the string draw that chooses the screen

def n_c(claim, text='ABC', off=0x20, a=0x0F, b=0x01, row=24, col=5, mode=1, font=(0x0340, 0x0B00), width=0x50, height=8, screen=(0x0010, 0xA000), cx=None, seed=5, where='str', cells=None, answers_=None):
    ds = {0xE0DE: mode, 0xE0E8: height}
    dsw(ds, 0xE0EA, font[0])
    dsw(ds, 0xE0EC, font[1])
    dsw(ds, 0xE0DC, width)
    dsw(ds, 0xE0E0, screen[0])
    dsw(ds, 0xE0E2, screen[1])
    cells = pstr(off, text) if cells is None else cells
    seg = {'str': 0x5000, 'ds': DS_SEG, 'ss': ORACLE.SS_SEG}[where]
    kw = put_string(where, cells, ds)
    nm(claim, '1CEC', (seg, off, a, b, row, col), ax=0xBEEF, cx=cx, junk=seed, ds=ds, script=answers_ or {'24BC:1C96': [0x4321], '24BC:1B83': [0x1111, 0x2222], '24BC:1B97': [0x3333]}, **kw)


n_c('1CEC: a linear screen (`DS:E0DE` = 1), the string "ABC", row 24, column 5: `1C96(ss, frame, 0xBA0F, 0xBA01, 24, 5 * 8, 3 * 8)` (the bytes pushed with the high byte of AX = the high byte of CX at the entry) and nothing else')
n_c('1CEC: ... the mode byte 2 (any non-zero byte) is the same', mode=2)
n_c('1CEC: ... the mode byte 0x80', mode=0x80, col=0xFFFF)
n_c('1CEC: ... the empty string: nothing is called (AX = CX at the entry)', text='', cx=0x0102)
n_c('1CEC: ... a string longer than 0x50 is cut: the width pushed is 0x50 * 8 = 0x280', cells=raw(0x20, 0x60))
n_c('1CEC: ... the column is multiplied by 8 as a word (0x2000 * 8 -> 0)', col=0x2000)
n_c('1CEC: ... a planar screen (`DS:E0DE` = 0) with the font pointer `DS:E0EA` nil: nothing is called (AX = the or of the two words, 0)', mode=0, font=(0, 0))
n_c('1CEC: ... planar, the font pointer 0B00:0340: `1B83(2)`, `1B97(ss, frame, 0B00, 0340, 0xA000, 0x10 + 0x50 * 24 + 5, 0x50, 0x0708, 0x070F, 0x0701)` (the height 8 and the bytes a, b pushed with the high byte of the sum 0x0795), `1B83(0)`; DX the high word of the product (0)', mode=0)
n_c('1CEC: ... planar, only the first word of the font pointer 0: it is not nil', mode=0, font=(0, 0x0B00))
n_c('1CEC: ... planar, only the second word 0: it is not nil', mode=0, font=(0x0340, 0))
n_c('1CEC: ... planar, width 0x8000 and row 3: the product 0x18000 gives DX = 1 and the low word 0x8000 (+ the column) is added to `DS:E0E0`', mode=0, width=0x8000, row=3, col=0x10, screen=(0x7FF0, 0xA000))
n_c('1CEC: ... planar, the sum width * row + column is cut to 16 bits (0x140 * 0x100 + 0xFFFF)', mode=0, width=0x140, row=0x100, col=0xFFFF)
n_c('1CEC: ... planar, the character height 0xFF and the bytes a, b = 0xABCD, 0x1234 (the low bytes are pushed; the high byte is the sum\'s)', mode=0, height=0xFF, a=0xABCD, b=0x1234, width=0x150, row=1, col=1)
n_c('1CEC: ... the string in the data segment', text='DS', where='ds', off=0x3000)
n_c('1CEC: ... the string in the stack segment', text='SS', where='ss', off=0x3000, mode=0)
n_c('1CEC: ... planar and the empty string: the empty test comes first', mode=0, text='', cx=0xFFFF)


# ---- 1D87: the video refresh switch

def n87(claim, flag, answer=(0x1111, 0x2222, 0x3333, 0x4444, 0x0246), ax=0xBEEF, seed=5):
    nm(claim, '1D87', (flag,), ax=ax, junk=seed, ss={0xFFD7: 0x66}, script={'26B8:00B2': [answer]})


n87('1D87: the flag 0: INT 10h with AX = 0x1201 (AH = 0x12, AL = 1: refresh off), BL = 0x36 (the record is at `ss:bp-0x14`; its BH byte, 0x66, is the junk the case sets)', 0)
n87('1D87: ... the flag 1: AL = 0 (refresh on)', 1)
n87('1D87: ... the flag 0x100 has the low byte 0: AL = 1', 0x100)
n87('1D87: ... the flag 0x0101: AL = 0', 0x101)
n87('1D87: ... the flag 0xFF: AL = 0', 0xFF)
n87('1D87: ... the stub answers a plain AX (no record written)', 0, answer=0x7777, ax=0x1234)
n87('1D87: ... the interrupt\'s record is written back by the stub (AX, BX, CX, DX, the flags): AX is the flags word', 1, answer=(1, 2, 3, 4, 0x0A46))


# ---- 1DDA: the processor and video test

def n_d(claim, cpu='386', vga=True, off=0x1234, seed=5, ax=0xBEEF, cell=None):
    nm(claim, '1DDA', (), ax=ax, junk=seed, offsets={'screen': off}, cpu=cpu, vga=vga, screen=cell or {}, script={'24BC:06BE': [0x0601, 0x0602], '24BC:1D87': [0x0701, 0x0702], '26B8:00B2': [(0x0013, 0x0A0B, 0x0C0D, 0x0E0F, 0x0246)], '24BC:19ED': [0x0801, 0x0802]})


n_d('1DDA: a 386 with VGA: `1D87(0)`, INT 10h with AX = 0x13, the byte 0x7A stored at `0xA000:DS:E0E0 - 0x100` and read back, `1D87(1)`, `19ED()`; the flag `[bp - 0x15]` is 1; no message')
n_d('1DDA: ... a 286 (`push sp` pushes SP unchanged, but the flag bits 12 to 14 do not stay): `06BE(cs, 0x1DAF)` ("386 chip (or better) required") first, then the rest', cpu='286')
n_d('1DDA: ... an 8086 (`push sp` pushes SP less 2): the same message', cpu='8086')
n_d('1DDA: ... without video memory (the byte reads back complemented, 0x85): `19ED()` and `06BE(cs, 0x1DCD)` ("VGA required") before `1D87(1)` and `19ED()`', vga=False)
n_d('1DDA: ... an 8086 without video memory: both messages', cpu='8086', vga=False)
n_d('1DDA: ... the offset `DS:E0E0` 0x0010: the byte is at 0xA000:0xFF10 (the offset less 0x100 wraps in the segment)', off=0x10)
n_d('1DDA: ... the offset 0x0100: the byte is at offset 0', off=0x100)
n_d('1DDA: ... the byte at that place was already 0x7A (the write changes nothing in the region)', cell={0x1134: 0x7A})
n_d('1DDA: ... the byte was 0x85 and the video memory is there: it is overwritten by 0x7A', cell={0x1134: 0x85})
n_d('1DDA: ... AX at the return is the answer of the last `19ED` (0x0801 for the first call; 0x0802 for the second when there is no video memory)', ax=0x0001, seed=6)


# ---- 1E4F: the shut-down screen

def n4f(claim, length=0x14, seed=5, ax=0xBEEF):
    nm(claim, '1E4F', (), ax=ax, junk=seed, ds={0xDE30: length, 0xDE31: 0x28}, script={'24BC:1AB7': [0x1001], '24BC:19ED': [0x1002], '24BC:036D': [0x1003], '24BC:0D5F': [0x1004], '26C9:0878': [0x1005], '26C9:07E5': [0x1006]})


n4f('1E4F: the string at `DS:DE30` is not empty (length 0x14): `1AB7()`, `19ED()`, `036D()`, `0D5F(1, 1)`, `0878(DS:FA26, DS:DE30, 0)` (the string written to the text file `DS:FA26`) and `07E5(DS:FA26)` (the line ended); AX is the last answer, DI = 0xDE30')
n4f('1E4F: ... the length byte 0: no write (AX is the answer of `0D5F`, DI unchanged)', 0)
n4f('1E4F: ... the length 1 is not empty', 1)
n4f('1E4F: ... the length 0xFF is not empty (the byte is tested whole)', 0xFF)


# ---- 1E8A: the exit procedure

def n8a(claim, timer=1, equal=0, vec=(0x1234, 0x5678), old=(0x9ABC, 0xDEF0), cur=(0x1E8A, 0x24BC), seed=5, ax=0xBEEF):
    ds = {0xA44A: timer, 0xA44B: 0x55}
    dsw(ds, 0xDEFA, vec[0])
    dsw(ds, 0xDEFC, vec[1])
    dsw(ds, 0xF920, old[0])
    dsw(ds, 0xF922, old[1])
    dsw(ds, 0xA50C, cur[0])
    dsw(ds, 0xA50E, cur[1])
    nm(claim, '1E8A', (), ax=ax, junk=seed, ds=ds, script={'24BC:1991': [0x2001], '26B8:0094': [0x2002], '26C9:08A4': [0x2003], '26C9:0C44': [(equal,)], '24BC:1E4F': [0x2005]})


n8a('1E8A: the timer flag `DS:A44A` is 1 and the parameter 1 is not "BAMI" (the compare\'s zero flag clear): `1991()` (the timer reset), `0094(9, DS:DEFC, DS:DEFA)` (the interrupt 9 vector back), `08A4(ss:frame, 1)`, `0C44(ss:frame, cs:1E85)`, `1E4F()`; `DS:A50C:A50E` := `DS:F920:F922`; AX, DX the restored pair, DI = 0x1E85')
n8a('1E8A: ... the parameter is "BAMI" (the zero flag set): `1E4F()` is not called', equal=1)
n8a('1E8A: ... the timer flag 0: no `1991()`', timer=0)
n8a('1E8A: ... the timer flag 0x80 (a byte, not 1): `1991()` is called', timer=0x80)
n8a('1E8A: ... the byte after the flag (`DS:A44B`) is 0x55 and not read: with `DS:A44A` 0 there is no `1991()`', timer=0, equal=1)
n8a('1E8A: ... the saved procedure nil (0:0) goes back: the chain ends', old=(0, 0), seed=6)
n8a('1E8A: ... the pair `DS:A50C:A50E` before is not read (it is overwritten whatever it was)', cur=(0xFFFF, 0xFFFF), old=(0x1111, 0x2222))


# ---- 1EEE: the library\'s initialisation

def n_e(claim, a524=0xA000, a522=0x0040, old_exit=(0x5555, 0x6666), clock=(0x0A1E, 0x1D32), ds_extra=None, seed=5, ax=0xBEEF, answers_=None):
    ds = {0xE0DA: 9, 0xE0DB: 0x77}
    dsw(ds, 0xA524, a524)
    dsw(ds, 0xA522, a522)
    dsw(ds, 0xA50C, old_exit[0])
    dsw(ds, 0xA50E, old_exit[1])
    for at in (0xE0EA, 0xE0EC, 0xE0EE, 0xE0F0, 0xDE84, 0xDE86, 0xE0DC, 0xE0E0, 0xE0E2, 0xDE26, 0xDE28, 0xF920, 0xF922, 0xA51C, 0xA51E):
        dsw(ds, at, 0x1111 + at & 0xFFFF)
    ds.update(ds_extra or {})
    nm(claim, '1EEE', (), ax=ax, junk=seed, ds=ds, script=answers_ or {'24BC:1485': [0x3001], '26C9:181A': [clock], '24BC:141F': [0x3003], '26C9:0B6D': [0x3004, 0x3005, 0x3006], '26C9:0A12': [0x3007], '24BC:1DDA': [0x3008],
                                                                       '24BC:092B': [0x3009], '24BC:0CA0': [0x300A], '24BC:1A45': [0x300B]})


n_e('1EEE: the initialisation: `1485(DS:DE22, 0xFA0)`; `DS:E0E0:E0E2` := 0:`DS:A524` (the graphics buffer); `DS:DE26:DE28` := 0x6C:`DS:A522` (the clock longword); `DS:E0DC` := 0x50; the seed pointer `DS:DE84:DE86` := `A51C`:DS; `181A()` (the clock: `DS:A51C` := CX = 0x0A1E, `DS:A51E` := DX = 0x1D32); the current directory (`141F`, `0B6D` to `DS:E080` 0x44); `*.*` to `DS:E0C5` (0xC); `0A12` the directory to `DS:DFDC` (0x52); the copyright text to `DS:DE30` (0x50); the old exit procedure `DS:A50C:A50E` (0x5555:0x6666) to `DS:F920:F922` and `24BC:1E8A` installed; `1DDA()`, `092B(DS:F918)`, `0CA0()`, `1A45()`; `DS:E0EA`, `E0EC`, `E0EE`, `E0F0` := 0; `DS:E0DA` := 1; AX = 0, DX = 0x24BC, DI = 0xF918')
n_e('1EEE: ... another graphics segment (0xB800) and BIOS data segment (0x0123)', a524=0xB800, a522=0x0123)
n_e('1EEE: ... the clock call answers a plain AX (the words `DS:A51C`, `A51E` keep their value)', answers_={'24BC:1485': [0x3001], '26C9:181A': [0x4444], '24BC:141F': [0x3003], '26C9:0B6D': [0x3004, 0x3005, 0x3006], '26C9:0A12': [0x3007], '24BC:1DDA': [0x3008], '24BC:092B': [0x3009], '24BC:0CA0': [0x300A], '24BC:1A45': [0x300B]})
n_e('1EEE: ... the clock words 0xFFFF, 0 (a clock call that stores nothing else)', clock=(0xFFFF, 0))
n_e('1EEE: ... the old exit procedure nil (0:0)', old_exit=(0, 0))
n_e('1EEE: ... `DS:E0DA` was 0 and the byte after it 0x77 stays', ds_extra={0xE0DA: 0})
n_e('1EEE: ... AX and the stubs\' answers do not reach the result: AX = 0 at the return', ax=0x1234, seed=6)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    # 1C96: the length against the clip, where the string lies, the pointer words against nil, the position
    for length, where, font in itertools.product((0, 1, 0x4F, 0x50, 0x51, 0x52, 0xFF), ('str', 'ds', 'ss'), ((0, 0), (0x100, 0), (0, 0xFF00), (0x0340, 0x0B00))):
        seg, off, where, cells = string_arg(rng, length, where)
        ds = {}
        dsw(ds, 0xE0EE, font[0])
        dsw(ds, 0xE0F0, font[1])
        kw = put_string(where, cells, ds)
        cases.append(call('1C96', (seg, off, 0x1234, 0xFEDC, 3, 4, 5), ax=length, cx=length << 8 | font[0] & 0xFF, junk=length, ds=ds, script={'24BC:1BE8': [length]}, **kw))
    for y, x, screen in itertools.product((0, 1, 0xC7, 0x7FFF, 0x8000, 0xFFFF), (0, 1, 0x13F, 0x8000, 0xFFFF), (0, 0xFFF0, 0x8000)):
        seg, off, where, cells = string_arg(rng, 2, 'str')
        ds = {}
        dsw(ds, 0xE0EE, 0x0101)
        dsw(ds, 0xE0F0, 0x0202)
        dsw(ds, 0xE0E0, screen)
        dsw(ds, 0xE0E2, y & 0xFFFF)
        cases.append(call('1C96', (seg, off, 1, 2, y, x, 16), junk=x & 0xFF, ds=ds, script={'24BC:1BE8': [x]}, str=cells))
    # 1CEC: the empty test, the mode byte, the font pointer, the position and the width
    for length, mode, font, where in itertools.product((0, 1, 0x50, 0x51, 0xFF), (0, 1, 0x80), ((0, 0), (0x100, 0), (0, 0xFF00), (0x0340, 0x0B00)), ('str', 'ds', 'ss')):
        seg, off, where, cells = string_arg(rng, length, where)
        ds = {0xE0DE: mode, 0xE0E8: 0x0F}
        dsw(ds, 0xE0EA, font[0])
        dsw(ds, 0xE0EC, font[1])
        dsw(ds, 0xE0DC, 0x50)
        kw = put_string(where, cells, ds)
        cases.append(call('1CEC', (seg, off, 0xAA55, 0x55AA, 7, 9), cx=length | mode << 8, junk=mode, ds=ds, script={'24BC:1C96': [1], '24BC:1B83': [2, 3], '24BC:1B97': [4]}, **kw))
    for width, row, col, screen in itertools.product((0, 1, 0x50, 0x8000, 0xFFFF), (0, 1, 3, 0x100, 0xFFFF), (0, 1, 0xFFFF), (0, 0xFFF0)):
        seg, off, where, cells = string_arg(rng, 3, 'str')
        ds = {0xE0DE: 0, 0xE0E8: 0xC3}
        dsw(ds, 0xE0EA, 0x0101)
        dsw(ds, 0xE0EC, 0x0202)
        dsw(ds, 0xE0DC, width)
        dsw(ds, 0xE0E0, screen)
        dsw(ds, 0xE0E2, width)
        cases.append(call('1CEC', (seg, off, row, col, row, col), junk=col & 0xFF, ds=ds, script={'24BC:1B83': [1, 2], '24BC:1B97': [3]}, str=cells))
    for length, col, row in itertools.product((1, 2, 0x50, 0x51, 0xFF), (0, 1, 0x1FFF, 0x2000, 0x8000, 0xFFFF), (0, 0xFFFF)):
        seg, off, where, cells = string_arg(rng, length, 'str')
        cases.append(call('1CEC', (seg, off, 1, 2, row, col), junk=length, ds={0xE0DE: 1}, script={'24BC:1C96': [col]}, str=cells))
    # 1D87: the flag against its low byte, the answer
    for flag, answer, ax in itertools.product((0, 1, 2, 0xFF, 0x100, 0x101, 0x7F00, 0x8000, 0xFFFF), (0x1234, (1, 2, 3, 4, 5), (1, 2, 3, 4, None)), (0xBEEF, 0xFF00)):
        cases.append(call('1D87', (flag,), junk=flag & 0xFF, ax=ax, script={'26B8:00B2': [answer]}))
    # 1DDA: the processor, the video memory, the offset of the buffer, the byte there
    for cpu, vga, off, cell in itertools.product(('386', '286', '8086'), (True, False), (0, 0xFF, 0x100, 0x101, 0x8000, 0xFFFF), (0, 0x7A, 0x85)):
        place = {off - 0x100 & 0xFFFF: cell}
        cases.append(call('1DDA', (), junk=off & 0xFF, ax=cell, offsets={'screen': off}, cpu=cpu, vga=vga, screen=place, script={'26B8:00B2': [(1, 2, 3, 4, 5)], '24BC:19ED': [off, cell], '24BC:06BE': [1, 2], '24BC:1D87': [3, 4]}))
    # 1E4F: the length byte of the text
    for length, ax in itertools.product((0, 1, 2, 0x7F, 0x80, 0x81, 0xFF), (0xBEEF, 0)):
        cases.append(call('1E4F', (), junk=length, ax=ax, ds={0xDE30: length, 0xDE31: 0x99}, script=answers(rng, '24BC:1AB7', '24BC:19ED', '24BC:036D', '24BC:0D5F', '26C9:0878', '26C9:07E5')))
    # 1E8A: the timer byte (and the byte after it), the compare, the saved pair
    for timer, after, equal, old in itertools.product((0, 1, 2, 0x80, 0xFF), (0, 0x55), (0, 1), ((0, 0), (0xFFFF, 0xFFFF), (0x1E8A, 0x24BC))):
        ds = {0xA44A: timer, 0xA44B: after}
        dsw(ds, 0xF920, old[0])
        dsw(ds, 0xF922, old[1])
        dsw(ds, 0xDEFA, timer << 8 | after)
        dsw(ds, 0xDEFC, old[0] ^ old[1])
        cases.append(call('1E8A', (), junk=timer, ax=after, ds=ds, script={'26C9:0C44': [(equal,)], **answers(rng, '24BC:1991', '26B8:0094', '26C9:08A4', '24BC:1E4F')}))
    # 1EEE: the segments, the old exit procedure, the delay byte, the clock
    for a524, a522, old, delay in itertools.product((0, 0xA000, 0xFFFF), (0, 0x40, 0xFFFF), ((0, 0), (1, 0), (0, 1), (0xFFFF, 0xFFFF)), (0, 1, 0xFF)):
        ds = {0xE0DA: delay, 0xE0DB: 0x66}
        dsw(ds, 0xA524, a524)
        dsw(ds, 0xA522, a522)
        dsw(ds, 0xA50C, old[0])
        dsw(ds, 0xA50E, old[1])
        for at in (0xDE26, 0xDE28, 0xE0DC, 0xDE84, 0xDE86, 0xE0E0, 0xE0E2, 0xE0EA, 0xE0EC, 0xE0EE, 0xE0F0, 0xF920, 0xF922, 0xA51C, 0xA51E):
            dsw(ds, at, 0x5A5A + at)
        cases.append(call('1EEE', (), junk=delay, ax=a524, cx=a522, ds=ds, script={'26C9:181A': [(a524 ^ 0xFFFF, a522 ^ 0xFFFF)], '26C9:0B6D': [rng.randrange(65536) for _ in range(3)], **answers(rng, '24BC:1485', '24BC:141F', '26C9:0A12', '24BC:1DDA', '24BC:092B', '24BC:0CA0', '24BC:1A45')}))
    for name in ('1C96', '1CEC', '1DDA', '1EEE'):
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
    return {'task': 'T508', 'what': 'the registers at the return ([AX, BX, CX, DX, SI, DI, ES, DS, BP]), the calls to the stubbed callees (names and the words read, in order) and the bytes written (data segment, regions, the routine\'s '
                                    'frame) by 24BC:1C96, 1CEC, 1D87, 1DDA, 1E4F, 1E8A and 1EEE run as machine code from the listing bytes',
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
    print(f'T508 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
