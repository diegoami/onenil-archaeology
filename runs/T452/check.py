#!/usr/bin/env python3
"""T452: two routines that earlier tasks stubbed, read as machine code: `0AB9:78B7` and `1B55:3B99`: the listing they are run from, the rule the finding states (`model.py`) and the
routines' machine code.

    python3 runs/T452/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions) and the record
    python3 runs/T452/check.py --record      write calendar-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't452_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'calendar-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 300), (2, 300)]       # (seed, calls of each routine)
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


def call(name, args=(), ds=None, ax=0xBEEF, script=None, offsets=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), regions by name {index: byte}, `offsets` {region: the offset its far pointer holds}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'ax': ax, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {})}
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
    return {'ds': bytes(ORACLE.with_pointers(ds, spec['offsets'])), 'regions': regions, 'ax': spec['ax']}      # the harness writes the far pointers last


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
    """The routine run by Unicorn on the state the spec builds: {'calls', 'balanced', 'diff'}; 'calls' is None when it does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], spec['offsets'], st['ax'])
    if got.get('error') == 'did not return':
        CACHE[key] = {'calls': None, 'balanced': None, 'diff': None}
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions']}
        CACHE[key] = {'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}
    return CACHE[key]


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    assert value is None                # neither routine answers a value
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'calls': calls, 'balanced': True, 'diff': diff_state(st, new)}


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
        return f'{name}{args}: the routine calls {want["calls"]} changed {want["diff"]}, the rule calls {got["calls"]} changed {got["diff"]}'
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

CFG_OFF, CAL_OFF = 0x30, 0x40         # the offsets the data segment's far pointers hold by default
KEY, SIGNS, SEED, HALT, TAIL, VENUES = 0xDE88, 0xA338, 0xD0C0, 0xD074, 0xD1CC, 0x113C
OFFSETS = [0, 1, 2, 0x30, 0x7FFF, 0x8000, 0xFFF0, 0xFFFD, 0xFFFE, 0xFFFF]


def setw(table, at, value):
    table[at & 0xFFFF], table[(at + 1) & 0xFFFF] = value & 0xFF, value >> 8 & 0xFF


def number_at(off, number, junk=None):
    """The cfg region: the byte +2 of the record at `off` is `number`; `junk` (a Random) fills its neighbours."""
    out = {(off + 2) & 0xFFFF: number}
    if junk is not None:
        out.update({(off + d) & 0xFFFF: junk.randrange(1, 256) for d in (-1, 0, 1, 3)})
    return out


def cell(off, club, week):
    """The offset in the calendar region of the cell (the 3 bytes of the club's week): the pointer plus 0xAE * club + 3 * week - 0xB1 (16-bit)."""
    return (off + 0xAE * club + 3 * week + 0xFF4F) & 0xFFFF


def junk_cells(rng, off, clubs, week):
    """Nonzero junk in the cells of the clubs (and a byte before and after), so that a write of a wrong value or of none shows."""
    out = {}
    for club in clubs:
        base = cell(off, club, week)
        out.update({(base + d) & 0xFFFF: rng.randrange(1, 256) for d in range(-2, 5)})
    return out


def key_answer_(rng, key=None):
    """A scripted AX of `1986`: the key's code in AL, a stale AH."""
    if key is None:
        key = rng.choice([0x20, 7, 8, 5, 6, 2, 1, 0xD1, 0x52, 0xD2, 0, 3, 4, 9, 0x21, 0xD0, 0xD3, 0x51, 0x53, 0xFF, rng.randrange(256)])
    return key | rng.choice([0, 0, 0x100, 0xAB00, 0xFF00, 0x0100 * rng.randrange(256)])


def word_(rng):
    return rng.choice([0, 1, 2, 0xFF, 0x100, 0x101, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536), rng.randrange(65536)])


