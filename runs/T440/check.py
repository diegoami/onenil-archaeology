#!/usr/bin/env python3
"""T440: six routines that earlier tasks stubbed, read as machine code: `06E8:2FB1`, `1998:1394`, `1B55:3CE5`, `1B55:724A`, `1B55:53FB` and `24BC:0D3F`: the listing they are run from, the rule the finding
states (`model.py`) and the routines' machine code.

    python3 runs/T440/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions) and the record
    python3 runs/T440/check.py --record      write rules-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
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
    spec = importlib.util.spec_from_file_location(f't440_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'rules-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
VALUE = {'3CE5': 0xFF, '724A': 0xFF, '0D3F': 0xFFFF}       # the routines that answer: the mask of what the callers use (AL, AL, AX)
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
        m = re.match(r'retf(?: (0x[0-9a-f]+|\d+))?$', text)
        if stub is None or m is None or stub[1] != (int(m.group(1), 0) if m.group(1) else 0) or not stub[3]:
            problems.append(f'{seg}:{address}: the stub {stub} does not pop what {text!r} pops')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes from the initial data and from zero)

REGION_KEYS = list(ORACLE.REGIONS)
BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


def call(name, args=(), ds=None, ax=0xBEEF, script=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), regions by name {index: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'ax': ax, 'script': {k: list(v) for k, v in (script or {}).items()}}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def build_state(spec):
    ds = base_ds()
    for at, v in spec['ds'].items():
        ds[at] = v
    regions = {}
    for key in REGION_KEYS:
        b = bytearray(ORACLE.REGIONS[key][1])
        for i, v in spec.get(key, {}).items():
            b[i] = v
        regions[key] = bytes(b)
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'ax': spec['ax']}      # the harness writes the far pointers last


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
    for key, a, b in pairs:
        if len(a) != len(b):
            out[key] = ['length', len(b)]
            continue
        x = (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', x)]
        if d:
            out[key] = d
    return out


HELPERS = []
CACHE = {}


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is 'loops' when it does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['ax'])
    if got.get('error') == 'did not return':
        CACHE[key] = {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions']}
        CACHE[key] = {'value': got['ax'] & VALUE[name] if name in VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}
    return CACHE[key]


def rule(name, args, spec, model):
    st = build_state(spec)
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
        return f'{name}{args}: the routine gives {want["value"]} calls {want["calls"]} changed {want["diff"]}, the rule {got["value"]} calls {got["calls"]} changed {got["diff"]}'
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

def setw(table, at, value):
    table[at], table[at + 1] = value & 0xFF, value >> 8 & 0xFF


def word_(rng):
    return rng.choice([0, 1, 2, 0xFF, 0x100, 0x101, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536), rng.randrange(65536)])


def ids(rng):
    """A player id the regions hold (8 id + 0x26 < 0x2000 and 15 id + 0x4F < 0x2000)."""
    return rng.choice([0, 1, 2, 7, 0xFF, 0x100, 0x101, 0x1FF, 0x200, 540, rng.randrange(541), rng.randrange(541)])


def players_world(rng, ident, role=None):
    players = {0x20 + 8 * ident + k: rng.randrange(256) for k in range(8)}
    if role is not None:
        players[0x20 + 8 * ident + 6] = role
    return players


def extra_world(rng, ident, flag=None, kind=None):
    extra = {0x40 + 15 * ident + k: rng.randrange(256) for k in range(15)}
    if flag is not None:
        extra[0x40 + 15 * ident + 8] = flag
    if kind is not None:
        extra[0x40 + 15 * ident + 0xB] = kind
    return extra


def pointers(rng):
    """The text planes DS:DD5C, DD58 (far pointers: offset, segment), the seed pointer DS:DE84."""
    ds = {}
    for at in (0xDD5C, 0xDD58, 0xDE84):
        setw(ds, at, word_(rng))
        setw(ds, at + 2, word_(rng))
    return ds


def keys_for(rng):
    """The keys the read stores: some Enters, then one other key."""
    return [ENTER] * rng.choice([0, 0, 1, 2, 3]) + [rng.choice([0, 0x41, 0x59, 0x4E, 0xCD, 0xFF, rng.choice([k for k in range(256) if k != ENTER])])]


ENTER = 0xD


def random_case(rng, name):
    if name == '2FB1':
        ident = ids(rng)
        ds = pointers(rng)
        ds[0xDE88], ds[0x9A2A] = rng.randrange(256), rng.randrange(256)
        far = lambda: (word_(rng), word_(rng))
        plist = {0x10 + ident: rng.randrange(256)}
        return call(name, (far(), far(), ident), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), players=players_world(rng, ident), plist=plist,
                    script={'724A': [word_(rng) for _ in range(4)], '099B:key': keys_for(rng)})
    if name == '1394':
        ident = ids(rng)
        return call(name, (ident,), ds=pointers(rng), players=players_world(rng, ident), extra=extra_world(rng, ident),
                    script={'4E0C': [word_(rng) if rng.random() < .5 else rng.randrange(0x30)], '076D': [word_(rng)]})
    if name == '3CE5':
        cfg = {0x105 + k: rng.randrange(256) for k in (-1, 1)}
        cfg[0x105] = rng.choice([0, 0, 1, 0x80, 0xFF, rng.randrange(256)])
        return call(name, tuple(word_(rng) for _ in range(3)), ds=pointers(rng), ax=rng.choice([0xBEEF, 0, 0x1234]), cfg=cfg)
    if name == '724A':
        ident, b = ids(rng), word_(rng)
        ds = {(0x8708 + b + k) & 0xFFFF: rng.randrange(1, 256) for k in (-1, 0, 1)}
        return call(name, (ident, b), ds=ds, extra=extra_world(rng, ident, flag=rng.choice([0, 1, 2, 0xFF, rng.randrange(256)])),
                    script={'0259': [rng.choice([0, 0, 1, 0x100, 0x101, rng.randrange(65536)]) for _ in range(3)]})
    if name == '53FB':
        ident = ids(rng)
        return call(name, (ident,), players=players_world(rng, ident, role=rng.choice([0, 1, 2, 3, 4, 5, 6, 0x80, 0xFF, rng.randrange(256)])), extra=extra_world(rng, ident),
                    script={'4E0C': [rng.choice([0, 3, 4, 5, 0x103, 0x104, 0xFF04, word_(rng)])]})
    return call(name, (), ds=pointers(rng), script={'0CDC': [rng.choice([0, 1, 2, 0x100, 0x101, 0xFFFF, 0x8001, word_(rng)])]})


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


TEXT_PLANES = {0xDD5C: 0x1111, 0xDD5E: 0x2222, 0xDD58: 0x3333, 0xDD5A: 0x4444, 0xDE84: 0x5555, 0xDE86: 0x6666}


def ptrs(more=None):
    ds = {}
    for at, v in {**TEXT_PLANES, **(more or {})}.items():
        setw(ds, at, v)
    return ds


FAR1, FAR2 = (0x7000, 0x0102), (0x7100, 0x0304)
nm('2FB1: one pass: the card of the club is drawn (95B3, two texts, the 724A answer with the position byte, the string call 0C6F with the club\'s letter, 041B, 44DC, 039D, the screen copy 0A12), then the key read; a key other than Enter ends it',
   '2FB1', (FAR2, FAR1, 5), ds=ptrs(), players={0x20 + 5 * 8 + 6: 3}, plist={0x10 + 5: 0x41}, script={'724A': [0x1234], '099B:key': [0x59]})
nm('2FB1: the club\'s high byte is the stale AH of the letter pushed to 0C6F (the id 0x105 and the letter 0x41 give 0x141)', '2FB1', (FAR2, FAR1, 0x105), ds=ptrs(),
   players={0x20 + 0x105 * 8 + 6: 9}, plist={0x10 + 0x105: 0x41}, script={'724A': [0xABCD], '099B:key': [0x4E]})
nm('2FB1: Enter flips DS:9A2A and draws again: Enter, Enter, then another key leaves 9A2A at 0', '2FB1', (FAR2, FAR1, 2), ds=ptrs(), script={'724A': [1, 2, 3], '099B:key': [ENTER, ENTER, 0x41]})
nm('2FB1: Enter then another key leaves 9A2A at 1', '2FB1', (FAR2, FAR1, 2), ds=ptrs(), script={'724A': [1, 2], '099B:key': [ENTER, 0x41]})
nm('2FB1: 9A2A is cleared at the entry (a stale 1 and a key that is not Enter)', '2FB1', (FAR2, FAR1, 2), ds={**ptrs(), 0x9A2A: 1}, script={'099B:key': [0x4E]})
nm('1394: the 0xF record\'s byte +8 is cleared, 4E0C(id) is asked, and 076D(0x14 - AL) fills the byte +0xE', '1394', (7,), ds=ptrs(), extra={0x40 + 15 * 7 + 8: 0x55, 0x40 + 15 * 7 + 0xE: 0x66},
   script={'4E0C': [6], '076D': [0x77]})
nm('1394: only the low byte of the 4E0C answer counts (0x1203 gives 0x14 - 3)', '1394', (7,), ds=ptrs(), script={'4E0C': [0x1203], '076D': [0x9]})
nm('1394: an answer above 0x14 wraps the pushed word to 0xFFFx', '1394', (3,), ds=ptrs(), script={'4E0C': [0x30], '076D': [0x1FF]})
nm('3CE5: the byte +0xF5 of the record DS:D7D2 points to is 0: nothing is called, the answer is 0', '3CE5', (1, 2, 3), ds=ptrs(), cfg={0x105: 0})
nm('3CE5: a nonzero byte: the dialogue is drawn (0568, the text 052F, the three number calls 0F3B(a8), 0EE3(a6), 3B02(a4), the copy 01C2 of the planes +0xF00, 0D94, 0795, 0598) and the answer is 1', '3CE5', (0x11, 0x22, 0x33), ds=ptrs(), cfg={0x105: 1})
nm('3CE5: the bytes next to +0xF5 do not count', '3CE5', (1, 2, 3), ds=ptrs(), cfg={0x104: 9, 0x106: 9})
nm('3CE5: the copy offsets wrap (+0xF00 on 0xF800 gives 0x0700)', '3CE5', (1, 2, 3), ds=ptrs({0xDD5C: 0xF800, 0xDD58: 0xF900}), cfg={0x105: 7})
nm('724A: the byte +8 of the 0xF record is 0: the answer 6 and no call', '724A', (3, 2), ds=ptrs(), extra={0x40 + 45 + 8: 0})
nm('724A: 0259(8, kind) nonzero: 5 and the second question is not asked', '724A', (3, 2), extra={0x40 + 45 + 8: 1, 0x40 + 45 + 0xB: 9}, script={'0259': [1]})
nm('724A: 0259(8) zero and 0259(6) nonzero: 5', '724A', (3, 2), extra={0x40 + 45 + 8: 1, 0x40 + 45 + 0xB: 9}, script={'0259': [0, 1]})
nm('724A: 0259(8) and 0259(6) zero and 0259(2) nonzero: 4', '724A', (3, 2), extra={0x40 + 45 + 8: 1, 0x40 + 45 + 0xB: 9}, script={'0259': [0, 0, 1]})
nm('724A: all three zero: the byte DS:8708 + b (b = 0x105 reads DS:880D)', '724A', (3, 0x105), ds={0x880D: 0x2A, 0x880C: 0x11}, extra={0x40 + 45 + 8: 1, 0x40 + 45 + 0xB: 9}, script={'0259': [0, 0, 0]})
nm('724A: only the low byte of a 0259 answer counts (0x100 is zero)', '724A', (3, 0x105), ds={0x880D: 0x2A}, extra={0x40 + 45 + 8: 1}, script={'0259': [0x100, 0x100, 0x100]})
nm('724A: the table address wraps (b = 0xF8F8 reads DS:0000)', '724A', (3, 0xF8F8), extra={0x40 + 45 + 8: 1}, script={'0259': [0, 0, 0]})
nm('53FB: the role 0 (and 1, 3, 4): 4E0C(id) below 4 asks 53C6(id); two marks 00D5(5) and 00D5(1) on the record + 0xA', '53FB', (4,), players={0x20 + 32 + 6: 0}, script={'4E0C': [3]})
nm('53FB: the role 2: three marks 00D5(5), (6), (2)', '53FB', (4,), players={0x20 + 32 + 6: 2}, script={'4E0C': [9]})
nm('53FB: the role 5 and above: no mark', '53FB', (4,), players={0x20 + 32 + 6: 5}, script={'4E0C': [4]})
nm('53FB: the answer 4 is not below 4: 53C6 is not called', '53FB', (4,), players={0x20 + 32 + 6: 3}, script={'4E0C': [0x1004]})
nm('0D3F: the coin: 0CDC(seed pointer, 2) answers 1: AL is 1', '0D3F', (), ds=ptrs(), script={'0CDC': [1]})
nm('0D3F: the answer 2: AL is 0', '0D3F', (), ds=ptrs(), script={'0CDC': [2]})
nm('0D3F: the whole word is compared (0x101 is not 1) and AH keeps the answer\'s high byte', '0D3F', (), ds=ptrs(), script={'0CDC': [0x101]})


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(40):
            cases.append(random_case(rng, name))
    for keys in ([0x41], [ENTER, 0x41], [ENTER, ENTER, 0x41], [ENTER, ENTER, ENTER, 0x4E], [0xCD], [0], [ENTER, 0], [0x10D, 0x41], [0xFF0D, 0x41]):
        for initial in (0, 1):
            cases.append(call('2FB1', (FAR2, FAR1, 9), ds={**ptrs(), 0x9A2A: initial, 0xDE88: 0xD}, script={'724A': [0xFFFF], '099B:key': keys}))
    cases.append(call('2FB1', (FAR2, FAR1, 4), ds={**ptrs(), 0xDE88: 0x41}, script={}))             # no key scripted: the byte DS:DE88 as it was
    for ident in (0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x1FF, 0x200, 0x21F, 540):
        cases.append(call('2FB1', (FAR2, FAR1, ident), ds=ptrs(), players={0x20 + 8 * ident + 6: 0xEE}, plist={0x10 + ident: 0x5A}, script={'724A': [0x8001], '099B:key': [0x1]}))
    for ident in (0, 1, 2, 0xFF, 0x100, 0x1FF, 540):
        for old in (0, 0xFF):
            cases.append(call('1394', (ident,), ds=ptrs(), extra={0x40 + 15 * ident + k: old for k in range(15)}, script={'4E0C': [0], '076D': [0xFF]}))
        for answer in (0, 1, 0x13, 0x14, 0x15, 0xFF, 0x1FF, 0xFFFF):
            cases.append(call('1394', (ident,), ds=ptrs(), script={'4E0C': [answer], '076D': [0x8000 | answer]}))
    for byte in (0, 1, 2, 0x7F, 0x80, 0xFF):
        for neighbours in (0, 0xFF):
            cases.append(call('3CE5', (1, 2, 3), ds=ptrs(), cfg={0x104: neighbours, 0x105: byte, 0x106: neighbours}))
    for offset in (0, 0xF0FF, 0xF100, 0xF101, 0xFFFF, 0x0123):
        for plane in (0, 0xF100, 0xFFFF):
            cases.append(call('3CE5', (0xFFFF, 0, 0x8000), ds=ptrs({0xDD5C: offset, 0xDD58: plane}), cfg={0x105: 1}, ax=0))
    for flag in (0, 1, 0xFF):
        for answers in itertools_product3():
            cases.append(call('724A', (6, 0x0A), ds={0x8712: 0x31}, extra={0x40 + 90 + 8: flag, 0x40 + 90 + 0xB: 0x44}, script={'0259': list(answers)}))
    for b in (0, 1, 0xFF, 0x100, 0x7FFF, 0x8000, 0xF8F7, 0xF8F8, 0xF8F9, 0xFFFF):
        cases.append(call('724A', (2, b), ds={(0x8708 + b) & 0xFFFF: 0x7B}, extra={0x40 + 30 + 8: 3}, script={'0259': [0, 0, 0]}))
    for role in range(0, 9):
        for answer in (0, 3, 4, 5):
            cases.append(call('53FB', (11,), players={0x20 + 88 + 6: role}, script={'4E0C': [answer]}))
    for role in (0xFF, 0x82, 0x102 & 0xFF):
        cases.append(call('53FB', (540,), players={0x20 + 8 * 540 + 6: role}, script={'4E0C': [0x13]}))
    for ident in (0, 1, 0x100, 0x1FF, 540):
        cases.append(call('53FB', (ident,), players={0x20 + 8 * ident + 6: 2}, script={'4E0C': [0]}))
    for answer in (0, 1, 2, 3, 0xFF, 0x100, 0x101, 0x201, 0x8000, 0xFFFF):
        for seed in (0, 0xFFFF):
            cases.append(call('0D3F', (), ds=ptrs({0xDE84: seed}), script={'0CDC': [answer]}, ax=0x1234))
    return cases


def itertools_product3():
    return [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]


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
        out.append({'claim': claim, 'routine': routine, 'args': [list(a) if isinstance(a, tuple) else a for a in args], 'value': want['value'], 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T440', 'what': 'the calls to the stubbed callees (names and the words read, in order), the answers used and the bytes written by 06E8:2FB1, 1998:1394, 1B55:3CE5, 724A, 53FB and 24BC:0D3F run as machine code from the listing bytes',
            'counts': counts(), 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["changed"]}, the routine gives {new["calls"]} {new["changed"]}')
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
    print(f'T440 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
