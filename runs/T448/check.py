#!/usr/bin/env python3
"""T448: three routines that earlier tasks stubbed, read as machine code: `0AB9:99C4`, `0AB9:9B42` and `1B55:4B4A`: the listing they are run from, the rule the finding states (`model.py`) and the
routines' machine code.

    python3 runs/T448/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions) and the record
    python3 runs/T448/check.py --record      write reserves-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't440_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'reserves-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 200), (2, 200)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
VALUE = {'4B4A': 0xFFFF}       # the routines that answer: the mask of what the callers use (AX: 99C4 pushes and compares the whole word)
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
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


def call(name, args=(), ds=None, ax=0xBEEF, script=None, parent=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), regions by name {index: byte}, `parent` {index in the window of the caller's frame: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'ax': ax, 'script': {k: list(v) for k, v in (script or {}).items()}, 'parent': dict(parent or {})}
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
    parent = bytearray(ORACLE.WINDOW)
    for i, v in spec['parent'].items():
        parent[i] = v
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'parent': bytes(parent), 'ax': spec['ax']}      # the harness writes the far pointers last


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('parent', old['parent'], new['parent'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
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
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['parent'], st['ax'])
    if got.get('error') == 'did not return':
        CACHE[key] = {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'parent': got['parent']}
        CACHE[key] = {'value': got['ax'] & VALUE[name] if name in VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}
    return CACHE[key]


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'parent': bytes(out['parent'])}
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

PARENT, WINDOW = ORACLE.PARENT, ORACLE.WINDOW
CLUB_AT, R_AT = 0x14, 0xE         # the indexes in the window of the caller's club word (`[PARENT + 4]`) and variable r (`[PARENT - 2]`)
CLUBS_OFF, PLAYERS_OFF, EXTRA_OFF = 0x40, 0x20, 0x40      # the offsets the data segment's far pointers hold


def word_(rng):
    return rng.choice([0, 1, 2, 0xFF, 0x100, 0x101, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536), rng.randrange(65536)])


def setw(table, at, value):
    table[at & 0xFFFF], table[(at + 1) & 0xFFFF] = value & 0xFF, value >> 8 & 0xFF


def rec_at(club):
    """The offset in the clubs region of the record of the club (the pointer plus 0x3E * (club - 1))."""
    return (CLUBS_OFF + 0x3E * club - 0x3E) & 0xFFFF


def squad(club, slots, n=None):
    """The club record's bytes: `slots` {slot: player id} (the word at record + 2 * slot - 2), `n` the byte +0x32."""
    out = {}
    for slot, ident in slots.items():
        setw(out, rec_at(club) + 2 * slot - 2, ident)
    if n is not None:
        out[(rec_at(club) + 0x32) & 0xFFFF] = n
    return out


def player(ident, **b):
    """The 8-byte record of a player: `b` {byte index: value} (keys 'b4', 'b6', 'b7' ...), the other bytes untouched (zero)."""
    return {(PLAYERS_OFF + 8 * ident + int(k[1:])) & 0xFFFF: v for k, v in b.items()}


def extra(ident, **b):
    return {(EXTRA_OFF + 15 * ident + int(k[1:])) & 0xFFFF: v for k, v in b.items()}


def window(club, r=None, junk=None):
    """The caller's frame window: the club word at [PARENT + 4], the variable r at [PARENT - 2], `junk` (a Random) fills every other byte."""
    out = {}
    if junk is not None:
        out = {i: junk.randrange(256) for i in range(WINDOW)}
    setw(out, CLUB_AT, club)
    if r is not None:
        setw(out, R_AT, r)
    return out


IDS = [0, 1, 2, 3, 5, 7, 0x1F, 0xFF, 0x100, 0x101, 0x3FF, 0x2000, 0x7FFF, 0x8000, 0xFFFF]
SCORES = [0, 1, 2, 0x10, 0xFF, 0x100, 0x101, 0x7FFF, 0x8000, 0x8001, 0xFFFF]


def clubs_(rng):
    return rng.choice([0, 1, 2, 3, 0x10, 0x3F, 0x40, 0x100, 0x401, rng.randrange(1, 0x40), rng.randrange(65536)])


