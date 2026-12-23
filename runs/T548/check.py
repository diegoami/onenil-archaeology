#!/usr/bin/env python3
"""T548: six routines of the segment `0006` read as machine code: the club's fixture list (`02CA`), the manager's nationality prompt (`0AA0`), the transfer log screen (`0C1E`), the game configuration box
(`10BF`), the main screen's left panel (`1197`) and the seasonal history loop (`1A67`): the listing they are run from, the rules the finding states (`model.py`) and the routines' machine code (the screen decoder,
the text printers, the keys and the other screens stubbed with scripted answers; the helpers and the runtime run as machine code).

    python3 runs/T548/check.py --check       the listing (digests of the routines and of the helpers run, every instruction of the six, the returns of the stubbed callees), the rules against the machine code on the
                                             named calls, on seeded random states and on the boundary calls (the calls, the data segment, the regions), the instructions the cases execute and the record
    python3 runs/T548/check.py --record      write season0006-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't548_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'season0006-r0002.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
NAMES = list(ORACLE.ENTRIES)
FUZZ = {'02CA': [(1, 120)], '0AA0': [(1, 120)], '0C1E': [(1, 200)], '10BF': [(1, 150)], '1197': [(1, 220)], '1A67': [(1, 150)]}       # {routine: [(seed, calls)]}
DS_SEG, START, FRAME = ORACLE.DS_SEG, ORACLE.START, ORACLE.FRAME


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


def call(name, args=(), ds=None, offsets=None, script=None, junk=0, ss=None, **regions):
    """A call: `ds` {address: byte}, `ss` {address: byte} of the stack segment, regions by name {offset: byte} (the offsets are absolute in the region), `offsets` {region: the offset its far pointer holds},
    `script` {stub: [answers]}, `junk` the seed of the regions' and the stack's junk."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {})}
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
    used = ORACLE.ENTRIES[name][4]
    for key, at in ORACLE.POINTERS.items():
        ds[at:at + 4] = spec['offsets'].get(key, 0).to_bytes(2, 'little') + ORACLE.REGIONS[key].to_bytes(2, 'little')
    at, seg = ORACLE.SHOWN
    ds[at:at + 4] = spec['offsets'].get('shown', 0).to_bytes(2, 'little') + seg.to_bytes(2, 'little')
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
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [BP, DS]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'])
    if 'error' not in got:
        got = {'value': [got['bp'], got['dsreg']], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, got)}
    CACHE[key] = got
    return got


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': [ORACLE.INIT['bp'], DS_SEG], 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new)}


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

LONGS = [0, 1, 9, 10, 99, 100, 999, 1000, 9999, 100000, 1000000, 999999999, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, -1, -999, -1000, -100000]
W = lambda v: v & 0xFFFF
BYTES = [0, 1, 2, 3, 5, 7, 8, 15, 16, 0x7F, 0x80, 0xFE, 0xFF]


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def pick_byte(rng):
    return rng.choice(BYTES + [rng.randrange(256)])


def pick_word(rng):
    return rng.choice([0, 1, 2, 100, 1994, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF, rng.randrange(65536)])


def long_value(rng):
    return rng.choice(LONGS + [rng.randrange(-2000000000, 2000000000), rng.randrange(-5000, 5000)]) & 0xFFFFFFFF


def offset(rng):
    return rng.choice([0, 0, 1, 2, 0x100, 0x1234, 0x7FFF, 0x8000, 0xF000, 0xFF00, 0xFFF0, rng.randrange(65536)])


def pstr_cells(rng, cells, at, length=None):
    n = rng.randrange(0, 12) if length is None else length
    put(cells, at, n)
    for i in range(n):
        put(cells, at + 1 + i, rng.randrange(32, 127))


def text(rng):
    return bytes(rng.randrange(32, 127) for _ in range(rng.randrange(0, 15)))


def colours(rng, addresses):
    return {a: rng.randrange(256) for a in addresses}


