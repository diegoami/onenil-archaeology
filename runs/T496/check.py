#!/usr/bin/env python3
"""T496: three routines of the squad screen read as machine code: `1B55:5A60` (the screen that follows `5975`: F274), `1B55:5B3C` (the scan for a free player row: F156) and `1B55:5E79` (the generator of a new player for a club:
F172, F462): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee a stub with scripted answers).

    python3 runs/T496/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named
                                             calls, on seeded random states and on the boundary calls (the value, the calls, the data segment, the regions, the stack), the instructions the cases
                                             execute and the record
    python3 runs/T496/check.py --record      write squad-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't496_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'squad-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = {'5A60': [(1, 110), (2, 110)], '5B3C': [(1, 70), (2, 70)], '5E79': [(1, 230), (2, 230), (3, 230)]}       # {routine: [(seed, calls)]}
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
    """The frame pointer of the routine at its entry (the call pushes the return address and `enter` the old bp)."""
    far, nargs = ORACLE.ENTRIES[name][2], ORACLE.ENTRIES[name][3]
    return START - 2 * nargs - (4 if far else 2) - 2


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
    return {'ds': bytes(ORACLE.with_pointers(ds, spec['offsets'])), 'regions': regions, 'ss': bytes(ss), 'ax': spec['ax'], 'dx': ORACLE.DX0}      # the harness writes the far pointers last


def live(name, args):
    """The stack bytes that are compared: from the bottom of the routine's frame up, but the saved bp and the return address (the callees' calls write below the frame: their return addresses and the words they
    are pushed)."""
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
NEVER = {'value': None, 'calls': [], 'balanced': None, 'diff': {}}          # a routine that does not return in the instructions it may take (the loop of `7432` that no club ends)


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [AX, DX], None for a routine that does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'], spec['offsets'], st['ax'], spec['steps'])
    if got.get('error') == 'did not return':
        CACHE[key] = NEVER
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'ss': bytes(got['ss'])}
        value = [got['ax'], got['dx']] if got['fault'] is None else ['fault', got['fault']]
        CACHE[key] = {'value': value, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new, name, args)}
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
OFF = {key: ORACLE.POINTERS[key][2] for key in ORACLE.POINTERS}    # the offsets they hold by default
BYTES = [0, 1, 2, 3, 4, 5, 7, 8, 9, 0x7E, 0x7F, 0x80, 0x81, 0xFE, 0xFF]
EVEN = [0, 2, 0x80, 0x8000, 0xFFC2, 0xFFF0, 0xFFF8, 0xFFFE, 0x7FFE, 0x1234, 0xFF00]          # the offsets of tables whose words are read or written: even, so that no word is across the end of the region
STUB_ANSWERS = [0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x1234, 0x7FFF, 0x8000, 0xFF01, 0xFFFF]
LOW_ZERO = [0, 0x100, 0x5500, 0xFF00, 0x1200]          # answers whose low byte is 0
LOW_SET = [1, 0xFF, 0x101, 0x1234, 0x5501, 0x80, 0xFFFF]      # answers whose low byte is not 0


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


def pick(rng, values, extra=256):
    return rng.choice(values + [rng.randrange(extra)])


def word_pick(rng, values):
    return rng.choice(values + [rng.randrange(65536)])


def answers(rng, count, values=STUB_ANSWERS):
    return [word_pick(rng, values) for _ in range(count)]


# ---- 5A60: the squad screen

DRAWN = (0x8708, 0xE)       # the 14 line bytes `DS:8708`
POINTER_CELLS = (0xDD58, 8)  # the two far pointers `DS:DD58` and `DS:DD5C` (the foot and the frame)


def screen_state(rng, asks=None, asked=None, keys=None, key0=0, choice0=3, passes=4, lines=None, title=None):
    """The state of a call of `5A60(flag)`: the answers of the helper `59C1` (`asks`), of the question `0098` (`asked`), the 14 line bytes and the two far pointers of the data segment (junk), the byte `DS:DE88` before the first
    key read (`key0`) and the byte `DS:12E0` (`choice0`); the key reads `keys` (a tuple (AX, the key byte, the choice byte) sets the two bytes of the data segment, a number does not); the other stubs have `passes` of 20 answers."""
    ds = {}
    for k in range(DRAWN[1]):
        ds[DRAWN[0] + k] = rng.randrange(1, 256)
    for k in range(POINTER_CELLS[1]):
        ds[POINTER_CELLS[0] + k] = rng.randrange(1, 256)
    ds[0xDE88] = key0
    ds[0x12E0] = choice0
    script = {name: answers(rng, 2 + passes * count) for name, count in (('1B55:59C1', 1), ('232A:052F', 1), ('232A:041B', 14), ('232A:0203', 1), ('26C9:0A12', 1), ('232A:099B', 1))}
    script['1B55:59C1'] = list(asks) if asks is not None else answers(rng, 3)
    script['232A:0098'] = list(asked) if asked is not None else [rng.choice(LOW_ZERO)] + answers(rng, 2)
    script['232A:0EC4'] = list(keys) if keys is not None else []
    if lines is not None:
        script['232A:041B'] = list(lines)
    if title is not None:
        script['232A:052F'] = list(title)
    return dict(ds=ds, script=script)


def case_5a60(rng):
    flag = rng.choice([0, 0, 1, 0x100, 0x1234, 0xFF, 0xFFFF, rng.randrange(65536)])
    key = rng.choice([1, 2, 2])
    redraws = [(word_pick(rng, STUB_ANSWERS), rng.choice([0, 3, 0x80, 0xFF, rng.randrange(256)]), rng.randrange(256)) for _ in range(rng.choice([0, 0, 1, 2, 3]))]
    ending = [(word_pick(rng, STUB_ANSWERS), key, rng.choice([0, 1, 2, 5, 0x80, 0xFF, rng.randrange(256)]))]
    mode = rng.random()
    keys = redraws + ending if mode < .75 else (redraws + [word_pick(rng, STUB_ANSWERS)] if mode < .85 else redraws[:1])
    asked = [rng.choice(LOW_SET if rng.random() < .2 else LOW_ZERO)] + answers(rng, 2)
    return call('5A60', (flag,), ax=rng.choice([0xBEEF, 0, 0x1234, 0xFFFF]), junk=rng.randrange(1000),
                **screen_state(rng, asks=answers(rng, 3, LOW_ZERO + LOW_SET), asked=asked, keys=keys, key0=rng.choice([0, 1, 2, 3, 0xFF]), choice0=rng.choice([0, 1, 5, 0xFF, rng.randrange(256)])))


# ---- 5B3C: the scan for a free player row

def scan_path(start, count):
    """The positions the scan reads from `start` on (the routine's own rule: up by one, back to 0xDC1 above 0xF50)."""
    out = []
    p = start
    for _ in range(count):
        out.append(p)
        p = (p + 1) & 0xFFFF
        if p > 0xF50:
            p = 0xDC1
    return out


def row_state(rng, draw, hit, off8=OFF['rows8'], never=False):
    """The state of a call of `5B3C()`: the answer of the draw (`draw`), the row of each position the scan reads before the `hit`-th has a byte 0 that is not 0, the `hit`-th has 0 (junk in its other bytes);
    `never`: every row of the positions 0xDC1 to 0xF50 has a byte 0 that is not 0."""
    rows8 = {}
    start = (draw + 0xDC0) & 0xFFFF
    if never:
        for p in range(0xDC1, 0xF51):
            junk(rng, rows8, off8 + 8 * p, 0, 8)
        put(rows8, off8 + 8 * start, rng.randrange(1, 256))
    else:
        path = scan_path(start, hit + 1)
        for p in path[:hit]:
            junk(rng, rows8, off8 + 8 * p, 0, 8)
        junk(rng, rows8, off8 + 8 * path[hit], 1, 8)
        put(rows8, off8 + 8 * path[hit], 0)
    return dict(rows8=rows8, offsets={'rows8': off8}, script={'232A:076D': [draw]})


def case_5b3c(rng):
    draw = rng.choice([0, 1, 0x18F, 0x190, 0x191, 0x2000, 0xF240, 0xF241, 0xFFFF, 0x7FFF, 0x8000, 0xF000, rng.randrange(0x190), rng.randrange(65536)])
    hit = rng.choice([0, 0, 1, 2, 5, 40, 399, 400, 401, rng.randrange(450)])
    return call('5B3C', (), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000), steps=60000, **row_state(rng, draw, hit, off8=rng.choice(EVEN)))