def group_(rng):
    return rng.choice([0, 0, 1, 1, 2, 3, 13, 14, 0x80, 0xFF, rng.randrange(256)])


def answer_(rng):
    """A scripted AX for a test of AL: zero or not in the low byte, with a stale high byte."""
    return rng.choice([0, 0, 1, 0x100, 0x101, 0xFF00, 0x00FF, word_(rng)])


def random_case(rng, name):
    if name == '99C4':
        club, k = clubs_(rng), rng.choice([1, 2, 3, 11, 12, 13, 14, 15, 0xFF, 0x100, 0x101, 0x8001, rng.randrange(1, 20)])
        ident, other = rng.choice(IDS), rng.choice(IDS)
        best = rng.choice([0, 0, 1, 2, 5, 14, 0xFF, k & 0xFF, rng.randrange(1, 20)])
        group = group_(rng)
        clubs = squad(club, {k: ident, best: other} if best else {k: ident})
        for s in range(1, 6):
            clubs.setdefault((rec_at(club) + 2 * s - 2) & 0xFFFF, rng.randrange(256))
        ds = {(0xD076 + group) & 0xFFFF: best, (0xD076 + (group + 1)) & 0xFFFF: rng.randrange(256)}
        return call(name, (k, PARENT), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]), parent=window(club, junk=rng), players={**player(ident, b7=group, b6=rng.randrange(256)), **player(other, b7=rng.randrange(256))},
                    clubs=clubs, script={'4F89': [answer_(rng)], '4B4A': [rng.choice(SCORES), rng.choice(SCORES)] if rng.random() < .6 else [x := rng.choice(SCORES), x]})
    if name == '9B42':
        club, pool = clubs_(rng), rng.sample(IDS, 5)
        slots = {s: rng.choice(pool) for s in range(1, 21)}
        players = {}
        for ident in pool:
            players.update(player(ident, b6=rng.choice([0, 1, 2, 3, 3, rng.randrange(256)]), b7=rng.choice([0, 1, 2, 3, 3, rng.randrange(256)])))
        return call(name, (PARENT,), ds={}, ax=rng.choice([0xBEEF, 0, 0x1234]), parent=window(club, r=word_(rng), junk=rng), players=players, clubs=squad(club, slots, n=rng.choice([0, 1, 11, 14, 15, 0x20, 0xFF, rng.randrange(256)])),
                    script={'9882': [rng.choice([0, 0, 0, 1, 2, 5, 11, 14, rng.randrange(1, 21), word_(rng)]) for _ in range(11)], '4B4A': [rng.choice(SCORES[:6]) for _ in range(24)],
                            '4F89': [rng.choice([0, 0, 1, 0x100, answer_(rng)]) for _ in range(14)], '4F05': [rng.choice([0, 0, 1, 0x100, answer_(rng)]) for _ in range(14)],
                            '500B': [rng.choice([0, 0, 1, 5, 0x100, word_(rng)]) for _ in range(11)]})
    ident = rng.choice(IDS)
    fitness = rng.choice([0, 1, 0x7F, 0x80, 0xFF, 0x20, 0xE0, rng.randrange(256)])
    form = rng.choice([0, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    ds = {0x1287: rng.choice([1, 2, 3, 0x10, 0x11, 0xFF, rng.randrange(1, 256)])}
    return call(name, (ident, rng.choice([0, 1, 2, 0x100, 0x101, 0xFF00, word_(rng)])), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]),
                players=player(ident, b4=rng.choice([0, 0x3E, 0x3F, 0x40, 0xFF, rng.randrange(256)]), b6=rng.randrange(256), b7=rng.choice([0, 0, 1, 2, 0xFF])), extra=extra(ident, b8=fitness, b6=form, b7=rng.randrange(256), b9=rng.randrange(256)),
                script={'4F89': [answer_(rng) if rng.random() < .3 else 0], '4F05': [answer_(rng)]})


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