def random_case(rng, name):
    if name == '78B7':
        off = rng.choice(OFFSETS + [rng.randrange(65536)])
        number = rng.choice([0, 1, 2, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x80, 0xFF, rng.randrange(256)])
        ds = {KEY: rng.choice([5, 6, 7, 8, 0x20, 0, 0xCD, 0xFF, rng.randrange(256)]), SIGNS: rng.choice([0, 1, 0x7F, 0x80, 0xFF, rng.randrange(256)]), SIGNS + 1: rng.choice([0, 1, 0x7F, 0x80, 0xFF, rng.randrange(256)]),
              HALT: rng.choice([0, 0, 1, 2, 0x80, rng.randrange(256)]), TAIL: rng.choice([0, 0, 1, 2, 0x80, rng.randrange(256)])}
        ds.update({SEED + i: rng.randrange(256) for i in range(4)})
        return call(name, (), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'cfg': off}, cfg=number_at(off, number, rng),
                    script={'0C58': [rng.choice([0, 1, 0x100, 0xFF00, 0x01FF, 0xFFFF, word_(rng)]) if rng.random() < .8 else 1], '099B': [word_(rng)], '1986': [key_answer_(rng)]})
    club_a, club_b = rng.choice([0, 1, 2, 0x7F, 0x80, 0xFE, 0xFF, rng.randrange(256)]), rng.choice([0, 1, 2, 0x7F, 0x80, 0xFE, 0xFF, rng.randrange(256)])
    if rng.random() < .15:
        club_b = club_a
    week = rng.choice([0, 1, 0x19, 0x1A, 0x29, 0x2A, 0x30, 0x39, 0x3A, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    kind = rng.choice([3, 3, 4, 4, 6, 6, 7, 7, 0, 1, 2, 5, 8, 0xFF, rng.randrange(256)])
    flag = rng.choice([0, 1, 2, 0xF, 0x10, 0xFF, rng.randrange(256)])
    off = rng.choice(OFFSETS + [rng.randrange(65536)])
    args = [x | rng.choice([0, 0, 0x100 * rng.randrange(256)]) for x in (club_a, club_b, week, kind, flag)]
    ds = {VENUES + i: rng.choice([0, 1, 2, 0xFF, 0x10, rng.randrange(256)]) for i in range(4)} if rng.random() < .6 else {}
    return call(name, args, ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), offsets={'cal': off}, cal=junk_cells(rng, off, (club_a, club_b), week))


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def on(key, number=5, off=CFG_OFF, **kw):
    """A call of 78B7 that reads the key `key` (the AL of 1986) with the text line `number` at the cfg record `off`."""
    ds = kw.pop('ds', {})
    script = {'0C58': [1], '099B': [0], '1986': [key], **kw.pop('script', {})}
    return dict(ds={KEY: 0x41, HALT: 0, TAIL: 0, **ds}, offsets={'cfg': off}, cfg=number_at(off, number), script=script, **kw)


nm('78B7: the number is 0: the text is the fixed string at 0AB9:78AC; 041B(0xE, cs, 78AC, 0x19, 0x17, DS, 0xDD58) is the one call before the key test', '78B7', **on(0x20, number=0, script={'0C58': [0]}))
nm('78B7: the number is 5: 07C9(0xE, SS, buffer, 0, 0x19) (0x1E - 5 as a long) then 0BD2(0xE, SS, buffer, cs, 78B2) then 041B(0xE, SS, buffer, 0x19, 0x17, DS, 0xDD58)', '78B7', **on(0x20, number=5, script={'0C58': [0]}))
nm('78B7: the number is 0x1F: the long 0x1E - 0x1F is -1 (cdq): 07C9 reads the low word 0xFFFF and the high word 0xFFFF', '78B7', **on(0x20, number=0x1F, script={'0C58': [0]}))
nm('78B7: no key (0C58 answers AL 0) and DS:D1CC set: only DB68; DS:D074 set: 022E at the end', '78B7', **on(0, script={'0C58': [0x100]}, ds={TAIL: 1, HALT: 1}))
nm('78B7: a key: 022E, 099B, then 1986(the word AH of the 099B answer, DS:DE88) with the stale AH', '78B7', **on(0x20, ds={KEY: 0x41}, script={'099B': [0x1200]}))
nm('78B7: key 0x20: 0B53', '78B7', **on(0x20))
nm('78B7: key 7 (up): the byte +2 of the record goes from 5 to 6', '78B7', **on(7, number=5))
nm('78B7: key 7 at 0x1E: the number stays (jae)', '78B7', **on(7, number=0x1E))
nm('78B7: key 8 (down): the byte +2 goes from 5 to 4', '78B7', **on(8, number=5))
nm('78B7: key 8 at 0: the number stays (jbe)', '78B7', **on(8, number=0))
nm('78B7: the record at the offset 0xFFFE: the byte +2 wraps to offset 0 of the region', '78B7', **on(7, number=9, off=0xFFFE))
nm('78B7: key 5 with DS:DE88 = 6: 048C(DS:D0C2, DS:D0C0, 0, 4, the signed byte DS:A339) then 03BB', '78B7', **on(5, ds={KEY: 6, SIGNS: 0x11, SIGNS + 1: 0x22, SEED: 0x34, SEED + 1: 0x12, SEED + 2: 0x78, SEED + 3: 0x56}))
nm('78B7: key 6 with DS:DE88 = 5 (the index is the byte DE88 being 6, not the key): the byte DS:A338, sign-extended (0xF0 is 0xFFF0)', '78B7', **on(6, ds={KEY: 5, SIGNS: 0xF0, SIGNS + 1: 0x22}))
nm('78B7: keys 1 and 2: D5D6(1)', '78B7', **on(2))
nm('78B7: key 0xD1: 0256', '78B7', **on(0xD1))
nm('78B7: key 0x52: DB68', '78B7', **on(0x52))
nm('78B7: key 0xD2: 00AB, then 0116 with AX = 0 (xor ax, ax)', '78B7', **on(0xD2, script={'00AB': [0x1234]}))
nm('78B7: another key (0x41): no action', '78B7', **on(0x41, ds={KEY: 0x41}))
nm('78B7: only AL of 1986 counts (0x0107 is the key 7)', '78B7', **on(0x0107, number=3))
nm('78B7: only AL of 0C58 counts (0x0100 is no key)', '78B7', **on(0x20, script={'0C58': [0x0100]}))

nm('3B99: a plain fixture (kind 1, week 5, flag 0) of clubs 3 and 4: club 3 gets (kind, 4, DS:113C), club 4 gets (kind, 3, DS:113E) at the cells ptr + 0xAE club + 3 week - 0xB1', '3B99', (3, 4, 5, 1, 0))
nm('3B99: the flag is the high nibble of byte 2: flag 1 adds 0x10', '3B99', (3, 4, 5, 1, 1))
nm('3B99: the same club twice: the second write (venue DS:113E) is the one that stays', '3B99', (7, 7, 5, 1, 0), ds={VENUES: 9, VENUES + 2: 3})
nm('3B99: kind 3 at week 0x1A (above 0x19) is a single match (DS:113D, DS:113F)', '3B99', (3, 4, 0x1A, 3, 0))
nm('3B99: kind 3 at week 0x19 is not a single match', '3B99', (3, 4, 0x19, 3, 0))
nm('3B99: kind 4 at week 0x2A (above 0x29) is a single match', '3B99', (3, 4, 0x2A, 4, 0))
nm('3B99: kind 6 at week 0x39 is a single match', '3B99', (3, 4, 0x39, 6, 0))
nm('3B99: kind 7 at week 0x30 is a single match', '3B99', (3, 4, 0x30, 7, 0))
nm('3B99: only the low byte of each argument counts (0x0103 is club 3)', '3B99', (0x0103, 0x0204, 0x0305, 0x0406, 0x0507))
nm('3B99: the offset wraps at 16 bits (the pointer 0xFFF0, club 0xFF, week 0xFF)', '3B99', (0xFF, 0xFE, 0xFF, 0, 0xFF), offsets={'cal': 0xFFF0})
nm('3B99: byte 2 is the low byte of 16 * flag + venue (flag 0xFF gives 0xF0 + venue)', '3B99', (1, 2, 3, 0, 0xFF))
nm('3B99: club 0 and week 0 are the cell at ptr - 0xB1', '3B99', (0, 1, 0, 6, 0), offsets={'cal': 0x40})


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 78B7: every value of AL of the key's answer, with a stale high byte; the text line and the fixed string; the stale AH of the key read
    for key in range(256):
        cases.append(call('78B7', (), **on(key | 0x100 * (key % 3), number=(key * 7) % 0x20, ds={KEY: key % 9, SIGNS: key, SIGNS + 1: key ^ 0x80}, script={'099B': [key * 0x100]})))
    for number, key in itertools.product((0, 1, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x80, 0xFF), (7, 8)):
        for off in (0x30, 0xFFFE, 0xFFFF, 0xFFFD):
            cases.append(call('78B7', (), **on(key, number=number, off=off)))
    for number in list(range(0x1D)) + [0x1D, 0x1E, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF]:
        cases.append(call('78B7', (), **on(0, number=number, script={'0C58': [0]})))
    for answer, tail, halt in itertools.product((0, 1, 0x100, 0x1FF, 0xFF00, 0xFFFF), (0, 1, 0x80), (0, 1, 0xFF)):
        cases.append(call('78B7', (), **on(0x20, script={'0C58': [answer]}, ds={TAIL: tail, HALT: halt})))
    for answer, key, de88 in itertools.product((0, 0x100, 0xFF00, 0xFFFF, 0x1234), (5, 6, 0x20), (5, 6, 7, 0)):
        cases.append(call('78B7', (), **on(key, ds={KEY: de88, SIGNS: 0x85, SIGNS + 1: 0x7F}, script={'099B': [answer]})))
    for seed in ((0, 0, 0, 0), (0xFF, 0xFF, 0xFF, 0xFF), (1, 2, 3, 4), (0x80, 0, 0, 0x80)):
        for sign in (0, 0x7F, 0x80, 0xFF):
            cases.append(call('78B7', (), **on(6, ds={KEY: 6, SIGNS + 1: sign, SEED: seed[0], SEED + 1: seed[1], SEED + 2: seed[2], SEED + 3: seed[3]})))
    # 3B99: the single tests around their thresholds, the arguments' bytes and the offsets
    thresholds = {3: (0x18, 0x19, 0x1A, 0x1B), 4: (0x28, 0x29, 0x2A, 0x2B), 6: (0x38, 0x39, 0x3A), 7: (0x2F, 0x30, 0x31)}
    for kind, weeks in thresholds.items():
        for week in weeks + (0, 1, 0xFF, 0x80, 0x7F):
            for flag in (0, 1, 0xFF):
                cases.append(call('3B99', (9, 10, week, kind, flag), cal=junk_cells(rng, CAL_OFF, (9, 10), week)))
    for kind in range(0, 12):
        for week in (0x19, 0x1A, 0x29, 0x2A, 0x30, 0x39):
            cases.append(call('3B99', (1, 2, week, kind, 0), cal=junk_cells(rng, CAL_OFF, (1, 2), week)))
    for kind in (3, 4, 6, 7, 1):
        for high in (0x100, 0x200, 0xFF00):
            cases.append(call('3B99', (3 | high, 4 | high, 0x3A | high, kind | high, 1 | high), cal=junk_cells(rng, CAL_OFF, (3, 4), 0x3A)))
    for club_a, club_b in itertools.product((0, 1, 0x7F, 0x80, 0xFF), (0, 1, 0xFF, 0x7F)):
        for off in (0x40, 0xFFFF, 0xFF4F, 0xB1, 0xB0):
            cases.append(call('3B99', (club_a, club_b, 0x10, 6, 0xA), offsets={'cal': off}, cal=junk_cells(rng, off, (club_a, club_b), 0x10)))
    for table in ((1, 2, 0, 2), (0xFF, 0xFE, 0xFD, 0xFC), (0, 0, 0, 0), (0x80, 0x81, 0x82, 0x83), (0xF0, 0xF1, 0xF2, 0xF3)):
        for kind, week in ((6, 0x39), (6, 5)):
            for flag in (0, 0xF, 0x1F):
                cases.append(call('3B99', (5, 6, week, kind, flag), ds={VENUES + i: v for i, v in enumerate(table)}, cal=junk_cells(rng, CAL_OFF, (5, 6), week)))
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
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T452', 'what': 'the calls to the stubbed callees (names and the words read, in order), the answers used and the bytes written by 0AB9:78B7 and 1B55:3B99 run as machine code from the listing bytes',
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
    print(f'T452 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
