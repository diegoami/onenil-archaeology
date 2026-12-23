#!/usr/bin/env python3
"""T564: twelve transfer routines read as machine code: the scout's result rows (`01EF:0626`), the club-minimum refusal (`06A2`), the scout's six tests (`1043`, `10B1`, `113B`, `119D`, `1207`, `1278`),
the filter (`1324`), the walk (`13BD`) and the chairman's squad limit (`1B55:5D5D`, `5DC7`): the listing they are run from, the rules the finding states (`model.py`) and the routines' machine code (the screen
printers, the rating and the price stubbed with scripted answers; the small helpers run as machine code).

    python3 runs/T564/check.py --check       the listing (digests of the routines and of the helpers run, every instruction of the twelve, the returns of the stubbed callees), the rules against the machine
                                             code on the named calls, on seeded random states and on the boundary calls (the calls, AL, the data segment, the regions, the watched stack), the instructions
                                             executed and the record
    python3 runs/T564/check.py --record      write transfers01ef-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import itertools
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't564_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'transfers01ef-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
NAMES = list(ORACLE.ENTRIES)
FUZZ = {'0626': 100, '06A2': 150, '1043': 60, '10B1': 150, '113B': 60, '119D': 60, '1207': 100, '1278': 150, '1324': 300, '13BD': 40, '5D5D': 80, '5DC7': 150}       # {routine: calls}
DS_SEG, SS_SEG, START, FRAME = ORACLE.DS_SEG, ORACLE.SS_SEG, ORACLE.START, ORACLE.FRAME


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
        found = text_of(read, name, address)
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    for name, seg, address, at, text in (CALLEES if callees is None else callees):
        body = routine_lines(read(name), address)
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in (body or []) if line.startswith(at + '  ')]
        if found != [text]:
            problems.append(f'{seg}:{address} in {name}: the return {at} is {found}, not {text!r}')
        stub = ORACLE.STUBS.get((int(seg, 16), int(address, 16)))
        m = re.match(r'(retf?)(?: (0x[0-9a-f]+|\d+))?$', text)
        if stub is None or m is None or stub[1] != int(m.group(2) or '0', 0) or stub[4] != (m.group(1) == 'ret'):
            problems.append(f'{seg}:{address}: the stub {stub} does not pop what {text!r} pops')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes)

BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.initial_data())
    return bytearray(BASE[0])


def call(name, args=(), ds=None, offsets=None, script=None, junk=0, ss=None, watch=(), zero=(), **regions):
    """A call: `ds` {address: byte}, `ss` {address: byte} of the stack segment, regions by name {offset: byte} (the offsets are absolute in the region), `offsets` {region: the offset its far pointer holds},
    `script` {stub: {id: answer} or [answers]}, `junk` the seed of the regions' and the stack's junk, `zero` the regions that start as zeros, `watch` the windows (first, last) of the stack segment compared."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'junk': junk, 'script': dict(script or {}), 'offsets': dict(offsets or {}), 'watch': tuple(watch), 'zero': tuple(zero)}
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
    used = ORACLE.ENTRIES[name][5]
    for key, at in ORACLE.POINTERS.items():
        ds[at:at + 4] = spec['offsets'].get(key, 0).to_bytes(2, 'little') + ORACLE.REGIONS[key].to_bytes(2, 'little')
    for at, v in spec['ds'].items():
        ds[at] = v
    regions = {}
    for i, key in enumerate(used):
        b = bytearray(0x10000) if key in spec['zero'] else bytearray(ORACLE.junk_stack(spec['junk'] + 7 * i))          # (a copy: the probe memoizes the oracle's functions and the case writes into it)
        for where, v in spec.get(key, {}).items():
            b[where & 0xFFFF] = v
        regions[key] = bytes(b)
    ss = bytearray(ORACLE.junk_stack(spec['junk']))
    for where, v in spec['ss'].items():
        ss[where & 0xFFFF] = v
    place_args(ss, args)
    return {'ds': bytes(ds), 'regions': regions, 'ss': bytes(ss), 'segments': ORACLE.REGIONS}