S = {1: 0x11, 2: 0x22, 3: 0x33, 4: 0x44}
nm('99C4: 4F89(player) answers 0 and the group has no reserve: the slot k is registered (DS:D076 + group := k), no value is asked', '99C4', (3, PARENT), ds={0xD076 + 4: 0}, parent=window(2),
   clubs=squad(2, S), players=player(0x33, b7=4), script={'4F89': [0]})
nm('99C4: an unavailable player (4F89 answers 1 in AL) is not registered and nothing else is called', '99C4', (3, PARENT), ds={0xD076 + 4: 0}, parent=window(2), clubs=squad(2, S), players=player(0x33, b7=4), script={'4F89': [1]})
nm('99C4: only AL of the 4F89 answer counts (0x100 is available)', '99C4', (3, PARENT), parent=window(2), clubs=squad(2, S), players=player(0x33, b7=4), script={'4F89': [0x100]})
nm('99C4: the group has a reserve in slot 2: the slot\'s value is asked first, then the candidate\'s; a higher candidate takes the group', '99C4', (3, PARENT), ds={0xD076 + 4: 2}, parent=window(2),
   clubs=squad(2, S), players=player(0x33, b7=4), script={'4F89': [0], '4B4A': [5, 6]})
nm('99C4: an equal value does not replace the reserve (the first of equals stays)', '99C4', (3, PARENT), ds={0xD076 + 4: 2}, parent=window(2), clubs=squad(2, S), players=player(0x33, b7=4), script={'4B4A': [6, 6]})
nm('99C4: the values are compared as whole unsigned words (0x8000 is above 0x7FFF)', '99C4', (3, PARENT), ds={0xD076 + 4: 2}, parent=window(2), clubs=squad(2, S), players=player(0x33, b7=4), script={'4B4A': [0x7FFF, 0x8000]})
nm('99C4: the stored slot is the low byte of k (k = 0x103 stores 3)', '99C4', (0x103, PARENT), parent=window(1), clubs=squad(1, {0x103: 0x44}), players=player(0x44, b7=2), script={})
nm('9B42: a starter whose search finds no reserve (9882 answers 0), available (4F89 = 0) and matching (4F05 = 0), not in slot 1 as an outfielder: for each of the 11 slots 9882, 4F89, 4F05 and nothing more', '9B42', (PARENT,), parent=window(2),
   clubs=squad(2, {s: 0x10 + s for s in range(1, 12)}, n=14), players={}, script={})
nm('9B42: the answer r of 9882 is written to the caller\'s variable r (at [F - 2])', '9B42', (PARENT,), parent=window(2, r=0x1234), clubs=squad(2, {s: 0x10 + s for s in range(1, 12)}, n=14), script={'9882': [0] * 11})
nm('9B42: a reserve whose value is above the starter\'s: swap 9A67(i, F), the reserve\'s value asked after the starter\'s', '9B42', (PARENT,), parent=window(3), clubs=squad(3, {**{s: 0x10 + s for s in range(1, 12)}, 13: 0x77}, n=14),
   script={'9882': [13] + [0] * 10, '4B4A': [4, 5]})
nm('9B42: the reserve\'s value is not above (equal) and the starter plays his own group: no swap; then 4F89 and 4F05 are asked', '9B42', (PARENT,), parent=window(3),
   clubs=squad(3, {**{s: 0x10 + s for s in range(1, 12)}, 13: 0x77}, n=14), players={**player(0x11, b6=3, b7=3), **player(0x77, b7=9)}, script={'9882': [13] + [0] * 10, '4B4A': [5, 5]})
nm('9B42: a starter out of his group (b7 != b6) and a reserve of the group he plays (reserve\'s b7 = starter\'s b6): swap although the value is not above', '9B42', (PARENT,), parent=window(3),
   clubs=squad(3, {**{s: 0x10 + s for s in range(1, 12)}, 13: 0x77}, n=14), players={**player(0x11, b6=4, b7=3), **player(0x77, b7=4)}, script={'9882': [13] + [0] * 10, '4B4A': [5, 5]})
nm('9B42: no reserve (r = 0) and an unavailable starter (4F89 = 1): 500B(club record, n, position) answers the replacement, stored in r, swapped if not 0', '9B42', (PARENT,), parent=window(4),
   clubs=squad(4, {s: 0x10 + s for s in range(1, 12)}, n=0x15), players=player(0x11, b6=5, b7=5), script={'9882': [0] * 11, '4F89': [1] + [0] * 10, '500B': [12] + [0] * 10})