# ---- 5E79: the generator of a new player

def gen_state(rng, m, club, slot, kind=5, club_of=7, menu=0, screen=None, randoms=None, table=None, found=0, check=None, owner=0, rank=0, near=(1, 2), cls=0x41, tier=0x33, word=0x0100, health=0x41, counter=0x20,
              offsets=None, rating_cell=0x77, extra=None, others=None, bonus=None):
    """The state of a call of `5E79(m, club)`: the answers of the stubs (`menu` `5CFB`, `screen` `5A60` (the default: the kind `kind`), `slot` `5B3C`, `randoms` the draws `076D` in order, `found` the position `0BFE` finds, `check` `4E81`,
    `owner` `1B8E`, `cls` `5E5C`, `near` the two answers of `5CA9`, `rank` `0D1C`), the manager's club (`club_of`, the byte `DS:DCB9 + m`), the table cells `table` {draw: byte} (`DS:0DA6 + 14 * kind + draw`), and junk
    in every cell the routine reads or writes: the player's rows (the position bytes `health` +4), the club's record (the byte +7 below the next record `tier`, the word +0x10 below it `word`, the counter +0xC below it `counter`), the cells of
    the tables (`rating_cell` the byte of the 4-byte entry), the data segment's own cells."""
    offs = {**{k: OFF[k] for k in ('rows8', 'rows15', 'club62', 'rec', 'b6', 'ae', 'aa', 'c8')}, **(offsets or {})}
    script = {'1B55:5CFB': [menu], '1B55:5A60': [kind if screen is None else screen], '1B55:5B3C': [slot], '232A:076D': list(randoms or []), '26C9:0BFE': [found], '1B55:4E81': list(check or []), '1B55:1B8E': [owner],
              '1B55:5E5C': [cls], '1B55:5CA9': list(near), '24BC:0D1C': [rank]}
    script.update({k: list(v) for k, v in (others or {}).items()})
    ds, rows8, rows15, club62, rec, b6, ae, aa, c8 = {}, {}, {}, {}, {}, {}, {}, {}, {}
    junk(rng, ds, 0xD684, 0, 2)
    put(ds, 0xDCB9 + m, club_of)
    k = sext8(kind)
    for draw, byte in (table or {}).items():
        put(ds, 0xDA6 + 14 * k + draw, byte)
    put(ds, 0x130A + sext8(tier), rng.randrange(1, 256))
    at8 = offs['rows8'] + 8 * slot
    junk(rng, rows8, at8, 0, 8)
    put(rows8, at8 + 4, health)
    junk(rng, rows15, offs['rows15'] + 15 * slot, 0, 15)
    base = offs['club62'] + 0x3E * club
    junk(rng, club62, base - 0x10, 0, 0x10)
    putw(club62, base - 0x10, word)
    put(club62, base - 0xC, counter)
    if bonus is not None:
        put(club62, base - 0xB, bonus)
    junk(rng, club62, offs['club62'] + 0x3E * (club & 0xFF) - 7, 0, 7)
    put(club62, offs['club62'] + 0x3E * (club & 0xFF) - 7, tier)
    junk(rng, rec, offs['rec'] + 0x28 * m + 0x28, 0, 0x30)
    junk(rng, b6, offs['b6'] + club_of - 2, 0, 3)
    junk(rng, ae, offs['ae'] + slot, 0, 2)
    junk(rng, aa, offs['aa'] + slot, 0, 2)
    junk(rng, c8, offs['c8'] + (word << 2), 0, 4)
    put(c8, offs['c8'] + (word << 2) + 2, rating_cell)
    for key, value in (extra or {}).items():
        {'ds': ds, 'rows8': rows8, 'rows15': rows15, 'club62': club62, 'rec': rec}[key].update(value)
    return dict(ds=ds, rows8=rows8, rows15=rows15, club62=club62, rec=rec, b6=b6, ae=ae, aa=aa, c8=c8, offsets=offs, script=script)


