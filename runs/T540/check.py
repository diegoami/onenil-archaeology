#!/usr/bin/env python3
"""T540: six helper routines of the library segment `24BC` read as machine code: `034B` (the attribute painter), `0568` and `0598` (save and restore the 25th screen row), `0702` (the message with a key wait), `0C58` (the keypress
test) and `1054` (close the current file): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (the callees stubbed with scripted answers, but the block move `01C2` and the runtime's
string routines, which run as machine code).

    python3 runs/T540/check.py --check       the listing (digests of the routines and of the callees read, every instruction of the routines, the returns of the stubbed callees), the rule against the machine code on the
                                             named calls, on seeded random states and on the boundary calls (the registers and the direction flag, the calls, the data segment, the regions), the instructions the
                                             cases execute and the record
    python3 runs/T540/check.py --record      write helpers6-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't540_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES, PREFIX = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES, PINS_MODULE.PREFIX
RECORD = HERE / 'helpers6-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = {'034B': [(1, 200), (2, 200)], '0568': [(1, 120)], '0598': [(1, 120)], '0702': [(1, 150), (2, 100)], '0C58': [(1, 100)], '1054': [(1, 80)]}       # {routine: [(seed, calls)]}
NAMES = list(ORACLE.ENTRIES)
DS_SEG, START = ORACLE.DS_SEG, ORACLE.START
STACK_POPS = {'24BC:0568': 0, '24BC:0598': 0, '24BC:0637': 2, '24BC:0C17': 0, '24BC:098F': 2, '26B8:00A7': 2}     # the words each stubbed callee pops as the model passes them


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
        if stub is None or m is None or stub[1] != pops or stub[3] != (m.group(1) == 'retf') or stub[2] != stub[1] // 2 or STACK_POPS.get(stub[0]) != stub[2]:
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


def call(name, args=(), ds=None, ss=None, ax=0xBEEF, df=0, script=None, offsets=None, junk=0, **regions):
    """A call: `ds` {address: byte}, `ss` {address: byte} (stack segment; the arguments are pushed after them), regions by name {index: byte}, `offsets` {pointer: the offset its far pointer holds}, `ax` and `df` the values
    of AX and of the direction flag at the entry, `junk` the seed of the stack's junk."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'ax': ax, 'df': df, 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {})}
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
    regs = {'AX': spec['ax'], 'BX': ORACLE.INIT['bx'], 'CX': ORACLE.INIT['cx'], 'DX': ORACLE.INIT['dx'], 'SI': ORACLE.INIT['si'], 'DI': ORACLE.INIT['di'], 'ES': ORACLE.INIT['es'], 'BP': ORACLE.INIT['bp'],
            'DS': DS_SEG, 'DF': spec['df']}
    return {'ds': bytes(ORACLE.with_pointers(ds, regions, spec['offsets'])), 'regions': regions, 'ss': bytes(ss), 'regs': regs}      # the harness writes the far pointers last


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
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [AX, BX, CX, DX, SI, DI, ES, DS, BP, DF]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'], spec['offsets'], st['regs']['AX'], None, st['regs']['DF'])
    if 'error' in got:
        CACHE[key] = got
    elif got['fault'] is not None:
        CACHE[key] = {'error': f'the interrupt {got["fault"]}'}
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions']}
        CACHE[key] = {'value': got['regs'], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}
    return CACHE[key]