def case_02ca(rng, first=None, club=None, attendance=None, played=None, ticked=None):
    offs = {key: offset(rng) for key in ('scr', 'cal', 'game', 'clubs', 'att', 'score')}
    club = rng.choice([0, 1, 2, 80, 176, 200, 0x105]) if club is None else club
    first = rng.choice([0, 1, 2, 17, 33, 46, 47, 48, 49, 57, 58, 59, 60, 255, rng.randrange(256)]) if first is None else first
    game0 = rng.choice([max(first - 1, 0), min(first + rng.randrange(15), 255), pick_byte(rng), 255])
    ds = {0xE2: first, **colours(rng, (0xDA2, 0xDA3, 0xDD64, 0xDD65))}
    cal, att, score, clubs, game = {}, {}, {}, {}, {}
    put(game, offs['game'], game0)
    put(clubs, offs['clubs'] + 0x3E * club - 0x3E + 0x3A, rng.choice([0, 1, 1, 2, 0xFF]) if ticked is None else ticked)
    for week in range(first, min(first + 16, 62)):
        entry = offs['cal'] + 0xAE * club + 3 * week - 0xB1
        for k, v in enumerate((pick_byte(rng), rng.choice([0, 0, 1, 5, 80, 176, pick_byte(rng)]), (rng.choice([0, 1, 2, 3, 8, 15]) << 4) + rng.choice([0, 1, 2, 3, 15]) if played is None else played)):
            put(cal, entry + k, v)
        ds[0xA26A + week] = rng.choice([0, 0, 1, 5])
        for k in (1, 2):
            at = offs['att'] + 0xE8 * k + 4 * week - 0xEC
            put(att, at, pick_byte(rng))
            put(att, at + 1, pick_word(rng), 2)
            used = rng.choice([True, False, False]) if attendance is None else k in attendance
            put(att, at + 3, club if used else (club + 1) & 0xFF)
        put(score, offs['score'] + 0x3A * club + week - 0x3B, pick_byte(rng))
    for v in range(16):
        pstr_cells(rng, ds, 0xA244 + 8 * v, rng.randrange(0, 8))
    n = 20
    script = {'1B55:142B': [text(rng) for _ in range(n)], '1B55:3B02': [rng.randrange(256) for _ in range(n)], '1B55:0EE3': [rng.randrange(65536) for _ in range(n)],
              '1B55:1542': [rng.randrange(256) for _ in range(n)]}
    return call('02CA', (club,), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), cal=cal, att=att, score=score, clubs=clubs, game=game)


def case_0aa0(rng, chosen=None, word=None):
    offs = {'nat': offset(rng), 'scr': offset(rng), 'shown': offset(rng)}
    word = rng.choice([0, 1, 2, 0x80, 0x100, 0x1234, 0x8000, 0xFFFF, rng.randrange(65536)]) if word is None else word
    chosen = rng.choice([0, 0, 1, 0x80, 0xFF, rng.randrange(256)]) if chosen is None else chosen
    nat = {}
    put(nat, offs['nat'] + word, pick_byte(rng))
    return call('0AA0', (word,), ds={0xDCD8: pick_byte(rng)}, offsets=offs, script={'1B55:1C99': [chosen]}, junk=rng.randrange(1000), nat=nat)