nm('9B42: r = 0 and a mismatched starter (4F89 = 0, 4F05 = 1): the same replacement path', '9B42', (PARENT,), parent=window(4), clubs=squad(4, {s: 0x10 + s for s in range(1, 12)}, n=0x15), players=player(0x11, b6=5, b7=5),
   script={'9882': [0] * 11, '4F05': [1] + [0] * 10, '500B': [0] * 11})
nm('9B42: slot 1 holds an outfielder (b7 != 0): the replacement path although available and matching; slot 2 does not', '9B42', (PARENT,), parent=window(4), clubs=squad(4, {s: 0x20 for s in range(1, 12)}, n=0x15),
   players=player(0x20, b6=2, b7=2), script={'9882': [0] * 11, '500B': [7] + [0] * 10})
nm('9B42: slot 1 holds a goalkeeper (b7 = 0) who is available and matching: nothing', '9B42', (PARENT,), parent=window(4), clubs=squad(4, {s: 0x20 for s in range(1, 12)}, n=0x15), players=player(0x20, b6=0, b7=0), script={'9882': [0] * 11})
nm('9B42: a reserve found but not preferred and the starter unavailable: swap with the reserve (r != 0) without asking 500B', '9B42', (PARENT,), parent=window(4),
   clubs=squad(4, {**{s: 0x10 + s for s in range(1, 12)}, 12: 0x66}, n=14), players=player(0x66, b7=1), script={'9882': [12] + [0] * 10, '4B4A': [9, 3], '4F89': [1] + [0] * 10})
