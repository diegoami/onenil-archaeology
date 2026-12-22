#!/usr/bin/env python3
"""T568: eleven staff and career routines read as machine code: the signing-on bonus (`01EF:2D98`), the staff panel (`2FF3`), the hire (`311D`), the sack (`32DE`), the next and previous role (`3332`,
`3352`), the list frame (`3377`), the staff exchange (`37A6`) and its event (`36E5`), the league results screen (`3DD9`) and the league table screen (`467A`): the listing they are run from, the rules
the finding states (`model.py`) and the routines' machine code (the screen printers, boxes, the random draw and the callees that change the staff tables stubbed with scripted answers; the small helpers
run as machine code).

    python3 runs/T568/check.py --check       the listing (digests of the routines and of the helpers run, every instruction of the eleven, the returns of the stubbed callees), the rules against the machine
                                             code on the named calls, on seeded random states and on the boundary calls (the calls, the answer, the data segment, the regions, the watched stack), the
                                             instructions executed and the record
    python3 runs/T568/check.py --record      write staff01ef-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't568_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'staff01ef-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
NAMES = list(ORACLE.ENTRIES)
FUZZ = {'2D98': 100, '2FF3': 200, '311D': 300, '32DE': 60, '3332': 40, '3352': 40, '3377': 120, '36E5': 100, '37A6': 120, '3DD9': 120, '467A': 80}       # {routine: calls}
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


def call(name, args=(), ds=None, offsets=None, script=None, junk=0, ss=None, watch=(), **regions):
    """A call: `ds` {address: byte}, `ss` {address: byte} of the stack segment, regions by name {offset: byte} (the offsets are absolute in the region), `offsets` {region: the offset its far pointer holds},
    `script` {stub: [answers]}, `junk` the seed of the regions' and the stack's junk, `watch` the windows (first, last) of the stack segment compared."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'junk': junk, 'script': dict(script or {}), 'offsets': dict(offsets or {}), 'watch': tuple(watch)}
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
    for at, v in spec['ds'].items():
        ds[at] = v
    for key, at in ORACLE.POINTERS.items():
        ds[at:at + 4] = spec['offsets'].get(key, 0).to_bytes(2, 'little') + ORACLE.REGIONS[key].to_bytes(2, 'little')
    regions = {}
    for i, key in enumerate(used):
        b = bytearray(ORACLE.junk_stack(spec['junk'] + 7 * i))          # (a copy: the probe memoizes the oracle's functions and the case writes into it)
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
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [the answer (AL or DX:AX) or None, BP, DS]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'])
    if 'error' not in got:
        got = {'value': [got['answer'], got['bp'], got['dsreg']], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, got, spec['watch'])}
    CACHE[key] = got
    return got


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    calls, out, answer = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'ss': bytes(out['ss']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': [answer, ORACLE.INIT['bp'], DS_SEG], 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new, spec['watch'])}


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


def put_text(d, at, text):
    """A Pascal string at `at`."""
    put(d, at, len(text))
    for i, c in enumerate(text):
        put(d, at + 1 + i, c)


def offset(rng):
    return rng.choice([0, 0, 2, 0x100, 0x1234, 0x7FFE, 0x8000, 0xF000, 0xFF00, 0xFFF0, rng.randrange(0, 65536, 2)])


def word_text(rng, length=None):
    length = rng.choice([0, 1, 3, 7, 10]) if length is None else length
    return bytes(rng.randrange(65, 91) for _ in range(length))


IDS = [0, 1, 2, 3, 7, 100, 201, 599, 601, 799, 0x3BE, 0x3FFF, 0x4001]
ROLES = [0, 1, 2, 3, 4, 0x7F, 0x80, 0xFF]
CLUBS = [1, 2, 3, 4, 5, 40, 80, 130, 255]
OUTS = ('names', 'country', 'initials', 'clubs', 'teams', 'fin', 'game', 'fix', 'table', 'staff')


class World:
    """The records a case builds, with the offsets of the far pointers."""

    def __init__(self, rng, manager=None, own=None, humans=None):
        self.rng = rng
        self.offs = {key: offset(rng) for key in OUTS}
        self.ds, self.ss = {0xDD64: rng.randrange(256), 0xDD65: rng.randrange(256)}, {}
        self.cells = {key: {} for key in OUTS}
        self.manager = rng.choice([1, 2]) if manager is None else manager
        put(self.cells['game'], self.offs['game'] + 4, self.manager)
        self.own = rng.choice(CLUBS) if own is None else own
        if humans is None:
            humans = (rng.choice([0, 3, 200]), rng.choice([0, 4, 201]))
        if humans is not False:
            self.ds[0xDCBA], self.ds[0xDCBB] = humans
        self.ds[0xDCB9 + self.manager] = self.own          # (the manager's club: for 1 and 2 it is one of the two human clubs)
        for r in range(-4, 8):                      # the role bases DS:02DC + role
            self.ds[0x2DC + r] = rng.choice([4, 8, 16, 0, 255, rng.randrange(256)])
        for level in range(-3, 9):                  # the colour of a league level
            self.ds[0xA23C + level] = rng.randrange(256)

    def staff(self, number, team=None, previous=None, level=None, role=None):
        rng, a = self.rng, self.offs['staff'] + 4 * number
        put(self.cells['staff'], a, rng.choice([0, self.own, rng.choice(CLUBS)]) if team is None else team)
        put(self.cells['staff'], a + 1, rng.choice([0, self.own, rng.choice(CLUBS)]) if previous is None else previous)
        put(self.cells['staff'], a + 2, rng.choice([0, 1, 58, 129, 176, 255]) if level is None else level)
        put(self.cells['staff'], a + 3, rng.choice([0, 1, 2, 3, rng.choice(ROLES)]) if role is None else role)

    def club(self, number, level=None, staff=()):
        """`staff` {kind: id}: the words +0x28 + 2 kind."""
        rec = self.offs['clubs'] + 62 * number - 62
        put(self.cells['clubs'], rec + 0x37, self.rng.choice([0, 1, 2, 4, 5, 0xFF, 0xFE]) if level is None else level)
        for kind, who in dict(staff).items():
            put(self.cells['clubs'], rec + 0x28 + 2 * kind, who, 2)

    def name(self, number, text=None):
        put_text(self.cells['names'], self.offs['names'] + 11 * number, word_text(self.rng) if text is None else text)

    def team(self, club, text=None):
        put_text(self.cells['teams'], self.offs['teams'] + 16 * club - 16, word_text(self.rng) if text is None else text)

    def spec(self, name, args, script=None, **more):
        regions = {key: self.cells[key] for key in ORACLE.ENTRIES[name][5]}
        return call(name, args, ds=self.ds, offsets=self.offs, script=script, junk=self.rng.randrange(1000), ss=self.ss, **{**regions, **more})


def case_2d98(rng, number=None, team=None, level=None, role=None, base=None):
    w = World(rng)
    number = rng.choice(IDS) if number is None else number
    w.staff(number, team=rng.choice([0, 1, 255]) if team is None else team, level=level, role=role)
    if base is not None:
        for r in range(-4, 8):
            w.ds[0x2DC + r] = base
    return w.spec('2D98', (number,))


def case_2ff3(rng, number=None, team=None, previous=None, level=None, role=None, country=None, humans=None, own=None, league=None):
    w = World(rng, humans=humans, own=own)
    number = rng.choice(IDS) if number is None else number
    w.staff(number, team=team, previous=previous, level=level, role=role)
    team_now = w.cells['staff'][(w.offs['staff'] + 4 * number) & 0xFFFF]
    if team_now:
        w.club(team_now, level=league)
    country = rng.choice([0, 1, 5, 128, 255]) if country is None else country
    put(w.cells['country'], w.offs['country'] + number, country)
    put_text(w.ds, 0x9A2C + 16 * country, word_text(rng))
    return w.spec('2FF3', (number, FRAME))


def case_311d(rng, number=None, team=None, previous=None, role=None, level=None, ranks=None, flag=None, yes=None, holder=None, money=None, name=None, manager=None, pool=None, own=None):
    """`ranks` the answers of `265B` (the manager's club, then the staff member's), `flag` the answer of `0098` (None: it returns the flag), `yes` the answer to the question."""
    w = World(rng, manager=manager, own=own)
    number = rng.choice(IDS[1:]) if number is None else number
    other = rng.choice([c for c in CLUBS if c != w.own])
    team = rng.choice([0, other, other, other, w.own]) if team is None else team
    previous = rng.choice([0, 0, other, w.own]) if previous is None else previous
    role = rng.choice([0, 1, 1, 2, 3, 0xFF, 0x80]) if role is None else role
    w.staff(number, team=team, previous=previous, role=role, level=level)
    w.name(number, name)
    holder = rng.choice([0, 0, 1, 50, 0xFFFF]) if holder is None else holder
    signed = role - 256 if role & 0x80 else role
    put(w.cells['clubs'], w.offs['clubs'] + 62 * w.own - 62 + 0x28 + 2 * signed, holder, 2)
    at = w.offs['fin'] + 0x5E * w.manager - 0x24
    put(w.cells['fin'], at, rng.choice([0, 1, 0xFFFF, 0xFFFFFFF0, 0xFFFFFFFF, rng.randrange(1 << 32)]) if money is None else money, 4)
    ranks = [rng.choice([0, 1, 2, 3, 0x7FFF, 0x8000, 0xFFFF]) for _ in range(2)] if ranks is None else list(ranks)
    script = {'1B55:265B': ranks, '232A:06E5': [rng.choice([1, 1, 1, 0, 0x100, 0x1FF]) if yes is None else yes], '01EF:2E68': [rng.randrange(65536) if pool is None else pool]}
    if flag is None and rng.random() < 0.15:
        flag = rng.choice([0, 1, 0x100])
    if flag is not None:
        script['232A:0098'] = [flag]
    return w.spec('311D', (number, FRAME), script=script)


def case_32de(rng, number=None, yes=None, name=None, manager=None):
    w = World(rng, manager=manager)
    number = rng.choice(IDS) if number is None else number
    w.name(number, name)
    return w.spec('32DE', (number, FRAME), script={'232A:06E5': [rng.choice([0, 1, 0xFF, 0x100]) if yes is None else yes]})


def case_role(name, rng, role=None):
    role = rng.choice([0, 1, 2, 3, 4, 5, 0x7F, 0x80, 0x81, 0xFE, 0xFF, rng.randrange(256)]) if role is None else role
    return call(name, (FRAME,), ds={0x27F: role}, junk=rng.randrange(1000))


def case_3377(rng, top=None, cursor=None, role=None, team=None, humans=None):
    """`top` the word DS:027C, `cursor` the byte DS:027E, `team` the team of the selected entry ('own' for the manager's club)."""
    w = World(rng, humans=humans)
    top = rng.choice([0, 1, 2, 5, 201, 0xFFEC, 0xFFED, 0xFFFF, rng.randrange(0, 700)]) if top is None else top
    cursor = rng.choice([1, 2, 10, 19, 20, 0, 255]) if cursor is None else cursor
    role = rng.choice([1, 2, 3, 0, 4, 0x80, 0xFF]) if role is None else role
    for r in (-1, -128, 0, 1, 2, 3, 4):
        put_text(w.ds, 0x279 + 13 * r, word_text(rng, rng.choice([1, 7, 12])))
    put(w.ds, 0x27C, top, 2)          # (after the role names: the name of the role 0 lies on these bytes)
    w.ds[0x27E], w.ds[0x27F] = cursor, role
    for n in range(top, top + 20):
        put(w.ds, 0xD1DA + 2 * n, rng.choice(IDS), 2)
    chosen = (cursor + top - 1) & 0xFFFF
    if not top <= chosen < top + 20:
        put(w.ds, 0xD1DA + 2 * chosen, rng.choice(IDS), 2)
    number = w.ds[(0xD1DA + 2 * chosen) & 0xFFFF] | w.ds[(0xD1DB + 2 * chosen) & 0xFFFF] << 8
    for who in IDS:
        w.staff(who)
        w.name(who)
        put(w.cells['initials'], w.offs['initials'] + who, rng.randrange(65, 91))
    team = rng.choice([None, 'own', 0]) if team is None else team
    if team is not None:
        put(w.cells['staff'], w.offs['staff'] + 4 * number, w.own if team == 'own' else team)
    for c in CLUBS:
        w.club(c)
    return w.spec('3377', (FRAME,), watch=FRAME_BYTES)


def case_36e5(rng, a=None, b=None, kind=None, humans=None, names=None, pool=None):
    w = World(rng, humans=False)
    a = rng.choice(CLUBS) if a is None else a
    b = rng.choice([c for c in CLUBS if c != a]) if b is None else b
    humans = rng.choice([(0, 0), (b, 0), (0, b), (a, b), (a, 0)]) if humans is None else humans
    w.ds[0xDCBA], w.ds[0xDCBB] = humans
    names = (None, None) if names is None else names
    w.team(a, names[0])
    w.team(b, names[1])
    put(w.ss, FRAME - 2, a, 2)
    put(w.ss, FRAME - 4, b, 2)
    kind = rng.choice([0, 1]) if kind is None else kind
    args = (kind | rng.choice([0, 0x4100]), rng.randrange(65536), rng.randrange(65536), FRAME)        # (the kind is pushed as a byte: the upper half is junk)
    return w.spec('36E5', args, script={'01EF:2E68': [rng.randrange(65536) if pool is None else pool]}, watch=FRAME_BYTES)


OFFSETS_OF_LEAGUE = {1: 0, 2: 16, 3: 32}


def case_37a6(rng, draws=None, ratings=None, humans=None, offsets=None):
    """`draws` the twelve answers of the draw, `ratings` (the lower halves', the others') of every staff member."""
    w = World(rng, humans=False)
    offs = OFFSETS_OF_LEAGUE if offsets is None else offsets
    for league, v in offs.items():
        w.ds[0x2AD + league] = v
    for slot in range(1, 81):
        w.ds[0xD7D5 + slot] = slot
    for slot in range(81, 280):
        w.ds[0xD7D5 + slot] = rng.randrange(1, 81)
    humans = (rng.choice([0, 0, rng.randrange(1, 81)]), rng.choice([0, rng.randrange(1, 81)])) if humans is None else humans
    w.ds[0xDCBA], w.ds[0xDCBB] = humans
    for c in range(81):
        w.club(c, staff={0: 2 * c + 1, 1: 2 * c + 2})
        w.team(c)
        for who in (2 * c + 1, 2 * c + 2):
            level = rng.choice([0, 1, 2, 100, 255]) if ratings is None else ratings[(c - 1) % 16 // 8 ^ 1]
            put(w.cells['staff'], w.offs['staff'] + 4 * who + 2, level)
    draws = [rng.randrange(1, 9) for _ in range(12)] if draws is None else list(draws)
    return w.spec('37A6', (), script={'232A:076D': draws, '01EF:2E68': [rng.randrange(65536) for _ in range(6)]})


def fixture(w, club, week, played, kind):
    at = w.offs['fix'] + 0xAE * club + 3 * week - 0xB1
    put(w.cells['fix'], at, played)
    put(w.cells['fix'], at + 2, kind)


def case_3dd9(rng, week=None, first=None, pattern=None, league=None):
    """`pattern` [(played byte, kind byte)] of the eight places."""
    w = World(rng)
    week = rng.choice([0, 1, 5, 28, 56, 57, rng.randrange(0, 57)]) if week is None else week
    first = rng.choice([1, 9, 17, 25, 33, 0, 8, 0xFFF8, 0xFFF9, 0xFFFF, rng.randrange(0, 200)]) if first is None else first
    pattern = [(rng.choice([0, 0, 0, 1, 255]), rng.choice([0x01, 0x11, 0xF1, 0x01, 0x02, 0x00, 0x21, 0x0F])) for _ in range(8)] if pattern is None else pattern
    for i in range(-1, 10):
        club = 1 + (i + 1) * 3 if rng.random() < 0.8 else rng.choice(CLUBS)
        w.ds[(0xD4FB + first + i) & 0xFFFF] = club
        if 0 <= i < 8:
            fixture(w, club, week, *pattern[i])
    top = w.ds[(0xD4FB + first) & 0xFFFF]
    level = rng.choice([0, 1, 2, 4, 5, 0xFF]) if league is None else league
    w.club(top, level=level)
    put_text(w.ds, 0xDCE6 + 16 * (level - 256 if level & 0x80 else level), word_text(rng, 12))
    put_text(w.ds, 0x8826 + 8 * week, word_text(rng, rng.choice([0, 3, 5])))
    return w.spec('3DD9', (week, first))


def case_467a(rng, first=None, league=None):
    w = World(rng)
    first = rng.choice([1, 17, 33, 0, 0xFFF0, 0xFFF1, 0xFFFF, rng.randrange(0, 200)]) if first is None else first
    for i in range(-1, 18):
        w.ds[(0xD7D5 + first + i) & 0xFFFF] = rng.choice(CLUBS + [0])
    top = rng.choice(CLUBS)
    w.ds[(0xD7D5 + first) & 0xFFFF] = top
    level = rng.choice([0, 1, 2, 4, 5, 0xFF]) if league is None else league
    w.club(top, level=level)
    put_text(w.ds, 0xDCE6 + 16 * (level - 256 if level & 0x80 else level), word_text(rng, 12))
    for at in (0xDD5C, 0xDD58):
        put(w.ds, at, rng.randrange(1 << 32), 4)
    return w.spec('467A', (first,))


CASES = {'2D98': case_2d98, '2FF3': case_2ff3, '311D': case_311d, '32DE': case_32de, '3332': lambda r: case_role('3332', r), '3352': lambda r: case_role('3352', r), '3377': case_3377,
         '36E5': case_36e5, '37A6': case_37a6, '3DD9': case_3dd9, '467A': case_467a}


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


named('2D98: a staff member without a team costs no bonus', case_2d98(r(1), 7, 0, 100, 1, 8))
named('2D98: ... with a team the bonus is 58 times the level times the role base', case_2d98(r(2), 7, 5, 116, 1, 8))
named('2FF3: an unemployed staff member shows Unemployed and None', case_2ff3(r(3), 7, team=0, previous=0, level=16, role=2))
named('2FF3: ... a staff member of a club shows both teams', case_2ff3(r(4), 7, team=5, previous=2, level=16, role=1))
named('311D: a previous team that is the manager\'s club refuses', case_311d(r(5), 7, team=5, previous=2, own=2, name=b'IVIC'))
named('311D: ... a staff member without a team agrees without asking the level', case_311d(r(6), 7, team=0, previous=0, own=2, role=1, yes=1, holder=0, name=b'IVIC'))
named('311D: ... a club of a higher level refuses', case_311d(r(7), 7, team=5, previous=0, own=2, ranks=(1, 2), name=b'IVIC'))
named('311D: ... a club of the same level agrees; the holder is sacked, the club he leaves takes one from the pool', case_311d(r(8), 7, team=5, previous=0, own=2, role=1, ranks=(2, 2), yes=1, holder=50, pool=300, name=b'IVIC'))
named('311D: ... a no leaves everything', case_311d(r(9), 7, team=0, previous=0, own=2, yes=0, name=b'IVIC'))
named('32DE: a yes sacks from the manager\'s club', case_32de(r(10), 7, 1, b'IVIC', 2))
named('32DE: ... a no does nothing', case_32de(r(11), 7, 0, b'IVIC', 2))
named('3332: after the role 3 comes 1', case_role('3332', r(12), 3))
named('3352: ... before the role 1 comes 3', case_role('3352', r(13), 1))
named('3377: twenty rows from the top, SACK over Hire for the manager\'s own staff', case_3377(r(14), 1, 3, 2, 'own'))
named('3377: ... a window that wraps the word lists nothing', case_3377(r(15), 0xFFED, 1, 1, 0))
named('36E5: a computer club gives up its staff member and takes one from the pool', case_36e5(r(16), 5, 40, 0, (0, 0)))
named('36E5: ... a human club is told and takes none', case_36e5(r(17), 5, 40, 1, (40, 0), (b'ARSENAL', b'CELTIC')))
named('37A6: six attempts, A rated below B, no human', case_37a6(r(18), [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6], (1, 2), (0, 0)))
named('37A6: ... a tie exchanges nothing', case_37a6(r(19), [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6], (2, 2), (0, 0)))
named('3DD9: the home sides of the week, from the row 6 in steps of 2', case_3dd9(r(20), 28, 1, [(0, 1), (0, 2), (1, 1), (0, 0x11), (0, 1), (0, 0), (0, 1), (0, 1)], 0))
named('467A: the division\'s name and its sixteen rows', case_467a(r(21), 17, 1))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for team, level, role in itertools.product((0, 1, 255), (0, 1, 255), (0, 1, 3, 0x7F, 0x80, 0xFF)):
        cases.append(case_2d98(rng, 7, team, level, role))
    for number in IDS:
        cases.append(case_2d98(rng, number, 4, 200, 1, 255))
    for team, previous, own, humans in itertools.product((0, 1, 5), (0, 2), (1, 5), ((0, 0), (1, 0), (0, 5))):
        cases.append(case_2ff3(rng, 7, team=team, previous=previous, own=own, humans=humans))
    for league in (0, 1, 4, 0x7F, 0x80, 0xFF):
        cases.append(case_2ff3(rng, 7, team=5, humans=(0, 0), league=league))
    for country, number in itertools.product((0, 1, 127, 128, 255), (7, 0x4001)):
        cases.append(case_2ff3(rng, number, country=country))
    for ranks in itertools.product((0, 1, 2, 0x7FFF, 0x8000, 0xFFFF), repeat=2):
        cases.append(case_311d(rng, team=5, previous=0, own=2, ranks=ranks, yes=1))
    for team, previous, holder, yes in itertools.product((0, 5, 2), (0, 2, 4), (0, 9), (0, 1)):
        cases.append(case_311d(rng, team=team, previous=previous, own=2, ranks=(3, 1), holder=holder, yes=yes))
    for flag, team in itertools.product((0, 1, 2, 0x100), (0, 5)):
        cases.append(case_311d(rng, team=team, previous=0, own=2, ranks=(2, 9), flag=flag, yes=1))
    for role, previous in itertools.product(ROLES, (0, 4)):
        cases.append(case_311d(rng, team=0, previous=previous, own=2, role=role, holder=11, yes=1))
    for money, manager in itertools.product((0, 0xFFFF, 0xFFFFFFFF, 0x7FFFFFFF), (0, 1, 2, 3)):
        cases.append(case_311d(rng, team=4, previous=0, own=2, ranks=(1, 1), money=money, level=255, manager=manager, yes=1))
    for length in (0, 1, 221, 222, 229, 230, 231, 249, 250, 251, 254, 255):          # the message is cut at 255 characters
        name = bytes(65 + i % 26 for i in range(length))
        cases.append(case_311d(rng, team=5, previous=2, own=2, name=name))
        cases.append(case_311d(rng, team=0, previous=0, own=2, yes=1, name=name))
        cases.append(case_32de(rng, 7, 1, name))
    for yes, manager in itertools.product((0, 1, 2, 0x100), (0, 1, 2, 3)):
        cases.append(case_32de(rng, 7, yes, None, manager))
    for role in range(256):
        cases.append(case_role('3332', rng, role))
        cases.append(case_role('3352', rng, role))
    for top, cursor in itertools.product((0, 1, 0xFFEB, 0xFFEC, 0xFFED, 0xFFFF), (0, 1, 20, 255)):
        cases.append(case_3377(rng, top, cursor, 1))
    for role in (0, 1, 2, 3, 4, 0x7F, 0x80, 0xFF):
        for team in ('own', 0, 77):
            cases.append(case_3377(rng, 1, 1, role, team))
    for a, b, humans in itertools.product((1, 40), (2, 255), ((0, 0), (1, 0), (2, 0), (0, 2), (0, 255), (40, 255))):
        cases.append(case_36e5(rng, a, b, 1, humans))
    for length in (0, 1, 226, 227, 228, 229, 250, 255):                   # the message is cut at 255 characters
        long = bytes(65 + i % 26 for i in range(length))
        cases.append(case_36e5(rng, 5, 40, 0, (40, 0), (b'ARSENAL', long)))
        cases.append(case_36e5(rng, 5, 40, 0, (40, 0), (long, b'CELTIC')))
    for draws in ([1] * 12, [8] * 12, [1, 8] * 6, [8, 1] * 6):
        for ratings in ((1, 2), (2, 2), (3, 2)):
            cases.append(case_37a6(rng, draws, ratings, (0, 0)))
    for humans in itertools.product((0, 9, 17), (0, 17, 25)):           # the clubs A and B of the first attempts are 9 and 17
        cases.append(case_37a6(rng, [1] * 12, (1, 2), humans))
    for k in range(6):
        cases.append(case_37a6(rng, offsets={1: 250, 2: 240 + k, 3: 100}))
    for week, first in itertools.product((0, 1, 28, 57, 300, 0x4000), (0, 1, 9, 0xFFF8, 0xFFF9, 0xFFFF)):
        cases.append(case_3dd9(rng, week, first))
    for place in range(8):
        for played, kind in ((0, 1), (1, 1), (0, 0), (0, 0x11), (0, 2), (0x80, 1)):
            pattern = [(1, 1)] * 8
            pattern[place] = (played, kind)
            cases.append(case_3dd9(rng, 20, 9, pattern))
    for league in (0, 1, 0x7F, 0x80, 0xFF):
        cases.append(case_3dd9(rng, 20, 9, league=league))
        cases.append(case_467a(rng, 9, league=league))
    for first in (0, 1, 17, 0xFFEF, 0xFFF0, 0xFFF1, 0xFFFF):
        cases.append(case_467a(rng, first))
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
    return {'task': 'T568', 'what': 'the answer, BP and DS at the return, the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, regions, the watched stack) by '
                                    '01EF:2D98, 2FF3, 311D, 32DE, 3332, 3352, 3377, 36E5, 37A6, 3DD9 and 467A run as machine code from the listing bytes',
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
    print(f'T568 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