def case_0c1e(rng, start=None, total=None, age=None, position=None, flag=None):
    offs = {key: offset(rng) for key in ('scr', 'game', 'log', 'names')}
    start = rng.choice([0, 1, 2, 7, 14, 0xFFF8, 0xFFF9, 0xFFFA, 0xFFFF, 0x7FFC, 0x8000, rng.randrange(500)]) if start is None else start
    total = rng.choice([W(start + rng.randrange(-2, 9)), W(start + rng.randrange(-2, 9)), 0, 0x7FFF, 0x8000, 0xFFFF]) if total is None else total
    human = rng.choice([0, 1, 2, 3])
    ds = {**colours(rng, (0x1E, 0x1F, 0xDD64, 0xDD65, 0x7C7E, 0x7C7F)), 0xDCDA: rng.randrange(256), 0xDCDB: rng.choice([0, 7, 0x7F, 0xFF])}
    for a in range(0x12 - 0x80, 0x12 + 0x80):
        ds[W(a)] = rng.randrange(256)
    log, names, game, ss = {}, {}, {}, {}
    put(game, offs['game'] + 4, human)
    put(ss, FRAME - 4, start, 2)
    put(ss, FRAME - 2, total, 2)
    surnames = []
    for index in range(start, start + 7):
        at = offs['log'] + 0x233A * human + 0x12 * index - 0x233A
        put(log, at, pick_byte(rng))
        put(log, at + 1, pick_word(rng), 2)
        f = rng.choice([0, 1, 1, 0x80, 0xFF, pick_byte(rng)]) if flag is None else flag
        put(log, at + 3, f)
        club = rng.choice([1, 2, 80, 176, 0, 0xFF])
        put(log, at + 4, club)
        put(log, at + 5, rng.choice([13, 14, 15, 16, 20, 33, 0, 255]) if age is None else age)
        p = rng.choice([0, 0, 1, 2, 5, 9, 0x80, 0xFF]) if position is None else position
        put(log, at + 6, p)
        put(log, at + 7, long_value(rng), 4)
        put(log, at + 0xB, pick_word(rng), 2)
        put(log, at + 0xD, pick_word(rng), 2)
        put(log, at + 0xF, rng.choice([0, 1, 2, 3, 0x100, 0x8000, 0xFFFF, pick_word(rng)]), 2)
        put(log, at + 0x11, pick_byte(rng))
        pstr_cells(rng, names, offs['names'] + 16 * club - 16, rng.randrange(0, 12))
        s = -(f & 0x80) * 2 + f
        for a, stride in ((4, 7), (0x14, 5)):
            pstr_cells(rng, ds, W(a + stride * s), rng.randrange(0, 5))
        ds[0x8708 + p] = rng.randrange(256)
        pstr_cells(rng, ds, 0x8724 + 0x13 * p, rng.randrange(0, 8))
        surnames.append(text(rng))
    script = {'1B55:44DC': surnames}
    return call('0C1E', (FRAME,), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), ss=ss, log=log, names=names, game=game)


def case_10bf(rng, keys=None, cursor=None, values=None):
    offs = {key: offset(rng) for key in ('scr', 'game')}
    cursor = rng.choice([1, 2, 3, 4, 5, 6, 0]) if cursor is None else cursor
    values = [rng.choice([0, 0, 1, 1, 2, 0x80, 0xFF]) for _ in range(5)] if values is None else values
    ds = {0x20: cursor, **{0x21 + k: rng.choice([1, 8, 10, 12, 14, 16, 18, 24, 0]) for k in range(0, 8)}, **colours(rng, (0xDD64, 0xDD65, 0xDE88, 0xDE89))}
    for a in range(-128, 128):
        ds[W(0xA2EA + a)] = rng.randrange(256)
    game = {}
    for k, v in enumerate(values):
        put(game, offs['game'] + 0xF2 + k, v)
    if keys is None:
        keys = [(rng.choice([1, 2, 3, 4, 5, 6, 6]), rng.choice([2, 2, 2, 1, 5, 6, 3, 0x20])) for _ in range(rng.randrange(0, 7))]
    return call('10BF', (), ds=ds, offsets=offs, script={'232A:0F8B': keys}, junk=rng.randrange(1000), game=game)