def case_5e79(rng):
    m = word_pick(rng, [1, 2, 1, 2, 0, 3, 0x10, 0x1C72, 0x7FFF, 0x8000, 0xFFFF])
    club = word_pick(rng, [1, 2, 5, 0x30, 0xB0, 0xFF, 0x100, 0x101, 0x1234, 0xFFFF, 0])
    slot = word_pick(rng, [0, 1, 0xDC1, 0xDC2, 0xF50, 0x1000, 0x1FFF, 0x2000, 0x2001, 0x8000, 0xFFFF])
    low = rng.random()
    kind = rng.choice([0, 0, 1, 2, 3, 5, 0x7F, 0x80, 0xFE, rng.randrange(1, 255)])
    menu = rng.choice(LOW_SET) if low < .1 else rng.choice(LOW_ZERO)
    screen = (kind | rng.choice([0, 0x100, 0x5500, 0xFF00])) if low >= .2 else 0xFF | rng.choice([0, 0x100, 0x5500])
    found = word_pick(rng, [0, 0, 1, 2, 3, 4, 5, 0x100, 0xFFFF])
    top = word_pick(rng, [0, 1, 4, 5, 0x77, 0x76, 0xF7, 0xF6, 0x1F7, 0xFFF7])
    limit = (top + 9) & 0xFF
    loop = [rng.choice([0, 0, 1, 2, 5, 0xC, 0xD, 0x7FFF, 0xFFFF, rng.randrange(14)]) for _ in range(rng.randrange(1, 7))]
    rest = answers(rng, 12, [0, 1, 2, 0x10, 0x7FB0, 0x7FB1, 0xFFB0, 0xFFB1, 0xFFB2, 0xB0, 0xB1])
    randoms = [top] + loop + rest
    table = {d: rng.choice([max(limit - 1, 0), limit, (limit + 1) & 0xFF, 0, 0xFF, 0x7F, 0x80, rng.randrange(256)]) for d in loop}
    table[0] = 0xFF
    expect = 1 if found > 3 else 0
    check = [rng.choice(LOW_ZERO + LOW_SET) for _ in range(rng.randrange(4))] + [expect | rng.choice([0, 0x100, 0x5500])]
    return call('5E79', (m, club), ax=rng.choice([0xBEEF, 0, 0x1234]), junk=rng.randrange(1000),
                **gen_state(rng, m, club, slot, kind, club_of=rng.choice([0, 1, 7, 0x30, 0xFF, rng.randrange(256)]), menu=menu, screen=screen, randoms=randoms, table=table, found=found, check=check,
                            owner=rng.choice(LOW_ZERO + LOW_SET), rank=rng.choice(LOW_ZERO + LOW_SET), near=[word_pick(rng, [0, 1, 2, 3, 7, 0x4000, 0x8000, 0xFFFF]), word_pick(rng, [0, 1, 2, 3, 7, 0x4000, 0x8000, 0xFFFF])],
                            cls=rng.randrange(65536), tier=rng.choice(BYTES + [rng.randrange(256)]), word=word_pick(rng, [0, 1, 2, 0x100, 0x3FFF, 0x4000, 0x8000, 0xFFFF]), health=rng.choice(BYTES + [rng.randrange(256)]),
                            counter=rng.choice([0, 1, 0xFE, 0xFF, rng.randrange(256)]), rating_cell=rng.randrange(256),
                            offsets={k: pick(rng, EVEN, 65536) & 0xFFFE for k in ('rows8', 'rows15', 'club62', 'rec', 'b6', 'ae', 'aa', 'c8') if rng.random() < .5}))


CASES = {'5A60': case_5a60, '5B3C': case_5b3c, '5E79': case_5e79}


def random_case(rng, name):
    return CASES[name](rng)


# ---------------------------------------------------------------- the named calls

NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


# ---- 5A60

def na(claim, flag=1, seed=5, ax=0xBEEF, steps=None, **kw):
    """`5A60(flag)`: the defaults: the helper answers 0, the question's first answer 0, the key read (0x1234, key 1, choice 5)."""
    rng = random.Random(seed)
    kw.setdefault('asks', [0])
    kw.setdefault('asked', [0])
    kw.setdefault('keys', [(0x1234, 1, 5)])
    nm(claim, '5A60', (flag,), ax=ax, steps=steps, **screen_state(rng, **kw))