def diff_state(old, new, watch):
    out = {}
    pairs = [('ds', old['ds'], new['ds'])] + [(k, old['regions'][k], new['regions'][k]) for k in old['regions']]
    for key, a, b in pairs:
        x = (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', x)]
        if d:
            out[key] = d
    d = [(i, new['ss'][i]) for first, last in watch for i in range(first, last + 1) if old['ss'][i] != new['ss'][i]]
    if d:
        out['ss'] = d
    return out


HELPERS = []
CACHE = {}


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [AL or None, BP, DS]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'])
    if 'error' not in got:
        got = {'value': [got['al'], got['bp'], got['dsreg']], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, got, spec['watch'])}
    CACHE[key] = got
    return got


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    calls, out, al = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'ss': bytes(out['ss']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': [al, ORACLE.INIT['bp'], DS_SEG], 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new, spec['watch'])}


def compare(name, args, spec, model=MODEL):
    """The problem the rule has on a call, or None."""
    want = machine(name, args, spec)
    try:
        got = rule(name, args, spec, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    want = {**want, 'calls': [list(c) for c in want['calls']]}
    if got != want:
        i = next((k for k, (a, b) in enumerate(zip(want['calls'], got['calls'])) if a != b), min(len(want['calls']), len(got['calls'])))
        return (f'{name}{args}: the routine answers {want["value"]} {len(want["calls"])} calls (first difference at {i}: {want["calls"][i:i + 2]}) changed {want["diff"]}, '
                f'the rule answers {got["value"]} {len(got["calls"])} calls ({got["calls"][i:i + 2]}) changed {got["diff"]}')
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rules (`model`) against the machine code on random calls and on the named and boundary calls."""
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

FRAME_BYTES = [(FRAME - 8, FRAME + 8)]


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def offset(rng):
    return rng.choice([0, 0, 2, 0x100, 0x1234, 0x7FFE, 0x8000, 0xF000, 0xFF00, 0xFFF0, rng.randrange(0, 65536, 2)])


def flag_byte(rng, density):
    return rng.choice([1, 1, 2, 0x80, 0xFF]) if rng.random() < density else 0


class World:
    """The records a case builds, with the offsets of the far pointers."""

    def __init__(self, rng, manager=None):
        self.rng = rng
        self.offs = {key: offset(rng) for key in ('p8', 'p15', 'clubs', 'game', 'nat', 'staff', 'scr')}
        self.ds, self.ratings, self.prices = {}, {}, {}
        self.cells = {key: {} for key in ('p8', 'p15', 'clubs', 'game', 'nat', 'staff')}
        self.manager = rng.choice([1, 2]) if manager is None else manager
        put(self.cells['game'], self.offs['game'] + 4, self.manager)
        self.home = rng.randrange(256)
        self.ds[0xDCD8] = self.home
        self.tables()

    def tables(self, ages=None, bounds=None):
        rng = self.rng
        if ages is None:
            ages = sorted(rng.sample(range(16, 40), 7)) + [rng.choice([40, 45, 255])]
        for i, v in enumerate(ages, 1):                       # DS:01E4 .. 01EB
            self.ds[0x1E3 + i] = v
        if bounds is None:
            bounds = sorted(rng.choice([rng.randrange(-200000, 200000), rng.randrange(0, 20000000), -100000, 0, 1000, 65535, 65536]) for _ in range(10))
        self.bounds = bounds
        for i, v in enumerate(bounds, 1):                     # DS:01EC .. 0213
            put(self.ds, 0x1E8 + 4 * i, v & 0xFFFFFFFF, 4)

    def flags(self, density=0.75, exact=None):
        """The manager's 37 bytes: random, or `exact` {index: byte} with the others zero."""
        base = self.offs['game'] + 0x83 + 37 * self.manager
        for i in range(0x40):
            put(self.cells['game'], base + i, flag_byte(self.rng, density) if exact is None else exact.get(i, 0))
        for i in range(0x40, 264):                            # the positions past the record (p8[7] above 0x1C): K[8 + p8[7]]
            put(self.cells['game'], base + i, 1 if exact is None else exact.get(i, 0))

    def player(self, pid, club=None, age=None, position=None, p15=None, nat=None, rating=None, price=None, contract=None):
        rng, offs = self.rng, self.offs
        a = offs['p8'] + 8 * pid
        for i in range(8):
            put(self.cells['p8'], a + i, rng.randrange(256))
        put(self.cells['p8'], a, rng.choice([1, 2, 3, 4, 5]) if club is None else club)
        ages = [self.ds[0x1E3 + i] for i in range(1, 9)]
        put(self.cells['p8'], a + 1, rng.choice([17, 18, 25] + ages + [v - 1 for v in ages]) if age is None else age)
        put(self.cells['p8'], a + 7, rng.choice([0, 1, 2, 3, 13, 14, 25, 0xFF]) if position is None else position)
        b = offs['p15'] + 15 * pid
        rec = {6: rng.choice([0, 0x10, 0x11, 0x20, 0x80, 0xFF, 0x7F]), 7: rng.choice([0, 8, 9, 10, 0x80, 0x7F]), 8: rng.choice([0, 0, 1, 0xFF]), 0xC: rng.choice([0, 1, 1, 5, 255])}
        rec.update(p15 or {})
        if contract is not None:
            rec[0xC] = contract
        for k, v in rec.items():
            put(self.cells['p15'], b + k, v)
        put(self.cells['nat'], offs['nat'] + pid, rng.choice([self.home, self.home, rng.randrange(256)]) if nat is None else nat)
        self.ratings[pid] = rng.choice([0, 7, 8, 9, 10, 200, 255]) if rating is None else rating
        if price is None:
            near = rng.choice(self.bounds) + rng.choice([-1, 0, 1, 500])
            price = rng.choice([near, near, rng.randrange(-200000, 20000000)])
        self.prices[pid] = price & 0xFFFFFFFF

    def spec(self, name, args, script=None, **more):
        if script is None:
            script = {k: v for k, v in (('1B55:4E0C', self.ratings), ('1B55:485D', self.prices)) if k in ORACLE.ENTRIES[name][3]}
        regions = {key: self.cells[key] for key in ORACLE.ENTRIES[name][5] if key in self.cells}
        return call(name, args, ds=self.ds, offsets=self.offs, script=script, junk=self.rng.randrange(1000), **{**regions, **more})


PIDS = [1, 2, 3, 7, 100, 1000, 0x1FFF, 0x2000, 0x2001, 0x8001]


def case_test(name, rng, exact=None, script=None, pid=None, **player):
    w = World(rng)
    w.flags(0.6, exact)
    pid = rng.choice(PIDS) if pid is None else pid
    w.player(pid, **player)
    ss = {}
    put(ss, FRAME + 6, pid, 2)
    return w.spec(name, (FRAME,), script=script, ss=ss)


def case_0626(rng, top=None, count=None, kind=None):
    offs = {'scr': offset(rng)}
    top = rng.choice([0, 1, 2, 3, 10, 20, 21, 0xFFEC, 0xFFED, 0xFFFF, rng.randrange(1, 420)]) if top is None else top
    count = rng.choice([0, 1, top - 1, top, top + 1, top + 18, top + 19, top + 20, 0xFFFF, rng.randrange(0, 420)]) & 0xFFFF if count is None else count
    kind = rng.choice([0, 1, 2, 2, 3, 7, 0x1C72, 0x2000, 0xFFFF]) if kind is None else kind
    ds = {}
    put(ds, 0xD686, count, 2)
    for n in range(top, top + 22):
        put(ds, 0xD1DA + 2 * n, rng.randrange(65536), 2)
    ds[0xDD64], ds[0xDD65] = rng.randrange(256), rng.randrange(256)
    return call('0626', (top, kind), ds=ds, offsets=offs, junk=rng.randrange(1000))


def case_06a2(rng, club=None, humans=None, level=None, squad=None, minimum=None, pid=None):
    w = World(rng)
    pid = rng.choice(PIDS) if pid is None else pid
    club = rng.choice([0, 1, 2, 3, 130, 255]) if club is None else club
    w.player(pid, club=club)
    humans = (rng.choice([club, 9, 0]), rng.choice([club, 8, 0])) if humans is None else humans
    w.ds[0xDCBA], w.ds[0xDCBB] = humans
    level = rng.choice([0, 1, 5, 6, 7, 8, 15, 0x7F, 0x80, 0xFF]) if level is None else level
    minimum = rng.choice([0, 10, 18, 19, 200]) if minimum is None else minimum
    squad = rng.choice([0, minimum - 1, minimum, minimum + 1, 255]) & 0xFF if squad is None else squad
    rec = w.offs['clubs'] + 62 * club - 62
    put(w.cells['clubs'], rec + 0x37, level)
    put(w.cells['clubs'], rec + 0x32, squad)
    w.ds[(0xA262 + (level - 0x100 if level & 0x80 else level)) & 0xFFFF] = minimum
    return w.spec('06A2', (pid,))


def case_1324(rng, own=None, pid=None, exact=None, **player):
    w = World(rng)
    w.flags(rng.choice([0.9, 0.95, 1.0]), exact)
    pid = rng.choice(PIDS) if pid is None else pid
    w.player(pid, **player)
    own = rng.choice([9, 9, 9, 9, 9, 1]) if own is None else own
    ss = {}
    put(ss, FRAME - 4, own, 2)
    return w.spec('1324', (pid, FRAME), ss=ss)


def passing(rng, w):
    """Flags under which every test passes for a player of `w.player(pid, **PASS)`."""
    w.tables(ages=[18, 21, 24, 27, 30, 33, 36, 40], bounds=[-100000, 0, 100000, 200000, 300000, 400000, 500000, 600000, 700000, 800000])
    return {i: 1 for i in range(37)}


PASS = {'age': 25, 'position': 2, 'nat': 0, 'rating': 8, 'price': 50000, 'p15': {6: 5, 7: 5, 8: 1}}


def squads(w, clubs):
    """Write the squad lists `clubs` {number: [(slot, player id)]} into the clubs region (zeroed)."""
    for number, slots in clubs.items():
        for slot, pid in slots:
            put(w.cells['clubs'], w.offs['clubs'] + 62 * number - 62 + 2 * (slot - 1), pid, 2)


def case_13bd(rng, table=None, clubs=None, second=None, own=None, k=None, manned=None, ready=None, count=None):
    """`table` {place 1..: club}, `clubs` {number: [(slot, pid)]}, `second` [(slot, pid)] the other manager's list."""
    w = World(rng)
    exact = passing(rng, w)
    if ready is None:
        exact = {i: (v if rng.random() < 0.97 else 0) for i, v in exact.items()}
    w.flags(exact=exact)
    own = rng.choice([1, 2, 3, 9]) if own is None else own
    pids = [1, 2, 3, 4, 5, 6, 7, 8]
    for p in pids:
        if ready is None and rng.random() < 0.4:
            w.player(p, club=rng.choice([1, 2, 3, 9]))
        else:                                               # (a player of a club that is not the own one)
            w.player(p, club=rng.choice([c for c in (1, 2, 3, 4) if c != own]), **PASS)
            put(w.cells['nat'], w.offs['nat'] + p, w.home)
    if clubs is None:
        clubs = {c: [(s, rng.choice(pids)) for s in rng.sample(range(1, 21), rng.randrange(0, 5))] for c in range(1, 7)}
    if table is None:
        table = {i: rng.choice([1, 2, 3, 4, 5, 6]) if rng.random() < 0.05 else 7 for i in range(1, 177)}
    for place in range(1, 179):
        w.ds[0xD7D5 + place] = table.get(place, 7)
    squads(w, clubs)
    m = w.manager
    k = rng.choice([1, 2, 3 - m]) if k is None else k
    w.ds[0x20F + m] = k
    w.ds[0xDCB9 + k] = rng.choice([0, 1, 5]) if manned is None else manned
    for slot, pid in ([(s, rng.choice(pids)) for s in rng.sample(range(1, 21), rng.randrange(0, 4))] if second is None else second):
        put(w.cells['game'], w.offs['game'] + 40 * k + 2 * slot + 0x2E, pid, 2)
    put(w.ds, 0xD686, rng.randrange(65536) if count is None else count, 2)
    w.ds[0x1E3] = rng.choice([0x1D, 0x1D, 2, rng.randrange(256)])           # the screen's cursor (DONE when the search starts): the walk sets it to 1
    ss = {}
    put(ss, FRAME - 4, own, 2)
    put(ss, FRAME - 6, 0xABCD, 2)
    # the game region is zero but for the record the case writes (the second list and the flags)
    return w.spec('13BD', (FRAME,), ss=ss, watch=FRAME_BYTES, zero=('clubs', 'game'))


def lists(w, ages, contracts, entries, at):
    """A list of twenty words at `at` of the clubs region; `entries` [(slot, pid)]; the players' ages and contracts."""
    for i in range(22):
        put(w.cells['clubs'], at + 2 * i, 0, 2)
    for slot, pid in entries:
        put(w.cells['clubs'], at + 2 * (slot - 1), pid, 2)
        w.player(pid, age=ages(pid), contract=contracts(pid))


def case_5d5d(rng, entries=None, ages=None, contracts=None, start=None, pre=None):
    w = World(rng)
    at = rng.randrange(0, 60000, 2) if start is None else start
    if entries is None:
        entries = [(s, rng.choice(PIDS + [0])) for s in rng.sample(range(1, 22), rng.randrange(0, 21))]
    ages = ages or (lambda p: rng.choice([0, 0x11, 0x12, 0x13, 40, 255]))
    contracts = contracts or (lambda p: rng.choice([0, 1, 1, 255]))
    lists(w, ages, contracts, entries, at)
    ss = {}
    put(ss, FRAME - 4, rng.choice([0, 7, 0xFFF0, 0xFFFF]) if pre is None else pre, 2)
    return w.spec('5D5D', (ORACLE.REGIONS['clubs'], at, FRAME), ss=ss, watch=FRAME_BYTES, script={})


def case_5dc7(rng, squad=None, own=None, rating=None, manager=None, club=None, entry=None):
    """`squad`, `own`: how many countable players in the club's list and in the manager's second list."""
    w = World(rng)
    manager = rng.choice([1, 2, 1, 2, 0, 3]) if manager is None else manager
    club = rng.choice([1, 2, 5, 40, 200, 255]) if club is None else club
    w.ds[(0xDCB9 + manager) & 0xFFFF] = club
    rec = w.offs['clubs'] + 62 * club - 62
    rating = rng.choice([0, 1, 16, 17, 32, 33, 100, 254, 255]) if rating is None else rating
    need = int((rating - 1) / 16) + 22
    total = rng.choice([need - 1, need, need + 1, 0, 40, rng.randrange(0, 41)])
    total = max(0, min(40, total))
    squad = rng.randrange(max(0, total - 20), min(20, total) + 1) if squad is None else squad
    own = max(0, min(20, total - squad)) if own is None else own
    for i in range(20):
        put(w.cells['clubs'], rec + 2 * i, 300 + i if i < squad else 0, 2)
        put(w.cells['game'], w.offs['game'] + 40 * manager + 0x30 + 2 * i, 400 + i if i < own else 0, 2)
    for p in list(range(300, 300 + squad)) + list(range(400, 400 + own)):
        w.player(p, age=rng.choice([18, 30]), contract=rng.choice([1, 9]))
    entry = rng.choice([0, 1, 50, 199, 0x3FFF, 0x4001]) if entry is None else entry
    put(w.cells['clubs'], rec + 0x30, entry, 2)
    put(w.cells['staff'], w.offs['staff'] + 4 * entry + 2, rating)
    return w.spec('5DC7', (manager,), script={})


CASES = {'0626': case_0626, '06A2': case_06a2, '1043': lambda r: case_test('1043', r), '10B1': lambda r: case_test('10B1', r), '113B': lambda r: case_test('113B', r),
         '119D': lambda r: case_test('119D', r), '1207': lambda r: case_test('1207', r), '1278': lambda r: case_test('1278', r), '1324': case_1324, '13BD': case_13bd, '5D5D': case_5d5d, '5DC7': case_5dc7}


def random_cases():
    cases = []
    for name in NAMES:
        rng = random.Random(7919 + int(name, 16))
        cases += [CASES[name](rng) for _ in range(FUZZ[name])]
    return cases


# ---------------------------------------------------------------- the named calls (the claims the finding states, each a call the record holds)

NAMED = []


def named(claim, case):
    NAMED.append((claim,) + case)


def r(seed):
    return random.Random(seed)


named('0626: the rows from 4, one a player up to the count, after the kind\'s title', case_0626(r(1), 3, 9, 2))
named('0626: ... at most twenty rows', case_0626(r(2), 1, 60, 1))
named('0626: ... a window that wraps the word lists nothing', case_0626(r(3), 0xFFED, 0xFFFF, 1))
named('06A2: a club under the minimum of its level refuses', case_06a2(r(4), 3, (9, 8), 5, 17, 18))
named('06A2: ... at the minimum it sells', case_06a2(r(5), 3, (9, 8), 5, 18, 18))
named('06A2: ... a human club never refuses', case_06a2(r(6), 3, (3, 8), 5, 0, 18))
named('1043: the home flag passes a player of the home nation', case_test('1043', r(7), {0x23: 1}, nat=5, pid=1))
named('10B1: an age band passes the ages from its bound to below the next', case_test('10B1', r(8), {0x16: 1}, age=18, pid=1))
named('113B: the low flag passes a rating below 9', case_test('113B', r(9), {0x1D: 1}, rating=8, pid=1))
named('119D: the low flag passes a confidence below 17', case_test('119D', r(10), {0x1F: 1}, p15={6: 0x10}, pid=1))
named('1207: the unfit flag passes a player whose p15[8] is 0', case_test('1207', r(11), {0x21: 1}, p15={7: 100, 8: 0}, pid=1))
named('1278: a price band passes its bound and prices below the next', case_test('1278', r(12), {0: 1}, pid=1, price=0))
named('1324: a player of the own club is never listed', case_1324(r(13), own=2, pid=1, club=2))
named('13BD: the clubs in table order without the own, then the other manager\'s second list', case_13bd(r(14), table={1: 1, 2: 2, 176: 3}, clubs={1: [(1, 1)], 2: [(2, 2)], 3: [(20, 3)]},
                                                                                              second=[(1, 4)], own=2, k=2, manned=1, ready=True))
named('5D5D: the players above 17 with a contract counter above 0 are counted', case_5d5d(r(15), [(1, 1), (2, 2), (20, 3)], lambda p: {1: 18, 2: 17, 3: 30}[p], lambda p: 1, 100, 0))
named('5DC7: the limit is 22 plus (rating - 1) / 16: enough at it', case_5dc7(r(16), 20, 4, 33, 1, 5, 7))
named('5DC7: ... not enough one below', case_5dc7(r(17), 20, 3, 33, 1, 5, 7))
named('5DC7: ... a rating of 0 divides toward 0: 22', case_5dc7(r(18), 20, 2, 0, 2, 5, 7))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for top, count in itertools.product((0, 1, 2, 5, 0xFFEC, 0xFFED, 0xFFFF), (0, 1, 2, 5, 19, 20, 21, 24, 25, 0xFFFF)):
        cases.append(case_0626(rng, top, count, 1))
    for kind in (0, 1, 2, 3, 0x1C72, 0x2000, 0xFFFF):
        cases.append(case_0626(rng, 1, 3, kind))
    for level, squad, minimum in itertools.product((0, 6, 0x7F, 0x80, 0xFF), (0, 17, 18, 19, 255), (0, 18, 255)):
        cases.append(case_06a2(rng, 4, (9, 8), level, squad, minimum))
    for club, humans in itertools.product((0, 1, 3, 255), ((3, 8), (8, 3), (1, 0), (0, 1), (255, 255), (7, 7))):
        cases.append(case_06a2(rng, club, humans, 1, 0, 18))
    for a, b, nat in itertools.product((0, 1), (0, 1), ('home', 'other')):
        w = rng.randrange(1000)
        case = case_test('1043', random.Random(w), {0x23: a, 0x24: b}, pid=3, nat=0)
        ds_home = case[2]['ds'][0xDCD8]
        cases.append(case_test('1043', random.Random(w), {0x23: a, 0x24: b}, pid=3, nat=ds_home if nat == 'home' else ds_home ^ 1))
    for i in range(1, 9):
        for which in (-1, 0, 1, 2):
            seed = rng.randrange(1000)
            w = World(random.Random(seed))
            lo, hi = w.ds[0x1E3 + i], w.ds[0x1E4 + i] if i < 8 else 60
            cases.append(case_test('10B1', random.Random(seed), {0x15 + i: 1}, pid=3, age={-1: lo - 1, 0: lo, 1: hi - 1, 2: hi}[which] & 0xFF))
    for age_ in (0, 17, 18, 40, 41, 60, 200):                  # the flag after the last band
        case = case_test('10B1', random.Random(5), {0x1D: 1}, pid=3, age=age_)
        case[2]['ds'].update({0x1EB: 30, 0x1EC: 60})
        cases.append(case)
    for a, b, value in itertools.product((0, 1), (0, 1), (0, 8, 9, 10, 255)):
        cases.append(case_test('113B', rng, {0x1D: a, 0x1E: b}, pid=3, rating=value))
    for a, b, value in itertools.product((0, 1), (0, 1), (0, 0x10, 0x11, 0x12, 0x7F, 0x80, 0xFF)):
        cases.append(case_test('119D', rng, {0x1F: a, 0x20: b}, pid=3, p15={6: value}))
    for a, b, value, eight in itertools.product((0, 1), (0, 1), (0, 8, 9, 10, 0x7F, 0x80, 0xFF), (0, 1, 0x80)):
        cases.append(case_test('1207', rng, {0x21: a, 0x22: b}, pid=3, p15={7: value, 8: eight}))
    bounds = [-100000, -5, 2, 3, 70000, 70001, 200000, 0x10000000, 0x20000001, 0x7FFF0000, 0x7FFFFFF0]
    for i in range(1, 11):
        for price in (bounds[i - 1] - 1, bounds[i - 1], bounds[i - 1] + 1, bounds[i] - 1, bounds[i], bounds[i] + 1):
            case = case_test('1278', random.Random(i), {i - 1: 1}, pid=3, price=price)
            for k, v in enumerate(bounds, 1):
                put(case[2]['ds'], 0x1E8 + 4 * k, v & 0xFFFFFFFF, 4)
            cases.append(case)
    for first, second in itertools.product((1, 2, 3, 70000), (1, 2, 3, 70000)):           # the two calls answered differently
        case = case_test('1278', random.Random(3), {3: 1}, pid=3, script={'1B55:485D': [first, second]})
        for k, v in enumerate(bounds, 1):
            put(case[2]['ds'], 0x1E8 + 4 * k, v & 0xFFFFFFFF, 4)
        cases.append(case)
    case = case_test('1278', random.Random(4), {0: 1}, pid=3, script={'1B55:485D': {}})    # no answer: the stub's 0, under the band from 1
    put(case[2]['ds'], 0x1EC, 1, 4)
    put(case[2]['ds'], 0x1F0, 5, 4)
    cases.append(case)
    case = case_test('1278', random.Random(4), {0: 1}, pid=3, script={'1B55:485D': []})
    put(case[2]['ds'], 0x1EC, 1, 4)
    put(case[2]['ds'], 0x1F0, 5, 4)
    cases.append(case)
    for drop in (None, 2 + 8, 0x23, 0x18, 0x1D, 0x1F, 0x21, 0):          # every test passes; then one flag group is cleared
        for own in (9, 2):
            seed = rng.randrange(1000)
            w = World(random.Random(seed))
            exact = passing(random.Random(seed), w)
            if drop is not None:
                exact = dict(exact)
                for i in {0x23: (0x23, 0x24), 0x18: range(0x16, 0x1D), 0x1D: (0x1D, 0x1E), 0x1F: (0x1F, 0x20), 0x21: (0x21, 0x22), 0: range(0, 8)}.get(drop, (drop,)):
                    exact[i] = 0
            case = case_1324(random.Random(seed), own=own, pid=3, exact=exact, club=2, **PASS)
            case[2]['ds'].update({k: v for k, v in w.ds.items() if 0x1E4 <= k < 0x218})
            nat = case[2]['ds'][0xDCD8]
            put(case[2]['nat'], case[2]['offsets']['nat'] + 3, nat)
            cases.append(case)
    for p in (0, 2, 13, 0x1C, 0x1D, 0xFF):
        cases.append(case_1324(rng, pid=3, club=2, position=p))
    full = {c: [(s, 1) for s in range(1, 22)] for c in (1, 2, 3, 4, 5, 6)}
    cases.append(case_13bd(random.Random(31), table={i: 1 for i in range(1, 177)}, clubs=full, second=[(s, 1) for s in range(1, 21)], own=2, k=2, manned=1, ready=True))   # the list full at 400 (a 21st slot here would lie on the flags)
    cases.append(case_13bd(random.Random(32), table={1: 1}, clubs={1: [(1, 1), (20, 2), (21, 3)], 7: []}, second=[(1, 4), (20, 5), (21, 6)], own=2, k=1, manned=1, ready=True))
    cases.append(case_13bd(random.Random(33), table={177: 1, 2: 2}, clubs={1: [(1, 1)], 2: [(1, 2)]}, second=[], own=9, k=1, manned=0, ready=True))
    cases.append(case_13bd(random.Random(34), table={5: 1}, clubs={1: [(1, 1)]}, second=[(1, 2)], own=1, k=1, manned=0, ready=True))
    for place in (1, 176):
        cases.append(case_13bd(random.Random(35), table={place: 1}, clubs={1: [(1, 1)]}, second=[], own=9, k=1, manned=0, ready=True))
    for age_, contract in itertools.product((0x10, 0x11, 0x12, 0xFF), (0, 1, 255)):
        cases.append(case_5d5d(rng, [(1, 1), (20, 2), (21, 3)], lambda p, a=age_: a, lambda p, c=contract: c, 0x400, 0))
    for rating, total in itertools.product((0, 1, 16, 17, 18, 32, 33, 49, 254, 255), (21, 22, 23, 24, 37, 38, 39, 40)):
        cases.append(case_5dc7(rng, min(20, total), total - min(20, total), rating, 1, 5, 7))
    for manager in (0, 1, 2, 3):
        cases.append(case_5dc7(rng, 11, 11, 1, manager, 5, 0x4001))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, spec in (NAMED if named_ is None else named_):
        p = compare(routine, args, spec, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def counts():
    return {'named': len(NAMED), 'random': sum(FUZZ.values()), 'boundary': len(boundary_cases())}


# ---------------------------------------------------------------- the instructions the cases execute

DEAD = {}


def instructions(name):
    """The addresses of the instructions of the routine (the cited ones)."""
    seg, lo, hi = ORACLE.ENTRIES[name][0], ORACLE.ENTRIES[name][1], ORACLE.ENTRIES[name][4]
    return [int(address, 16) for part, address, _ in CITED if part.startswith(f'seg_{seg:04X}') and lo <= int(address, 16) <= hi]


def coverage(name):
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

def plain(word):
    return word.hex() if isinstance(word, bytes) else word


def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': [[plain(w) for w in c] for c in want['calls']],
                    'balanced': want['balanced'], 'changed': {k: [list(p) for p in v] for k, v in want['diff'].items()}})
    return {'task': 'T564', 'what': 'AL, BP and DS at the return, the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, regions, the watched stack) by '
                                    '01EF:0626, 06A2, 1043, 10B1, 113B, 119D, 1207, 1278, 1324, 13BD and 1B55:5D5D, 5DC7 run as machine code from the listing bytes',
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
        print('FAIL', p[:900])
    if problems:
        return 1
    c = counts()
    cov = {name: coverage(name) for name in NAMES}
    print(f'T564 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