def case_1197(rng, club=None, answer=None, league=None, week=None):
    offs = {key: offset(rng) for key in ('scr', 'cal', 'game', 'clubs', 'pool', 'fin')}
    human = rng.choice([0, 1, 2, 3])
    club = rng.choice([0, 1, 2, 80, 176, 200]) if club is None else club
    week = rng.choice([0, 1, 20, 57, 254, 255, rng.randrange(256)]) if week is None else week
    opp = rng.choice([0, 1, 2, 80, 176, club, rng.randrange(256)])
    ds = {0xDCB9 + human: club, 0xDCDA: rng.randrange(256), 0xDCDB: rng.choice([0, 7, 0xFF]), **colours(rng, (0xDD64, 0xDD65))}
    game, cal, clubs, pool, fin = {}, {}, {}, {}, {}
    manager = rng.choice([0, 1, 2, 500, 0x2000, 0xFFFF])
    put(game, offs['game'], week)
    put(game, offs['game'] + 1, pick_byte(rng))
    put(game, offs['game'] + 4, human)
    put(game, offs['game'] + 3 + 2 * human, manager, 2)
    pstr_cells(rng, pool, offs['pool'] + 0xB * manager)
    put(fin, offs['fin'] + 0x5E * human - 0xC, long_value(rng), 4)
    mine = offs['clubs'] + 0x3E * club - 0x3E
    put(clubs, mine + 0x36, pick_byte(rng))
    entry = offs['cal'] + 0xAE * club + 3 * (week + 1) - 0xB1
    put(cal, entry, pick_byte(rng))
    put(cal, entry + 1, opp)
    put(cal, entry + 2, pick_byte(rng))
    theirs = offs['clubs'] + 0x3E * opp - 0x3E
    other_manager = rng.choice([0, 1, 176, 0x1234, 0xFFFF])
    put(clubs, theirs + 0x28, other_manager, 2)
    lg = rng.choice([0, 1, 3, 4, 5, 6, 0x7F, 0x80, 0xFF]) if league is None else league
    put(clubs, theirs + 0x37, lg)
    put(clubs, theirs + 0x36, pick_byte(rng))
    pstr_cells(rng, pool, offs['pool'] + 0xB * other_manager)
    pstr_cells(rng, ds, W(0xDCE6 + 16 * (lg - ((lg & 0x80) << 1))), rng.randrange(0, 12))
    for v in range(16):
        pstr_cells(rng, ds, 0xA244 + 8 * v, rng.randrange(0, 8))
    answer = rng.choice([0, 0, 0, 1, 2, 0x80]) if answer is None else answer
    script = {'1B55:0EE3': [rng.randrange(65536), rng.randrange(65536)], '1B55:142B': [text(rng)], '1B55:40DF': [answer]}
    return call('1197', (), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), game=game, cal=cal, clubs=clubs, pool=pool, fin=fin)


def case_1a67(rng, records=None, keys=None, viewer=None, year=None):
    offs = {key: offset(rng) for key in ('scr', 'hist', 'shown')}
    if records is None:
        records = rng.choice([[], [], [1], [30], [31], [1, 2], list(range(1, 31)), sorted(rng.sample(range(1, 32), 5))])
    hist = {}
    for n in range(1, 33):
        base = offs['hist'] + 0x3B * n - 0x3B
        put(hist, base + 0x18, rng.choice([1, 0x80, 0xFF]) if n in records else 0)
        put(hist, base + 0x27, rng.choice([2, 3, 1995, 1997, 2000, 2001, 2002, 2102, 0, 1, 0xFFFF, pick_word(rng)]) if year is None else year, 2)
    if keys is None:
        keys = [rng.choice([2, 2, 2, 5, 6, 3, 0x20]) for _ in range(rng.randrange(0, 6))]
    steps = [rng.choice([1, 2, 3, 30, rng.randrange(1, 31)]) for _ in range(8)]
    viewers = [rng.choice([0, 0, 0, 2, 3, 1]) for _ in range(8)] if viewer is None else viewer
    names = [bytes(rng.randrange(65, 91) for _ in range(rng.randrange(0, 15))) for _ in range(8)]
    script = {'232A:099B': keys, '232A:0E60': steps, '0006:14E2': viewers, '1B55:795A': names}
    return call('1A67', (), ds=colours(rng, (0xDE88, 0xDE89)), offsets=offs, script=script, junk=rng.randrange(1000), hist=hist)