na('5A60: the flag 0: no call to the helper `59C1`; the word `0098` is pushed is the entry AX with its low byte 0 (0xBE00), then `cs` and 0x5A31 (the text); the key byte 1 leaves the screen with AL 0xFF and AH of the last answer (0x12); DX untouched', flag=0)
na('5A60: a nonzero flag asks `59C1(bp)` first; its answer 0 gives the low byte 0: `0098(0, cs, 0x5A31)`', flag=1, asks=[0])
na('5A60: the helper\'s answer 0x0001 gives the low byte 1 (the word pushed is 1: its high byte is the answer\'s, 0, not the entry AX\'s)', asks=[1])
na('5A60: ... any nonzero low byte is 1: 0x5580 pushes 0x5501', asks=[0x5580])
na('5A60: ... the answer\'s high byte is the word\'s high byte: 0x0100 pushes 0x0100', asks=[0x0100])
na('5A60: the flag is a byte: 0x0100 asks nothing (as 0)', flag=0x0100)
na('5A60: the flag\'s low byte 0xFF asks the helper', flag=0xFF)
na('5A60: `0098` answers a low byte that is not 0: the screen is left at once with AL 0xFF (AH the answer\'s: 0x56), no title, no line, no key read', asked=[0x5601])
na('5A60: ... only the low byte counts: 0x0100 draws the screen', asked=[0x0100])
na('5A60: the screen: the title `052F(ds, 0x145E, ds, 0xDD5C)` once, then `052F(ds, 0x136A, ds, 0xDD5C)`, the 14 lines `041B(byte of DS:8708 + i with the AH of the last answer, ds, 0x8724 + 19 i, i + 5, 0x3C, ds, 0xDD5C)`, the frame `0203(DS:12E0 + 4, 0x3B, 0x14)`, the foot `0A12` with the two far pointers, `099B`, the key read `0EC4(ds, 0x12E0, 0xE)`')
na('5A60: the key byte 2 gives the line `DS:12E0` less one: the key read leaves the choice 5, AL = 4', keys=[(0x1234, 2, 5)])
na('5A60: ... the choice 0: AX 0xFFFF (the 16-bit decrement)', keys=[(0x1234, 2, 0)])
na('5A60: ... the choice 1: 0 (AH 0)', keys=[(0x1234, 2, 1)])
na('5A60: ... the choice 0x80 is not signed: 0x7F', keys=[(0x1234, 2, 0x80)])
na('5A60: the key byte 0 redraws: the title `136A` again (not `145E`) and the 14 lines; the frame\'s first argument is the choice the key read left plus 4', keys=[(0x1234, 0, 9), (0xFF00, 1, 6)])
na('5A60: a key byte of 3 or 0xFF redraws too (only 1 and 2 end the screen)', keys=[(0x1234, 3, 9), (0xFF00, 0xFF, 6), (0x0102, 2, 3)])
na('5A60: the key read\'s answer is a number (no effect on the bytes): the key byte stays as it was (0): the screen redraws until the answers end and then never ends', keys=[0x1234, 0x5555], steps=40000)
na('5A60: ... the byte `DS:DE88` already 1 and no key read\'s effect: the screen ends after one pass', keys=[7], key0=1)
na('5A60: ... already 2: it ends with the line `DS:12E0` less one (the choice byte 7: 6)', keys=[7], key0=2, choice0=7)
na('5A60: ... 3 and no more effect: it never ends', keys=[], key0=3, steps=40000)
na('5A60: the key byte 1 with the choice 0xFF in the byte `12E0` leaves AL 0xFF without reading the choice', keys=[(0x00FF, 1, 0xFF)])
na('5A60: the AX the lines are pushed with: the first line has AH 0 (`xor ax, ax` after the title: the title\'s answer 0x7700 is not used), the others the high byte of the previous line\'s answer (`041B`: 0x0100, 0x0200 ...)', title=[0x1111, 0x7700], lines=[0x0100 * k for k in range(1, 15)])


# ---- 5B3C

def nr(claim, draw, hit=0, seed=5, **kw):
    nm(claim, '5B3C', (), **row_state(random.Random(seed), draw, hit, **kw))


nr('5B3C: the draw `076D(0x190)` answered 0: the scan starts at the position 0xDC0 (the draw + 0xDC0): its row has the byte 0 = 0: the answer is 0xDC0 and DX is untouched', 0)
nr('5B3C: ... a row with the byte 0 not 0 is skipped (junk in all its bytes): the third row read is free: 0xDC2', 0, hit=2)
nr('5B3C: ... a row whose byte 0 is 0 and others are not is free', 5, hit=0)
nr('5B3C: the draw 0x18F: the position 0xF4F; 0x190: 0xF50 is read (the last position of the cycle)', 0x190)
nr('5B3C: the position 0xF50 not free: the next is not 0xF51 but 0xDC1: the answer 0xDC1 (the row of 0xDC0 is never read again)', 0x190, hit=1)
nr('5B3C: the draw 0x191: the first position read is 0xF51 itself (over the limit): it is free here', 0x191, hit=0)
nr('5B3C: ... not free: the next is 0xDC1', 0x191, hit=1)
nr('5B3C: ... and then the cycle 0xDC1 ... 0xF50 goes on: the 4th row of it', 0x191, hit=4)
nr('5B3C: the draw 0xF23F: the position 0xFFFF; not free: the next is 0 (the position is a 16-bit word, 0 is under 0xF50: it is read)', 0xF23F, hit=1)
nr('5B3C: ... the 3rd position read from 0xFFFF is 2', 0xF23F, hit=3)
nr('5B3C: the draw 0xF240: the position 0 (0xFFFF + 1), the row at offset 0; a draw is a word', 0xF240, hit=0)
nr('5B3C: the row of the position is 8 * position on 16 bits: the position 0x2000 is the row at the pointer', 0x1240, hit=0)
nr('5B3C: ... and the position 0x2001 the row after it', 0x1241, hit=0)
nr('5B3C: the row\'s offset wraps in its segment (the pointer at 0xFFF0)', 0, hit=3, off8=0xFFF0)
nr('5B3C: no row of the positions 0xDC1 to 0xF50 is free: the scan never ends', 0, never=True)
nr('5B3C: ... the row of the first position 0xDC0 is free but it is never read again: the scan from 0xDC1 never ends', 1, never=True)
nr('5B3C: ... from 0xF51 never ends', 0x191, never=True)