nm('4B4A: an unavailable player (4F89 AL != 0): the value 0, nothing else is read', '4B4A', (5, 1), ds={0x1287: 16}, players=player(5, b4=0xFF), extra=extra(5, b8=0x7F), script={'4F89': [1]})
nm('4B4A: the base value is the player\'s byte +4 minus 62 plus the signed fitness (p15[8]) plus the form when below 0x20: 100 - 62 + 5 + 3', '4B4A', (5, 1), players=player(5, b4=100), extra=extra(5, b8=5, b6=3), script={})
nm('4B4A: the fitness byte is signed (0xFB is -5)', '4B4A', (5, 1), players=player(5, b4=100), extra=extra(5, b8=0xFB, b6=3), script={})
nm('4B4A: the form byte is signed (0xFB is -5, below 0x20: subtracted)', '4B4A', (5, 1), players=player(5, b4=100), extra=extra(5, b8=5, b6=0xFB), script={})
nm('4B4A: a form of 0x20 or more is not added; a goalkeeper (group 0) with mode 1 loses value / DS:1287', '4B4A', (5, 1), ds={0x1287: 16}, players=player(5, b4=200, b7=0), extra=extra(5, b8=20, b6=0x20), script={})
nm('4B4A: the same goalkeeper with mode 0 gains 0x10 instead', '4B4A', (5, 0), ds={0x1287: 16}, players=player(5, b4=200, b7=0), extra=extra(5, b8=20, b6=0x20), script={})
nm('4B4A: an outfielder (group 1) with a form of 0x20 or more: neither', '4B4A', (5, 1), ds={0x1287: 16}, players=player(5, b4=200, b7=1), extra=extra(5, b8=20, b6=0x20), script={})
nm('4B4A: only the low byte of the mode counts (0x100 is 0: the goalkeeper gains 0x10)', '4B4A', (5, 0x100), ds={0x1287: 16}, players=player(5, b4=200, b7=0), extra=extra(5, b8=20, b6=0x40), script={})
nm('4B4A: the value is clamped above to 0x100 and below to 0', '4B4A', (5, 1), players=player(5, b4=0xFF), extra=extra(5, b8=0x7F, b6=0x1F), script={})
nm('4B4A: a negative value is 0', '4B4A', (5, 1), players=player(5, b4=0), extra=extra(5, b8=0x80, b6=0x80), script={})
nm('4B4A: a mismatched player (4F05 AL != 0) has the value halved', '4B4A', (5, 1), players=player(5, b4=100), extra=extra(5, b8=5, b6=3), script={'4F05': [1]})
nm('4B4A: a negative value of a goalkeeper (-5 / 16, truncated toward zero or not) ends at 0 after the clamp', '4B4A', (5, 1), ds={0x1287: 16}, players=player(5, b4=0x3E, b7=0), extra=extra(5, b8=0xFB, b6=0x20), script={})


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(20):
            cases.append(random_case(rng, name))
    # 4B4A: the form and the fitness bytes, the goalkeeper's divisor and the mode
    for k, (fitness, form) in enumerate((f, g) for f in (0, 1, 0x7F, 0x80, 0xFF) for g in (0, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF)):
        for group, mode in ((0, 0), (0, 1), (1, 1)):
            cases.append(call('4B4A', (9, mode), ds={0x1287: 0x10}, players=player(9, b4=(0xFF, 0x3E, 0x80)[k % 3], b7=group), extra=extra(9, b8=fitness, b6=form), script={'4F05': [k % 2]}))
    for b4, fitness in ((61, 0), (62, 0), (63, 0), (190, 127), (191, 127), (192, 127), (0, 0x80), (0xFF, 0x7F), (0x3E, 0xFF), (0x3F, 0xFF)):
        for answer in (0, 1):
            cases.append(call('4B4A', (4, 1), players=player(4, b4=b4, b7=1), extra=extra(4, b8=fitness, b6=0), script={'4F05': [answer]}))
    for divisor in (1, 2, 3, 15, 16, 17, 0x80, 0xFF):
        for b4, fitness in ((0xFF, 0x7F), (0x80, 0), (0x30, 0), (0x3E, 0xF0), (0x20, 0x80)):
            cases.append(call('4B4A', (2, 0xFF01), ds={0x1287: divisor}, players=player(2, b4=b4, b7=0), extra=extra(2, b8=fitness, b6=0x30), script={}))
    for mode in (0, 1, 2, 0xFF, 0x100, 0x101, 0xFF00, 0xFFFF):
        cases.append(call('4B4A', (6, mode), ds={0x1287: 4}, players=player(6, b4=0xC0, b7=0), extra=extra(6, b8=0x10, b6=0x50), script={}))
    for ident in (0, 1, 0x1FFF, 0x2000, 0x2001, 0x7FFF, 0x8000, 0xFFFF):
        cases.append(call('4B4A', (ident, 1), ds={0x1287: 8}, players=player(ident, b4=0xA0, b7=0), extra=extra(ident, b8=0x20, b6=0x40), script={}))
    for answer in (0, 1, 0xFF, 0x100, 0x101, 0xFF00, 0xFFFF):
        cases.append(call('4B4A', (3, 1), players=player(3, b4=100), extra=extra(3, b8=0x10, b6=0), script={'4F89': [answer], '4F05': [answer]}))
    # 99C4: the values compared, the stored slot, the club and the slot arguments
    for first, second in ((0, 0), (0, 1), (1, 0), (0xFF, 0x100), (0x100, 0xFF), (0x7FFF, 0x8000), (0x8000, 0x7FFF), (0xFFFF, 0), (0, 0xFFFF), (0xFFFF, 0xFFFF)):
        cases.append(call('99C4', (4, PARENT), ds={0xD076 + 2: 3}, parent=window(1), clubs=squad(1, {4: 0x20, 3: 0x21}), players=player(0x20, b7=2), script={'4B4A': [first, second]}))
    for k in (1, 2, 0xFF, 0x100, 0x101, 0x8000, 0xFFFF):
        for best in (0, 1, 0xFF):
            cases.append(call('99C4', (k, PARENT), ds={0xD076 + 5: best}, parent=window(2), clubs=squad(2, {k: 0x30, best: 0x31} if best else {k: 0x30}), players=player(0x30, b7=5), script={'4B4A': [3, 4]}))
    for club in (0, 1, 2, 0x3F, 0x40, 0x100, 0x3E0, 0x401, 0x8000, 0xFFFF):
        cases.append(call('99C4', (2, PARENT), ds={0xD076 + 1: 0}, parent=window(club), clubs=squad(club, {2: 0x40}), players=player(0x40, b7=1), script={}))
    for group in (0, 1, 13, 14, 0x7F, 0x80, 0xFE, 0xFF):
        for best in (0, 7):
            cases.append(call('99C4', (6, PARENT), ds={0xD076 + group: best}, parent=window(1), clubs=squad(1, {6: 0x30, 7: 0x31}), players=player(0x30, b7=group), script={'4B4A': [1, 2]}))
    for answer in (0, 1, 0x100, 0x101, 0xFF00, 0xFFFF):
        cases.append(call('99C4', (6, PARENT), parent=window(1), clubs=squad(1, {6: 0x30}), players=player(0x30, b7=3), script={'4F89': [answer]}))
    # 9B42: the answers of 9882 and of the values, the groups of the starters, the first slot
    base = {s: 0x10 + s for s in range(1, 12)}
    for r in (0, 1, 2, 11, 12, 13, 0x20, 0xFF, 0x100, 0x8000, 0xFFFF):
        for first, second in ((3, 4), (4, 4), (5, 4), (0, 0xFFFF), (0xFFFF, 0)):
            cases.append(call('9B42', (PARENT,), parent=window(2, r=0x5555), clubs=squad(2, {**base, r: 0x70} if 0 < r < 0x100 else base, n=14), players={**player(0x11, b6=1, b7=2), **player(0x70, b7=1)},
                              script={'9882': [r] + [0] * 10, '4B4A': [first, second]}))
    for b6, b7, rb7 in ((1, 1, 1), (1, 2, 1), (1, 2, 2), (2, 1, 1), (0, 0, 0), (0, 1, 0), (0xFF, 0xFF, 0xFF), (3, 4, 3), (3, 4, 4)):
        cases.append(call('9B42', (PARENT,), parent=window(2), clubs=squad(2, {**base, 12: 0x70}, n=14), players={**player(0x11, b6=b6, b7=b7), **player(0x70, b7=rb7)}, script={'9882': [12] + [0] * 10, '4B4A': [2, 2]}))
    for a89, a05, r_ in itertools.product((0, 1), (0, 1), (0, 6)):
        for slot1 in (0, 1):
            cases.append(call('9B42', (PARENT,), parent=window(3), clubs=squad(3, {s: 0x20 for s in range(1, 12)}, n=0x15), players=player(0x20, b6=slot1, b7=slot1),
                              script={'9882': [r_] + [0] * 10, '4B4A': [1, 1] * 11, '4F89': [a89] * 11, '4F05': [a05] * 11, '500B': [4, 0] * 5 + [4]}))
    for n in (0, 1, 0x20, 0xFF):
        for answer in (0, 1, 0xFFFF):
            cases.append(call('9B42', (PARENT,), parent=window(5, r=0xAAAA), clubs=squad(5, base, n=n), players=player(0x11, b6=7, b7=7), script={'9882': [0] * 11, '4F89': [1] * 11, '500B': [answer] * 11}))
    for club in (0, 1, 2, 0x3F, 0x100, 0x401, 0x8000, 0xFFFF):
        cases.append(call('9B42', (PARENT,), parent=window(club), clubs=squad(club, base, n=0x14), players=player(0x15, b6=2, b7=2), script={'9882': [3, 0, 5] + [0] * 8, '4B4A': [1, 2, 3, 3], '4F89': [0, 1] * 5}))
    for ident in (0, 1, 0x1FFF, 0x2000, 0x7FFF, 0x8000, 0xFFFF):
        cases.append(call('9B42', (PARENT,), parent=window(2), clubs=squad(2, {s: ident for s in range(1, 12)}, n=14), players=player(ident, b6=1, b7=0), script={'9882': [0] * 11, '4F89': [0] * 11, '4F05': [0] * 11}))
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
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T448', 'what': 'the calls to the stubbed callees (names and the words read, in order), the answers used and the bytes written by 0AB9:99C4, 0AB9:9B42 and 1B55:4B4A run as machine code from the listing bytes',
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
    print(f'T448 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