CASES = {'02CA': case_02ca, '0AA0': case_0aa0, '0C1E': case_0c1e, '10BF': case_10bf, '1197': case_1197, '1A67': case_1a67}


def random_cases():
    cases = []
    for name in NAMES:
        for seed, count in FUZZ[name]:
            rng = random.Random(seed * 7919 + int(name, 16))
            cases += [CASES[name](rng) for _ in range(count)]
    return cases


# ---------------------------------------------------------------- the named calls (the claims the finding states, each a call the record holds)

NAMED = []


def named(claim, case):
    NAMED.append((claim,) + case)


def r(seed):
    return random.Random(seed)


named('02CA: the first week 1: PgDn only is marked (DS:E2 below 0x2F, not above 1); the sixteen weeks 1 to 16 from the row 4', case_02ca(r(1), 1, 5))
named('02CA: ... the first week 17: both footer keys are marked', case_02ca(r(2), 17, 5))
named('02CA: ... the first week 49: PgUp only; the weeks end at 58', case_02ca(r(3), 49, 5))
named('02CA: ... the first week 59 lists nothing', case_02ca(r(4), 59, 5))
named('02CA: ... an attendance record of each of the two blocks is drawn, the second over the first; no date', case_02ca(r(5), 33, 5, attendance=(1, 2)))
named('02CA: ... no record of the club: the date (3B02)', case_02ca(r(6), 33, 5, attendance=()))
named('02CA: ... a score byte is drawn when the status high nibble is above 1 (0x10 is not)', case_02ca(r(7), 17, 5, played=0x10))
named('02CA: ... and 0x20 is', case_02ca(r(8), 17, 5, played=0x20))
named('0AA0: the default byte of the country is written first, then the answer of 1C99 when it is not 0', case_0aa0(r(9), 7, 130))
named('0AA0: ... the answer 0 leaves the league\'s byte', case_0aa0(r(10), 0, 130))
named('0C1E: seven entries from the start index, rows 3, 6, 9 ...; a goalkeeper (byte 6 = 0) has his second word in parentheses', case_0c1e(r(11), 1, 7, age=20, position=0, flag=1))
named('0C1E: ... another position has it plain', case_0c1e(r(12), 1, 7, age=20, position=5, flag=0))
named('0C1E: ... an entry of age 14 or less is not shown and takes no row', case_0c1e(r(13), 1, 7, age=14))
named('0C1E: ... an entry beyond the total is not shown', case_0c1e(r(14), 1, 3, age=20))
named('0C1E: ... a total with the top bit set shows nothing', case_0c1e(r(15), 1, 0x8000, age=20))
named('10BF: Escape at once: the box is drawn once', case_10bf(r(16), [], 1))
named('10BF: ... Return on the row 2 toggles the setting and draws again; Return on the row 6 ends', case_10bf(r(17), [(2, 2), (6, 2)], 1, [1, 0, 1, 1, 1]))
named('10BF: ... Return toggles any value other than 0 to 0', case_10bf(r(18), [(5, 2), (5, 2)], 5, [0, 0, 0, 0, 0x80]))
named('1197: no club: the manager only', case_1197(r(19), club=0))
named('1197: a match: the opponent\'s byte +3A is set to 1, its manager, league, place and venue', case_1197(r(20), club=5, answer=0, league=2, week=9))
named('1197: ... a league byte of 5 or more (signed) hides the place', case_1197(r(21), club=5, answer=0, league=5, week=9))
named('1197: ... 40DF answers 1: nothing after the competition label', case_1197(r(22), club=5, answer=1, week=9))
named('1A67: no record in use: the message and the end', case_1a67(r(23), records=[]))
named('1A67: ... a record in use: the list, Return opens SAVE.yy named from the record\'s word +27 less 2', case_1a67(r(24), records=[1], keys=[2], viewer=[0], year=1997))
named('1A67: ... the viewer leaving the key 1 ends the list', case_1a67(r(25), records=[1], keys=[2], viewer=[1], year=2001))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for first in (0, 1, 2, 3, 0x2E, 0x2F, 0x30, 57, 58, 59, 255):
        cases.append(case_02ca(rng, first, 5))
    for club, ticked in itertools.product((1, 5, 0x105), (0, 1, 2)):
        cases.append(case_02ca(rng, 17, club, ticked=ticked))
    for played in (0x00, 0x10, 0x1F, 0x20, 0x2F, 0x30, 0x70, 0x80, 0xF0):
        cases.append(case_02ca(rng, 1, 5, played=played))
    for attendance in ((), (1,), (2,), (1, 2)):
        cases.append(case_02ca(rng, 1, 5, attendance=attendance))
    for chosen, word in itertools.product((0, 1, 0x100 - 1), (0, 1, 0x1234)):
        cases.append(case_0aa0(rng, chosen, word))
    for start, total in itertools.product((0, 1, 2, 0x7FFA, 0x8000, 0xFFF8, 0xFFF9, 0xFFFF), (0, 1, 6, 7, 0x7FFF, 0x8000, 0x8001, 0xFFFF)):
        cases.append(case_0c1e(rng, start, total, age=20))
    for age, position, flag in itertools.product((14, 15, 16), (0, 1, 0xFF), (0, 1, 0x80)):
        cases.append(case_0c1e(rng, 1, 7, age, position, flag))
    for row, key in itertools.product(range(0, 8), (1, 2, 3)):
        cases.append(case_10bf(rng, [(row, key)], 1, [0, 1, 2, 0x80, 0xFF]))
    for week, answer in itertools.product((0, 1, 57, 254, 255), (0, 1, 0x80)):
        cases.append(case_1197(rng, club=5, answer=answer, week=week))
    for league in (0, 4, 5, 6, 0x7F, 0x80, 0x81, 0xFF):
        cases.append(case_1197(rng, club=5, answer=0, league=league))
    for club in (0, 1, 2, 255):
        cases.append(case_1197(rng, club=club, answer=0))
    for records in ([], [1], [30], [31], [1, 31], list(range(1, 31))):
        cases.append(case_1a67(rng, records, keys=[2, 5, 2]))
    for year in (0, 1, 2, 3, 100, 101, 102, 1995, 1997, 2001, 2002, 2101, 0xFFFF):
        cases.append(case_1a67(rng, [1], keys=[2], viewer=[0], year=year))
    for key, viewer in itertools.product((0, 1, 2, 3, 5), (0, 1, 2)):
        cases.append(case_1a67(rng, [1, 2], keys=[key], viewer=[viewer]))
    for name, args, spec in (case_02ca(rng, 1, 5, played=0x20, attendance=()), case_0aa0(rng, 1, 7), case_1197(rng, club=5, answer=0), case_1a67(rng, [1], keys=[2], viewer=[1])):
        cases.append((name, args, {**spec, 'script': {k: v for k, v in spec['script'].items() if k in ('232A:099B',)}}))          # no answers: each stub's default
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

DEAD = {}


def instructions(name):
    """The addresses of the instructions of the routine (the cited ones; `10BF` with its tick routine `108F`)."""
    lo, hi = ORACLE.ENTRIES[name][0], ORACLE.ENTRIES[name][3]
    return [int(address, 16) for part, address, _ in CITED if part.startswith('seg_0006') and lo <= int(address, 16) <= hi]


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
    return {'task': 'T548', 'what': 'BP and DS at the return, the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, regions) by 0006:02CA, 0AA0, 0C1E, '
                                    '10BF, 1197 and 1A67 run as machine code from the listing bytes',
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
    print(f'T548 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