# ---- 5E79

def n9(claim, m=1, club=5, slot=0xDC5, kind=5, seed=5, **kw):
    """`5E79(m, club)` with the answers: the draw (top 4: the limit 13), the loop's draw 0xC (the table's cell 0xFF), the byte +5 0x12, the byte +1 1, the rating draws 0x20 and 0x30, the health draw 3; the stubs answer 0 otherwise."""
    kw.setdefault('randoms', [4, 0xC, 0x12, 1, 0x20, 0x30, 3])
    kw.setdefault('table', {0xC: 0xFF})
    steps = kw.pop('steps', None)
    nm(claim, '5E79', (m, club), steps=steps, **gen_state(random.Random(seed), m, club, slot, kind, **kw))


n9('5E79: the answer 0 of the menu `5CFB(m)`: it goes on: the calls `5CFB(m)`, `5A60(1)`, `5B3C()`, `076D(5)`, `0C6F(ss, bp - 0x10C, kind)`, `0BFE(ss, bp - 0x10C, ds, 0xD9A)`, `076D(0xD)`, `1B8E(the manager\'s club)`, `5E5C()`, the two `0222` wipes, `5CA9`, `076D(0x10)`, `076D(3)`, `535B(slot)`, `0D1C(the club\'s byte)`, the rating draws, `5284(slot)`, `076D(health / 2)`, `5C2F(slot)`, `53FB(slot)`; AX is the slot and DX the remainder of the rating')
n9('5E79: a nonzero low byte of the menu\'s answer leaves at once: AX is the answer, DX untouched, `DS:D684` cleared (the word the routine clears first), nothing else is called or written', menu=0x0001)
n9('5E79: ... only the low byte: 0x0100 goes on', menu=0x0100)
n9('5E79: ... 0xFF00 | 0x80', menu=0xFF80)
n9('5E79: the screen\'s answer with the low byte 0xFF leaves after `5A60(1)`: AX is the whole answer, no `5B3C` call, the byte [bp - 7] 0xFF', screen=0x12FF)
n9('5E79: ... 0xFE is a kind (-2): it goes on', kind=0xFE, table={0xC: 0xFF})
n9('5E79: the kind 0 (the screen\'s answer 0x0100): no loop: no `076D(5)`, `0C6F`, `0BFE`, `076D(0xD)`; the byte +7 is 0 and +1 is 0x11, no `076D(3)`', kind=0, screen=0x0100, randoms=[0x12, 0x20, 0x30, 3])
n9('5E79: the word pushed to `0C6F` has the high byte of the draw + 9 (0x01F7 + 9 = 0x200: the limit 0) and the kind as the low byte', randoms=[0x1F7, 0xC, 0x12, 1, 0x20, 0x30, 3])
n9('5E79: the limit is a signed byte: the draw 0x77 gives 0x80 (-128): the table\'s byte 0 is not under it: the draw is taken', randoms=[0x77, 0xC, 0x12, 1, 0x20, 0x30, 3], table={0xC: 0})
n9('5E79: ... the limit 0x7F: the byte 0x7F is taken, 0x7E is not (the draws 0xB then 0xC)', randoms=[0x76, 0xB, 0xC, 0x12, 1, 0x20, 0x30, 3], table={0xB: 0x7E, 0xC: 0x7F})
n9('5E79: ... the limit 13: the byte 12 is not taken (the draws 0xB then 0xC), 13 is', randoms=[4, 0xB, 0xC, 0x12, 1, 0x20, 0x30, 3], table={0xB: 12, 0xC: 13})
n9('5E79: the limit 0: the byte 0 is taken', randoms=[0xF7, 0xC, 0x12, 1, 0x20, 0x30, 3], table={0xC: 0})
n9('5E79: the table row is of the signed kind: the kind 0x80 (-128) reads `DS:0DA6 - 128 * 14 + draw`', kind=0x80, table={0xC: 0xFF})
n9('5E79: the table row of the kind 2: `DS:0DA6 + 28 + draw`, the draw is a word (0xFFFF reads 14 * 2 - 1 + 0xDA6)', kind=2, randoms=[4, 0xFFFF, 0x12, 1, 0x20, 0x30, 3], table={0xFFFF: 0xFF})
n9('5E79: a position found by `0BFE` of 0: no `4E81` call: the first taken draw is the kind', found=0)
n9('5E79: a position 1, 2 or 3: `4E81(slot)` is asked and must answer 0 (low byte): it does: the draw is taken', found=2, check=[0])
n9('5E79: ... answering 1 the draw is not taken: another draw (the 0xD again, here 0x5 whose byte is 0xFF)', found=2, check=[1, 0], randoms=[4, 0xC, 5, 0x12, 1, 0x20, 0x30, 3], table={0xC: 0xFF, 5: 0xFF})
n9('5E79: ... the answer 0x0100 is 0: taken', found=3, check=[0x0100])
n9('5E79: a position over 3 (4) needs the answer 1: 0 is not taken', found=4, check=[0, 1], randoms=[4, 0xC, 5, 0x12, 1, 0x20, 0x30, 3], table={0xC: 0xFF, 5: 0xFF})
n9('5E79: ... 0x0001 | 0x0100: 1 in the low byte: taken', found=4, check=[0x0101])
n9('5E79: ... 0xFF is not 1: not taken; then 1', found=4, check=[0xFF, 1], randoms=[4, 0xC, 5, 0x12, 1, 0x20, 0x30, 3], table={0xC: 0xFF, 5: 0xFF})
n9('5E79: the position 0x100 (nonzero, over 3): needs 1', found=0x100, check=[1])
n9('5E79: the position 0xFFFF', found=0xFFFF, check=[1])
n9('5E79: a draw rejected by the table is not asked to `4E81`: the table\'s byte under the limit, then taken (1 call of `4E81`)', found=5, check=[1], randoms=[4, 3, 0xC, 0x12, 1, 0x20, 0x30, 3], table={3: 2, 0xC: 0xFF})
n9('5E79: the taken draw\'s low byte is the kind: the draw 0x1205 sets [bp - 7] and the byte +7 to 5 (the first kind 5 is the byte +6)', kind=1, randoms=[4, 0x1205, 0x12, 1, 0x20, 0x30, 3], table={0x1205: 0xFF})
n9('5E79: ... the draw 0x0100 gives the kind 0: the byte +1 is 0x11 and `076D(3)` is not called', kind=1, randoms=[4, 0x0100, 0x12, 0x20, 0x30, 3], table={0x0100: 0xFF})
n9('5E79: ... the draw 0xFF (a signed -1 only in the table index of the next draw: the kind byte 0xFF): the byte +7 is 0xFF', kind=1, randoms=[4, 0xFF, 0x12, 1, 0x20, 0x30, 3], table={0xFF: 0xFF})
n9('5E79: the owner answer `1B8E` with the low byte 0: the byte `DS:D7B6 + club of the manager - 1` is copied to `DS:D7AE + slot`', owner=0, club_of=9)
n9('5E79: ... a nonzero low byte: nothing is copied', owner=0x0001, club_of=9)
n9('5E79: ... 0x0100: copied', owner=0x0100, club_of=9)
n9('5E79: the manager\'s club is the byte `DS:DCB9 + m`: m = 2', m=2, club_of=0x42)
n9('5E79: ... m = 0xFFFF reads `DS:DCB8`', m=0xFFFF, club_of=0x42)
n9('5E79: ... m = 0x2347 reads `DS:0`', m=0x2347, club_of=0x42)
n9('5E79: the club 0 of the manager: the byte `DS:D7B6 - 1` (below the pointer)', club_of=0)
n9('5E79: the name class: the low byte of the answer of `5E5C()` is stored at `DS:D7AA + slot`', cls=0x12AB)
n9('5E79: the two wipes: `0222(rows8 seg, row, 8, 0)` and `0222(rows15 seg, row, 0xF, 0)`; the stub clears nothing: the bytes the routine does not write stay', slot=0x77)
n9('5E79: the slot 0x2000: the row of the 8-byte table is the pointer itself (8 * 0x2000 wraps), the contract row 15 * 0x2000 = 0xE000 on', slot=0x2000)
n9('5E79: the slot 0x2001', slot=0x2001)
n9('5E79: the slot 0xFFFF: the rows 8 and 15 bytes below the pointers', slot=0xFFFF)
n9('5E79: the slot 0', slot=0)
n9('5E79: the club-record branch (`5CA9` answers 0 for the record\'s list, `5CA9(ss.. = the club\'s record)`): the slot is stored at the record + 2 * index - 2', near=(0, 3))
n9('5E79: ... the index 0: the word at the record - 2', near=(0, 0))
n9('5E79: ... the index 0x8000: 2 * index wraps to 0: the word at the record - 2', near=(0, 0x8000))
n9('5E79: ... the index 0xFFFF', near=(0, 0xFFFF))
n9('5E79: the record of the manager (`5CA9` answers nonzero first): the slot is stored at the manager\'s record + 0x28 * m + 2 * index + 0x2E', near=(1, 4))
n9('5E79: ... the index 0', near=(7, 0))
n9('5E79: ... the index 0xFFFF', near=(7, 0xFFFF), m=2)
n9('5E79: ... m = 0x7FFF: 0x28 * m wraps', near=(7, 3), m=0x7FFF)
n9('5E79: ... the first answer 0x8000 is nonzero', near=(0x8000, 3))
n9('5E79: the club is a word: 0x0105 has the record 0x3E * 0x105 - 0x3E for the list and for the bytes -0x10, -0xF, -0xC and -0xB; the byte 0 of the row is 5 and its tier byte is read at 0x3E * 5 - 7', club=0x0105)
n9('5E79: the club 0 (the record 0x3E below the pointer)', club=0)
n9('5E79: the row\'s byte 0 is the club\'s low byte: 0x1234 gives 0x34', club=0x1234)
n9('5E79: the tier byte of the club (byte -7 of the next record) is a signed index into `DS:130A`: 0xFF reads `DS:1309`', tier=0xFF)
n9('5E79: ... 0x80 reads `DS:130A - 128`', tier=0x80)
n9('5E79: `0D1C(byte of DS:130A + tier)` answers a low byte that is not 0: one rating draw `076D(0xB0)` is the rating', rank=1, randoms=[4, 0xC, 0x12, 1, 0x30, 3])
n9('5E79: ... 0x0100 is 0: two draws', rank=0x0100)
n9('5E79: ... the two draws: `076D(the byte of the entry `DS:DCC8`..., word * 4 + 2)`, then `076D(0xB1 - the club\'s byte -0xB)`: the rating is their sum', rank=0, club=3, word=0x0102, rating_cell=0x5A)
n9('5E79: ... the table `DS:DCC8`\'s entry is the club\'s word (-0x10) times 4: 0x4000 wraps to 0', word=0x4000)
n9('5E79: ... 0xFFFF * 4 on 16 bits = 0xFFFC', word=0xFFFF)
n9('5E79: ... the club\'s byte -0xB 0xFF: the second draw is asked `0xB1 - 0xFF` as a 16-bit word (0xFFB2)', bonus=0xFF)
n9('5E79: ... the byte 0: the second draw is asked 0xB1', bonus=0)
n9('5E79: the rating (r + 0x4F) / 2 is signed: 0x7FB1 + 0x4F = 0x8000: -16384, the byte +3 is 0 and the remainder 0', rank=0, randoms=[4, 0xC, 0x12, 1, 0x7FB0, 1, 3])
n9('5E79: ... the sum 0xFFB0 + 0 = -0x50, plus 0x4F = -1: the quotient 0 (toward zero) and the remainder -1 (DX 0xFFFF)', randoms=[4, 0xC, 0x12, 1, 0xFFB0, 0, 3])
n9('5E79: ... an odd sum: 0x20 + 0x31 + 0x4F = 0xA0 / 2 = 0x50 remainder 0; 0x20 + 0x30 + 0x4F = 0x9F: 0x4F remainder 1', randoms=[4, 0xC, 0x12, 1, 0x20, 0x31, 3])
n9('5E79: ... the sum 0xFFFF (-1) + 0x4F', randoms=[4, 0xC, 0x12, 1, 0xFFFF, 0, 3])
n9('5E79: ... a negative quotient: the sum -0x51 + 0x4F = -2 / 2 = -1: the byte +3 is 0xFF and [bp - 0xC] 0xFFFF', randoms=[4, 0xC, 0x12, 1, 0xFFAF, 0, 3])
n9('5E79: ... -3 / 2 = -1 remainder -1 (the sum 0xFFAE + 0 = -0x52, plus 0x4F)', randoms=[4, 0xC, 0x12, 1, 0xFFAE, 0, 3])
n9('5E79: the byte +4 less the draw `076D(byte +4 / 2)`: 0x41 -> 0x20 asked, answer 3: 0x3E', health=0x41, randoms=[4, 0xC, 0x12, 1, 0x20, 0x30, 3])
n9('5E79: ... the draw\'s low byte only: 0x0105 takes 5', health=0x41, randoms=[4, 0xC, 0x12, 1, 0x20, 0x30, 0x0105])
n9('5E79: ... a draw over the byte wraps: 0x10 - 0x20', health=0x10, randoms=[4, 0xC, 0x12, 1, 0x20, 0x30, 0x20])
n9('5E79: the contract row\'s bytes +9 = 0x14 and +0xD = 3; the club\'s counter (byte -0xC) goes up by 1', counter=0x20)
n9('5E79: ... the counter 0xFF wraps to 0', counter=0xFF)
n9('5E79: the byte +5 is the low byte of `076D(0x10)`: the answer 0x34AB gives 0xAB', randoms=[4, 0xC, 0x34AB, 1, 0x20, 0x30, 3])
n9('5E79: the byte +1 of a nonzero kind is `076D(3)` + 0xE (low byte): 0xFFF3 + 0xE = 0x1 wraps in the byte', randoms=[4, 0xC, 0x12, 0xFFF3, 0x20, 0x30, 3])
n9('5E79: a loop that the draws do not end (no more draws: the answer 0 and the table\'s byte 0 under the limit): never returns', randoms=[4, 3], table={3: 0, 0: 0}, steps=40000)
n9('5E79: ... a position over 3 and a check that never answers 1: never returns', found=9, check=[0, 0], randoms=[4, 0xC, 0xC, 0xC], table={0xC: 0xFF, 0: 0xFF}, steps=40000)
n9('5E79: ... the check\'s answers end: the answer 0 is not 1: never returns even with the table taking every draw', found=9, check=[], table={0xC: 0xFF}, randoms=[4, 0xC], steps=40000)
n9('5E79: the draws end (the draw is 0 from then on, the table takes it) but the check\'s answers go on: it is asked each time and the third answer, 1, is the expected one for a position over 3: taken', found=9, check=[0, 0, 1], randoms=[4], table={0: 0xFF})
n9('5E79: a position of 1 to 3 and the answers ending: the check\'s 0 is the expected: the first draw taken', found=1, check=[], randoms=[4, 0xC], table={0xC: 0xFF, 0: 0xFF})
n9('5E79: the stubs\' answers do not reach the result: `0C6F`, the wipes, `535B`, `5284`, `5C2F`, `53FB` answer 0x1234 and AX is still the slot', slot=0x0777,
   others={'26C9:0C6F': [0x1234], '24BC:0222': [0x1234, 0x1234], '1B55:535B': [0x1234], '1B55:5284': [0x1234], '1B55:5C2F': [0x1234], '1B55:53FB': [0x1234]})