def rule(name, args, st_spec, model):
    st = build_state(name, args, st_spec)
    value, calls, out = model.rule(name, list(args), st, st_spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': list(value), 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new)}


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
LENGTHS = [0, 1, 2, 3, 0x20, 0x3E, 0x4C, 0x4D, 0x4E, 0x4F, 0x50, 0x51, 0x52, 0x80, 0xFF]          # the length byte of a message (cut to 0x50; with ' : ' cut to 0x50 again from 0x4E on)
AX_CHOICES = [0xBEEF, 0, 0xFFFF, 0x1234, 0x00FF, 0xFF00]
CELL_SEGS = [0x5000, 0xB800, DS_SEG]
EDGES = [0, 1, 0x0F00, 0xF877, 0xF878, 0xF879, 0xFF00, 0xFF5E]          # offsets of the 25th row in the screen segment (none makes a word cross the end of the segment)


def dsw(ds, at, value):
    ds[at] = value & 0xFF
    ds[at + 1] = value >> 8 & 0xFF


def word_pick(rng, values):
    return rng.choice(values + [rng.randrange(65536)])


def fill(rng, at, n):
    return {(at + k) & 0xFFFF: rng.randrange(256) for k in range(n)}


# ---- the painter

def case_034b(rng, n=None, seg=None, off=None):
    seg = rng.choice(CELL_SEGS) if seg is None else seg
    n = rng.choice([0, 1, 2, 3, 0x10, 0x4F, 0x50, 0x51, 0x100, rng.randrange(0, 200)]) if n is None else n
    off = rng.choice([0, 1, 0x3BE, 0x0F00, 0x7FFE, 0xFF00, 0xFFFD, 0xFFFE, 0xFFFF, rng.randrange(65536)]) if off is None else off
    attribute = word_pick(rng, [0x70, 0x0E, 0x40, 0x17, 0xFF, 0x100, 0x170])
    cells = fill(rng, off, min(2 * n + 2, 0x300))
    ds = cells if seg == DS_SEG else {}
    kw = {} if seg == DS_SEG else {'buf' if seg == 0x5000 else 'screen': cells}
    return call('034B', (seg, off, attribute, n), ax=rng.choice(AX_CHOICES), df=rng.randrange(2), junk=rng.randrange(1000), ds=ds, **kw)


# ---- the save and the restore of the 25th row

def row_case(rng, name, flag=None, state=None, number=None, target=None):
    flag = rng.choice([0, 1, 1, 1, 2, 0x80, 0xFF]) if flag is None else flag
    state = rng.choice([0x19, 0x19, 0x19, 0x18, 0x1A, 0, 0x119, 0x1900]) if state is None else state
    number = rng.choice([0x781, 0x781, 1, 2, 0x50, 0x8000, 0xFFFF, rng.randrange(65536)]) if number is None else number
    target = rng.choice(EDGES + [rng.randrange(0, 0xFF5F)]) if target is None else target
    ds = {0xA336: flag}
    dsw(ds, 0xF872, state)
    dsw(ds, 0xDE82, number)
    ds.update(fill(rng, 0xF878, 0xA4))
    base = (target - number * 2 + 2) & 0xFFFF         # the offset the far pointer DS:DE1E holds so that the row is at `target`
    return call(name, (), ax=rng.choice(AX_CHOICES), df=rng.randrange(2), junk=rng.randrange(1000), ds=ds, offsets={'screen': base}, screen=fill(rng, target - 2, 0xA4))


def case_0568(rng):
    return row_case(rng, '0568')


def case_0598(rng):
    return row_case(rng, '0598')


# ---- the message with a key wait

def message_case(rng, length=None, where=None):
    where = where or rng.choice(['buf', 'buf', 'ds', 'ss'])
    n = rng.choice(LENGTHS + [rng.randrange(256)]) if length is None else length
    off = {'buf': rng.choice([0, 1, 0x1234, 0x8000, 0xFFB0, 0xFFF0, 0xFFFE, 0xFFFF]), 'ds': rng.choice([0x2000, 0x3FF0, 0x6000, 0x9000]), 'ss': rng.choice([0x2000, 0x4000, 0xC000])}[where]
    cells = {(off + k) & 0xFFFF: rng.randrange(1, 256) for k in range(1, 0x62)}
    cells[off] = n
    seg = {'buf': 0x5000, 'ds': DS_SEG, 'ss': ORACLE.SS_SEG}[where]
    kw = {'ds': cells} if where == 'ds' else {where: cells}
    script = {key: [rng.randrange(65536)] for key in ('24BC:0568', '24BC:0637', '24BC:0C17', '24BC:0598')}
    return call('0702', (seg, off), ax=rng.choice(AX_CHOICES), df=rng.randrange(2), junk=rng.randrange(1000), script=script, **kw)


def case_0702(rng):
    return message_case(rng)


# ---- the keypress test and the close

def case_0c58(rng, before=None, after=None, ax=None):
    before = (word_pick(rng, [0, 1, 0x100, 0x8000]), word_pick(rng, [0, 1, 0x100, 0x8000])) if before is None else before
    after = (rng.choice([0, 0, 1, 2, 0x100, 0x8000, 0xFFFF]), rng.choice([0, 0, 1, 2, 0x100, 0x8000, 0xFFFF])) if after is None else after
    ax = word_pick(rng, AX_CHOICES) if ax is None else ax
    ds = {}
    dsw(ds, 0xDE8C, before[0])
    dsw(ds, 0xDE8E, before[1])
    return call('0C58', (), ax=rng.choice(AX_CHOICES), df=rng.randrange(2), junk=rng.randrange(1000), ds=ds, script={'24BC:098F': [(ax, *after)]})


def case_1054(rng, handle=None):
    handle = rng.choice([0, 1, 5, 0x100, 0x1234, 0x8000, 0xFFFF]) if handle is None else handle
    ds = {}
    dsw(ds, 0xDF04, handle)
    return call('1054', (), ax=rng.choice(AX_CHOICES), df=rng.randrange(2), junk=rng.randrange(1000), ds=ds, script={'26B8:00A7': [rng.randrange(65536)]})


CASES = {'034B': case_034b, '0568': case_0568, '0598': case_0598, '0702': case_0702, '0C58': case_0c58, '1054': case_1054}


def random_cases():
    cases = []
    for name in NAMES:
        for seed, count in FUZZ[name]:
            rng = random.Random(seed * 7919 + int(name, 16))
            cases += [CASES[name](rng) for _ in range(count)]
    return cases


# ---- the named calls (the claims the finding states, each a call the record holds)

NAMED = []


def nm(claim, routine, args=(), **kw):
    NAMED.append((claim,) + call(routine, args, **kw))


def text_cells(off, text):
    data = bytes([len(text)]) + text.encode('latin-1')
    return {(off + k) & 0xFFFF: v for k, v in enumerate(data)}


nm('034B: 3 cells from offset 0x3BE of the block: the bytes 0x3BF, 0x3C1, 0x3C3 become 0x70 (the characters between stay); AL = 0x70, AH as at the entry, CX = 0, ES:DI = the block and offset + 6, DF = 0', '034B', (0x5000, 0x3BE, 0x70, 3), buf={k: 0x11 for k in range(0x3BE, 0x3C6)}, df=1)
nm('034B: ... n = 0 writes nothing and leaves AX, CX, ES, DI and DF as they were', '034B', (0x5000, 0x3BE, 0x70, 0), buf={0x3BF: 0x11}, df=1)
nm('034B: ... the attribute is the low byte of its word (0x170 -> 0x70)', '034B', (0x5000, 0, 0x170, 1))
nm('034B: ... the offsets wrap at 16 bits (offset 0xFFFE, 2 cells: the bytes 0xFFFF and 0x0001)', '034B', (0x5000, 0xFFFE, 0x0E, 2))
nm('034B: ... the block may be the screen segment', '034B', (0xB800, 0x0F00, 0x40, 2))
nm('034B: ... the block may lie in the data segment', '034B', (DS_SEG, 0x9000, 0x17, 2), ds={0x9000: 1, 0x9001: 2})


def n_row(claim, name, flag=1, state=0x19, number=0x781, base=0, df=0):
    ds = {0xA336: flag}
    dsw(ds, 0xF872, state)
    dsw(ds, 0xDE82, number)
    for k in range(0xA0):
        ds[0xF878 + k] = k & 0xFF
    nm(claim, name, (), df=df, ds=ds, offsets={'screen': base}, screen={(base + 0x0F00 + k) & 0xFFFF: 0xFF - (k & 0xFF) for k in range(0xA0)})


n_row('0568: the flag DS:A336 = 1 and DS:F872 = 0x19 (25 rows), DS:DE82 = 0x781 (cell 1921): the 160 bytes at the screen offset 0x0F00 go to DS:F878..F917; the move runs backward and leaves the direction flag set', '0568')
n_row('0598: ... the reverse: DS:F878..F917 go to the screen offset 0x0F00; the move runs forward, the direction flag clear', '0598', df=1)
n_row('0568: the flag DS:A336 = 0: nothing is copied, the registers stay', '0568', flag=0, df=1)
n_row('0598: the flag DS:A336 = 0: nothing is copied', '0598', flag=0)
n_row('0568: DS:F872 = 0x18 (not 25 rows): nothing is copied', '0568', state=0x18)
n_row('0598: DS:F872 = 0x32: nothing is copied', '0598', state=0x32)
n_row('0568: the screen offset above DS:F878 (0xF900): the move runs forward', '0568', base=0xF900 - 0x0F00, df=1)
n_row('0598: the screen offset above DS:F878 (0xF900): the move runs backward, DF set', '0598', base=0xF900 - 0x0F00)


def n_msg(claim, text, off=0x100, where='buf'):
    cells = text_cells(off, text)
    seg = {'buf': 0x5000, 'ds': DS_SEG, 'ss': ORACLE.SS_SEG}[where]
    kw = {'ds': cells} if where == 'ds' else {where: cells}
    nm(claim, '0702', (seg, off), script={'24BC:0568': [1], '24BC:0637': [2], '24BC:0C17': [3], '24BC:0598': [4]}, **kw)


n_msg('0702: the message "Game saved": `0568`, then `0637("Game saved : hit any key")`, `0C17` (the key wait), `0598`; nothing halts', 'Game saved')
n_msg('0702: ... an empty message gives "hit any key" alone', '')
n_msg('0702: ... 0x4D characters: "x... : " is 0x50 and "hit any key" follows (91 characters handed to `0637`)', 'x' * 0x4D)
n_msg('0702: ... 0x4E characters: the separator is cut to " :" and "hit any key" follows', 'y' * 0x4E)
n_msg('0702: ... 0x50 characters: the separator is cut away', 'z' * 0x50)
n_msg('0702: ... 0x60 characters are cut to 0x50 before anything else', 'w' * 0x60)
n_msg('0702: ... a message in the data segment', 'DS', off=0x3000, where='ds')
n_msg('0702: ... a message in the stack segment', 'SS', off=0x3000, where='ss')


def n_key(claim, before, after, ax=0x3700):
    ds = {}
    dsw(ds, 0xDE8C, before[0])
    dsw(ds, 0xDE8E, before[1])
    nm(claim, '0C58', (), ds=ds, script={'24BC:098F': [(ax, *after)]})


n_key('0C58: the poll `098F(DS:F918)` leaves DS:DE8C and DS:DE8E 0: AL = 0, AH as the poll left it', (0, 0), (0, 0))
n_key('0C58: ... DS:DE8C non-zero: AL = 1', (0, 0), (0x20, 0))
n_key('0C58: ... DS:DE8E non-zero (the queued count): AL = 1', (0, 0), (0, 3))
n_key('0C58: ... the words are read after the poll (both non-zero before it, 0 after it): AL = 0', (5, 5), (0, 0))
n_key('0C58: ... the words are compared whole (0x0100 and 0 in the low bytes)', (0, 0), (0x100, 0x8000))


def n_close(claim, handle, ax=0xBEEF):
    ds = {}
    dsw(ds, 0xDF04, handle)
    nm(claim, '1054', (), ds=ds, ax=ax, script={'26B8:00A7': [0x1234]})


n_close('1054: the handle DS:DF04 = 5: `26B8:00A7` (INT 21h) with AH = 0x3E and BX = 5; DS:DF04 keeps 5', 5)
n_close('1054: ... the handle 0: nothing is called and AX stays', 0)
n_close('1054: ... a handle 0x100 (a non-zero word)', 0x100)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for seg, n, off in itertools.product(CELL_SEGS, (0, 1, 2, 0x50), (0, 1, 0xFFFD, 0xFFFE, 0xFFFF)):
        cases.append(case_034b(rng, n, seg, off))
    cases.append(case_034b(rng, 0xFFFF, 0x5000, 1))
    cases.append(case_034b(rng, 0x8000, 0xB800, 0))
    for name, flag, state, target in itertools.product(('0568', '0598'), (0, 1, 0x80), (0x18, 0x19, 0x1A, 0x119), (0xF877, 0xF878, 0xF879)):
        cases.append(row_case(rng, name, flag, state, 0x781, target))
    for name, number, target in itertools.product(('0568', '0598'), (0, 1, 0x781, 0x7FFF, 0x8000, 0xFFFF), EDGES):
        cases.append(row_case(rng, name, 1, 0x19, number, target))
    for length, where in itertools.product(LENGTHS, ('buf', 'ds', 'ss')):
        cases.append(message_case(rng, length, where))
    for after in itertools.product((0, 1, 0x100, 0x8000, 0xFFFF), repeat=2):
        for ax in (0, 0x00FF, 0xFF00, 0xABCD):
            cases.append(case_0c58(rng, (after[1], after[0]), after, ax))
    for handle in (0, 1, 2, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFF):
        cases.append(case_1054(rng, handle))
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
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': [[c[0]] + [w.hex() if isinstance(w, bytes) else w for w in c[1:]] for c in want['calls']],
                    'balanced': want['balanced'], 'changed': {k: [list(p) for p in v] for k, v in want['diff'].items()}})
    return {'task': 'T540', 'what': 'the registers at the return ([AX, BX, CX, DX, SI, DI, ES, DS, BP, DF]), the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, regions) by '
                                    '24BC:034B, 0568, 0598, 0702, 0C58 and 1054 run as machine code from the listing bytes',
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
    print(f'T540 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