n9('5E79: the byte `DS:D684` is cleared at the entry and set to the slot at the end', slot=0x0777)


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    # 5A60: the flag and the two first answers; the key bytes against the choice byte
    for flag, ask, asked in itertools.product((0, 1, 0x100, 0xFF, 0x80), (0, 1, 0x100, 0x5580), (0, 0x100, 1, 0x5601)):
        s = random.Random(flag ^ ask)
        cases.append(call('5A60', (flag,), junk=ask & 0xFF, ax=0xA5C3, **screen_state(s, asks=[ask], asked=[asked], keys=[(0x7700, 1, 3)])))
    for key, choice, key0 in itertools.product((0, 1, 2, 3, 0xFF), (0, 1, 2, 0x7F, 0x80, 0xFF), (0, 1, 2)):
        s = random.Random(key * 9 + choice)
        cases.append(call('5A60', (1,), junk=key, **screen_state(s, asked=[0], keys=[(0x5A00 | key, key, choice), (0x0101, 1, 4)], key0=key0, choice0=choice ^ 0x55)))
    for key0, choice0 in itertools.product((0, 1, 2, 3, 0xFF), (0, 1, 0xFF)):
        s = random.Random(key0 * 3 + choice0)
        cases.append(call('5A60', (0,), junk=key0, **screen_state(s, asked=[0], keys=[], key0=key0, choice0=choice0)))
        cases.append(call('5A60', (0,), junk=key0, **screen_state(s, asked=[0], keys=[0x1234], key0=key0, choice0=choice0)))
    for _ in range(15):
        cases.append(case_5a60(rng))
    # 5B3C: the draw against the cycle's ends, the free row's place
    for draw, hit in itertools.product((0, 1, 0x18F, 0x190, 0x191, 0x192, 0x1240, 0x1241, 0xF23E, 0xF23F, 0xF240, 0xF241, 0xFFFF, 0xF000), (0, 1, 2, 3, 399, 400, 401)):
        s = random.Random(draw ^ hit)
        cases.append(call('5B3C', (), junk=hit, **row_state(s, draw, hit, off8=(0, 0xFFF8, 0x8000)[hit % 3])))
    for draw in (0, 1, 0x191, 0xF23F, 0xFFFF):
        cases.append(call('5B3C', (), junk=draw & 0xFF, **row_state(random.Random(draw), draw, 0, never=True)))
    for _ in range(25):
        cases.append(case_5b3c(rng))
    # 5E79: the limit against the table's byte, the kind's sign
    for kind, top, delta in itertools.product((1, 2, 0x7F, 0x80, 0xFE), (0, 4, 0x76, 0x77, 0xF6, 0xF7), (-1, 0, 1)):
        s = random.Random(kind * 7 + top)
        limit = (top + 9) & 0xFF
        cell = (limit + delta) & 0xFF
        cases.append(call('5E79', (1, 5), junk=kind, **gen_state(s, 1, 5, 0xDC5, kind, randoms=[top, 7, 0x12, 1, 0x20, 0x30, 3], table={7: cell, 0: 0xFF})))
    # 5E79: the position found against the check's answer
    for found, answer in itertools.product((0, 1, 2, 3, 4, 5, 0x100, 0x101, 0xFFFF), (0, 1, 0x100, 0x101, 0xFF)):
        s = random.Random(found * 5 + answer)
        cases.append(call('5E79', (2, 9), junk=answer & 0xFF, **gen_state(s, 2, 9, 0x1234, 3, found=found, check=[answer, 1, 0x101], randoms=[5, 6, 7, 0x12, 1, 0x20, 0x30, 3], table={6: 0xFF, 7: 0xFF, 0: 0xFF})))
    # 5E79: the ratings
    values = [0, 1, 0x50, 0x7FB0, 0x7FB1, 0xFFAD, 0xFFAE, 0xFFAF, 0xFFB0, 0xFFB1, 0xFFFF]
    for first, second in rng.sample(list(itertools.product(values, values)), 40):
        s = random.Random(first ^ second)
        cases.append(call('5E79', (1, 7), junk=second & 0xFF, **gen_state(s, 1, 7, 0xDC6, 2, rank=0, randoms=[4, 0xC, 0x12, 1, first, second, 3], table={0xC: 0xFF}, word=word_pick(s, [0, 1, 0x4000, 0xFFFF]))))
    for value in values:
        s = random.Random(value)
        cases.append(call('5E79', (1, 7), junk=value & 0xFF, **gen_state(s, 1, 7, 0xDC6, 2, rank=1, randoms=[4, 0xC, 0x12, 1, value, 3], table={0xC: 0xFF})))
    # 5E79: the ids against the pointers
    for slot, club, m, o8 in itertools.product((0, 0x1FFF, 0x2000, 0x2001, 0xFFFF), (0, 1, 0x100, 0xFFFF), (0, 1, 0x7FFF, 0xFFFF), (0, 0xFFF8)):
        if rng.random() < .35:
            s = random.Random(slot ^ club ^ m)
            cases.append(call('5E79', (m, club), junk=slot & 0xFF, **gen_state(s, m, club, slot, 4, near=(rng.choice([0, 1]), rng.choice([0, 1, 0x8000, 0xFFFF])), randoms=[4, 0xC, 0x12, 1, 0x20, 0x30, 3], table={0xC: 0xFF}, offsets={'rows8': o8, 'club62': o8, 'rec': o8})))
    # 5E79: every combination of the branches
    for menu, kind, owner, near, rank in itertools.product((0, 1), (0, 5), (0, 1), (0, 3), (0, 1)):
        s = random.Random(menu * 16 + kind * 3 + owner * 5 + near + rank)
        cases.append(call('5E79', (1, 6), junk=kind, **gen_state(s, 1, 6, 0xDC8, kind, menu=menu, owner=owner, near=(near, 2), rank=rank, randoms=[5, 0xC, 0x12, 1, 0x20, 0x30, 3] if kind else [0x12, 0x20, 0x30, 3],
                                                              screen=kind | 0x100, table={0xC: 0xFF})))
    for _ in range(40):
        cases.append(case_5e79(rng))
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
    return {'task': 'T496', 'what': 'the answer ([AX, DX]; null for a routine that does not return in the instructions it may take), the calls to the stubbed callees (names and the words '
                                    'read, in order) and the bytes written (data segment, regions, the routine\'s frame) by 1B55:5A60, 1B55:5B3C and 1B55:5E79 run as machine code from the listing bytes',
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
    print(f'T496 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
