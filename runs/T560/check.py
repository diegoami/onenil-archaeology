#!/usr/bin/env python3
"""T560: six routines of the season screens read as machine code: the manager's name prompt (`0006:0002`), the viewer of a past season (`0006:14E2`), the history page's round name (`0006:16B7`), club field
(`0006:175A`) and page (`0006:17DC`) and the load of a game file by name (`1B55:7A5D`): the listing they are run from, the rules the finding states (`model.py`) and the routines' machine code (the editor,
the files, the screens, the menu and the key wait stubbed with scripted answers; the runtime and the small helpers run as machine code).

    python3 runs/T560/check.py --check       the listing (digests of the routines and of the helpers run, every instruction of the six, the returns of the stubbed callees), the rules against the machine code on the
                                             named calls, on seeded random states and on the boundary calls (the calls, the data segment, the regions, the watched stack), the instructions executed and the record
    python3 runs/T560/check.py --record      write season0006-list-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't560_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'season0006-list-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
NAMES = list(ORACLE.ENTRIES)
FUZZ = {'0002': [(1, 400)], '14E2': [(1, 200)], '16B7': [(1, 300)], '175A': [(1, 150)], '17DC': [(1, 150)], '7A5D': [(1, 300)]}       # {routine: [(seed, calls)]}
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
    `script` {stub: [answers]}, `junk` the seed of the regions' and the stack's junk, `watch` the windows (first, last) of the stack segment that are compared."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {}), 'watch': tuple(watch)}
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
    used = ORACLE.ENTRIES[name][5]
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
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [BP, DS]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'])
    if 'error' not in got:
        got = {'value': [got['bp'], got['dsreg']], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, got, spec['watch'])}
    CACHE[key] = got
    return got


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'ss': bytes(out['ss']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': [ORACLE.INIT['bp'], DS_SEG], 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new, spec['watch'])}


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

W = lambda v: v & 0xFFFF
BYTES = [0, 1, 2, 3, 5, 7, 8, 15, 16, 0x7F, 0x80, 0xFE, 0xFF]
NAME_AT = 0x9000          # where a case's name string lies in the stack segment
RESULT_AT = 0x9100        # where 16B7's result goes


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def put_text(d, at, text, length=None):
    put(d, at, len(text) if length is None else length)
    for i, b in enumerate(text):
        put(d, at + 1 + i, b)


def pick_byte(rng):
    return rng.choice(BYTES + [rng.randrange(256)])


def offset(rng):
    return rng.choice([0, 0, 1, 2, 0x100, 0x1234, 0x7FFF, 0x8000, 0xF000, 0xFF00, 0xFFF0, rng.randrange(0, 65536, 2)])


def chars(rng, n):
    return bytes(rng.choice([0x20, 0x20, rng.randrange(0x21, 127), rng.randrange(0x61, 0x7B), 0x41, rng.randrange(256)]) for _ in range(n))


def text_of_length(rng, lengths):
    return chars(rng, rng.choice(lengths))


# ---- 0002

def case_0002(rng, manager=None, row=None, column=None, source=None, typed=None, nation=None, entry=None, initial=None):
    offs = {key: offset(rng) for key in ('pool', 'ini', 'nat')}
    manager = rng.choice([0, 1, 2, 3, 176, 200, 0x1000, 0x1747, 0x8000, 0xFFFF]) if manager is None else manager
    row = rng.choice([0, 0x17, 0x17, 0x17, 5, 0x117, 0x100]) if row is None else row
    column = rng.choice([4, 4, 0, 70, 250, 255, 0xFFF4, 0x105]) if column is None else column
    source = text_of_length(rng, [0, 1, 2, 5, 10, 11, 12, 13, 20]) if source is None else source
    nation = rng.choice([0, 0, 1, 7, 0xFF, 0x100, 0x1234]) if nation is None else nation
    entry = text_of_length(rng, [0, 1, 2, 5, 8, 9, 10, 11, 20, 252, 253, 254, 255]) if entry is None else entry
    initial = pick_byte(rng) if initial is None else initial
    pool, ini, ss = {}, {}, {}
    put_text(pool, offs['pool'] + 11 * manager, entry)
    put(ini, offs['ini'] + manager, initial)
    put_text(ss, NAME_AT, source)
    if typed is None and rng.random() < 0.85:
        n = rng.choice([0, 1, 2, 3, 5, 9, 10, 11, 12])
        typed = bytes([n]) + chars(rng, n)
        if rng.random() < 0.3 and n > 1:
            typed = typed[:2] + b' ' + typed[3:]
        typed += chars(rng, rng.choice([0, 0, 2, max(0, 3 - len(typed))]))      # stale bytes past the length
    script = {} if typed is None else {'232A:0C5C': [typed]}
    ds = {0xDD64: rng.randrange(256)}
    return call('0002', (manager, row, column, SS_SEG, NAME_AT, nation), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), ss=ss, pool=pool, ini=ini)


# ---- 14E2

def case_14e2(rng, name=None, opens=None, menu=None, loads=None, human=None, club=None, title=None, cursor=None):
    offs = {'game': offset(rng)}
    name = text_of_length(rng, [0, 1, 8, 9, 11, 12, 13, 20]) if name is None else name
    human = rng.choice([1, 2, 1, 2, 0, 3, 0xFF, 0x80]) if human is None else human
    cursor = rng.choice([1, 2, 3, 7, 0, 0xFF, 0x80]) if cursor is None else cursor
    club = rng.choice([0, 1, 130, 200, 0xFF, 0]) if club is None else club
    opens = rng.choice([1, 1, 1, 0, 0xFF, 2]) if opens is None else opens
    ss, game, ds = {}, {}, {0x28: cursor, 0xDD64: rng.randrange(256), 0xDD65: rng.randrange(256)}
    put_text(ss, NAME_AT, name)
    put(game, offs['game'] + 4, human)
    ds[W(0xDCB9 + human)] = club
    for k in (0, 1, 2, 3, 5, 6, 7, 8, 9, 0x80, 0xFF, cursor):
        ds[0x29 + k] = pick_byte(rng)
    put_text(ds, 0xD731, text_of_length(rng, [0, 3, 9, 12]))
    ds[0x8606], ds[0xDE8A], ds[0xDE88], ds[0xDE89] = (rng.randrange(256) for _ in range(4))
    if menu is None:
        menu = [(rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 0x80, 0xFF, cursor]), rng.choice([2, 2, 2, 2, 0xD, 3, 0, 5, 1, 0x82])) for _ in range(rng.randrange(0, 8))]
    loads = [rng.choice([None, pick_byte(rng), human]) for _ in range(2)] if loads is None else loads
    titles = [chars(rng, rng.choice([0, 3, 12])) for _ in range(3)] if title is None else title
    script = {'232A:1250': [opens], '232A:0F8B': menu, '1B55:7A5D': loads, '1B55:795A': titles}
    return call('14E2', (SS_SEG, NAME_AT), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), ss=ss, game=game)


# ---- the history page

def history(rng, offs, cursor, record=None, human=None):
    """The record under the cursor, random bytes, and the week-state record's human byte."""
    cells, game = {}, {}
    human = rng.choice([1, 2, 1, 0, 3, 0xFF]) if human is None else human
    put(game, offs['game'] + 4, human)
    start = offs['hist'] + 0x3B * cursor - 0x3B
    for i in range(0x3B):
        put(cells, start + i, rng.choice([0, 1, 2, pick_byte(rng), rng.randrange(1, 200)]) if record is None else record.get(i, 0))
    return cells, game, human, start


def case_16b7(rng, value=None, kind=None, cursor=None, hit=None, human=None, same=None, strings=True):
    offs = {key: offset(rng) for key in ('hist', 'game')}
    cursor = rng.choice([1, 2, 30, 0, 0xFF, 17]) if cursor is None else cursor
    kind = rng.choice([3, 4, 6, 7, 8, 3, 4, 6, 7, 8, 2, 5, 9, 0, 0x80, 0xFF, 0x103, 0x80 + 3]) if kind is None else kind
    value = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 0xFF, rng.randrange(256), 0x1234, 0xFFFE, 0xFF39, 0xFF43]) if value is None else value
    cells, game, human, start = history(rng, offs, cursor, human=human)
    hit = rng.random() < 0.6 if hit is None else hit
    ds = {}
    if hit:            # the round 8 (the final): through the number, or through the kind's table
        k = kind & 0xFF
        if 3 <= k <= 4:
            value = 6
        else:
            ds[W(value + (0xC7 if k == 6 else 0xBD))] = 8
        own = pick_byte(rng)
        put(cells, start + 9 * human + 0x22, own)
        same = rng.random() < 0.5 if same is None else same
        s = k - 0x100 if k & 0x80 else k
        if same:
            put(cells, start + 2 * s - 5, own)
    for i in (8, 10) if strings else ():       # (else the data segment's own strings)
        put_text(ds, 0x24 + 14 * i, chars(rng, rng.choice([0, 5, 13, 15, 20])))
    ss = {FRAME - 1: cursor}
    return call('16B7', (SS_SEG, RESULT_AT, value, kind, FRAME), ds=ds, offsets=offs, junk=rng.randrange(1000), ss=ss, watch=[(RESULT_AT, RESULT_AT + 17)], hist=cells, game=game)


def club_names(rng, offs, clubs):
    names = {}
    for c in clubs:
        put_text(names, offs['names'] + 16 * c - 16, chars(rng, rng.choice([0, 1, 7, 14, 15])))
    return names


def case_175a(rng, club=None, colour=None, row=None, column=None, cursor=None, own=None, answer=None, human=None):
    offs = {key: offset(rng) for key in ('hist', 'game', 'names')}
    cursor = rng.choice([1, 2, 30, 0, 0xFF]) if cursor is None else cursor
    club = rng.choice([1, 2, 176, 0, 0x100, 0x1001, 0xFFFF, rng.randrange(1, 201)]) if club is None else club
    colour = rng.choice([0, 1, 0xE, 0xF, 0x100, 0x1234]) if colour is None else colour
    row = rng.choice([1, 4, 17, 0x17, 0x118, 0xFF]) if row is None else row
    column = rng.choice([5, 0x3B, 0x4C, 0, 0x105]) if column is None else column
    cells, game, human, start = history(rng, offs, cursor, human=human)
    own = rng.choice([club & 0xFF, pick_byte(rng), club & 0xFF]) if own is None else own
    put(cells, start + 9 * human + 0x22, own)
    ds = {0xDD64: rng.randrange(256), 0xDD65: rng.randrange(256)}
    script = {} if answer is False else {'1B55:0EE3': [rng.randrange(65536) if answer is None else answer]}
    return call('175A', (club, colour, row, column, FRAME), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), ss={FRAME - 1: cursor}, hist=cells, game=game,
                names=club_names(rng, offs, [club]))


def case_17dc(rng, cursor=None, record=None, human=None, year=None, own_club=None, level=None, place=None, rounds=None, hit=None):
    offs = {key: offset(rng) for key in ('hist', 'game', 'names')}
    cursor = rng.choice([1, 2, 30, 0, 0xFF]) if cursor is None else cursor
    cells, game, human, start = history(rng, offs, cursor, record, human=human)
    own = start + 9 * human + 0x20
    year = rng.choice([1994, 1996, 2000, 2001, 2002, 2003, 2009, 2010, 2099, 2100, 0, 1, 2, 3, 0xFFFF, rng.randrange(65536)]) if year is None else year
    put(cells, start + 0x27, year, 2)
    put(cells, own + 2, rng.choice([0, 1, 5, 130, 200]) if own_club is None else own_club)
    put(cells, own, rng.choice([0, 1, 2, 3, 4, 0x80, 0xFF, 5]) if level is None else level)
    put(cells, own + 1, rng.choice([0, 1, 9, 10, 99, 100, 255]) if place is None else place)
    for k in range(3, 9):
        put(cells, own + k, rng.choice([0, 0, 1, 2, 3, 6, 8, pick_byte(rng)]) if rounds is None else rounds)
    if hit is None:
        hit = rng.random() < 0.5
    ds = {0xDD64: rng.randrange(256), 0xDD65: rng.randrange(256)}
    if hit:            # one kind's round is the final, the winner the own club (or not)
        kind = rng.choice([3, 4, 6, 7, 8])
        value = 6 if kind <= 4 else 1
        put(cells, own + kind, value)
        if kind > 4:
            ds[W(value + (0xC7 if kind == 6 else 0xBD))] = 8
        put(cells, start + 2 * kind - 5, rng.choice([cells[W(own + 2)], cells[W(own + 2)], pick_byte(rng)]))
    for a in list(range(0xD4, 0xD1 + 9)) + list(range(0xDA, 0xDF)) + list(range(0xA23B, 0xA241)):
        ds[a] = rng.randrange(256)
    for d in range(5):
        put_text(ds, 0xDCE6 + 16 * d, chars(rng, rng.choice([0, 5, 14, 15])))
    clubs = set(cells.values()) | {0}
    script = {'1B55:0EE3': [rng.randrange(65536) for _ in range(30)]}
    return call('17DC', (FRAME,), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), ss={FRAME - 1: cursor}, hist=cells, game=game, names=club_names(rng, offs, clubs))


# ---- 7A5D

def case_7a5d(rng, name=None, dirs=None, path=None, loads=None, retries=None, from_ds=None):
    name = text_of_length(rng, [0, 1, 9, 11, 12, 13, 25]) if name is None else name
    dirs = text_of_length(rng, [0, 1, 3, 20, 50, 68, 69, 80, 81, 200, 255]) if dirs is None else dirs
    path = text_of_length(rng, [0, 3, 20, 79, 80, 81, 255]) if path is None else path
    ds = {a: rng.randrange(256) for a in range(0xD6EC, 0xD790)}
    put_text(ds, 0xD6EC, dirs)
    put_text(ds, 0xD73E, path)
    from_ds = rng.random() < 0.4 if from_ds is None else from_ds
    ss = {}
    if from_ds:
        put_text(ds, 0xD731, name)
        args = (DS_SEG, 0xD731)
    else:
        put_text(ss, NAME_AT, name)
        args = (SS_SEG, NAME_AT)

    def writes():
        return {rng.choice([0xD6EC, 0xD6ED, 0xD731, 0xD732, 0xD73D, 0xD73E, 0xD73F, 0xD78E, 0xD790, 0x8606, 0xD800]): pick_byte(rng) for _ in range(rng.randrange(0, 5))}

    if loads is None:
        fails = rng.choice([0, 0, 1, 2, 3])
        loads = [(0, writes()) for _ in range(fails)] + [(rng.choice([1, 2, 0xFF]), writes())]
    if retries is None:
        retries = [rng.choice([1, 1, 0xFF, 0]) for _ in range(len(loads))]
    return call('7A5D', args, ds=ds, script={'1B55:0C3A': loads, '232A:1194': retries}, junk=rng.randrange(1000), ss=ss)


CASES = {'0002': case_0002, '14E2': case_14e2, '16B7': case_16b7, '175A': case_175a, '17DC': case_17dc, '7A5D': case_7a5d}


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


named('0002: the row 0x17 edits: the prompt starts as initial, blank and surname cut at 12; the initial is byte 1, the surname what follows it and its blank',
      case_0002(r(1), 5, 0x17, 4, b'', b'\x0aC Anderson', 0, b'Dalglish', 0x4B))
named('0002: ... an emptied name: the initial is a stale byte, the surname empty; the old first letter is made a capital', case_0002(r(2), 5, 0x17, 4, b'', b'\x00', 0, b'dalglish', 0x4B))
named('0002: ... no blank after the initial: only the initial is taken off', case_0002(r(3), 5, 0x17, 4, b'', b'\x07WSmith ', 0, b'Smith', 0x57))
named('0002: the row 0 asks nothing: the name is the one passed, cut at 12; the surname at 10', case_0002(r(4), 7, 0, 4, b'F Capellooooooooo', None, 3, b'Capello', 0x46))
named('0002: ... a row whose low byte is 0 but not the word asks (the test is the word)', case_0002(r(5), 7, 0x100, 4, b'A Ferguson', b'\x03X Y', 0, b'Old', 0x41))
named('14E2: no file: the notice and its wait, nothing else', case_14e2(r(6), b'SAVE1.95', 0, [], None, 1, 5))
named('14E2: ... the file opens: the game is saved, the file loaded, the human number kept, the menu until Escape, then the game DS:D731 names is loaded',
      case_14e2(r(7), b'SAVE1.95', 1, [], [2, 3], 1, 5, cursor=1))
named('14E2: ... Return on the rows 1 to 6 runs the six screens, row 7 leaves; 0x0D runs 3108', case_14e2(r(8), b'SAVE1.95', 1, [(k, 2) for k in (1, 2, 3, 4, 5, 6)] + [(0, 0xD), (7, 2)], [1, 1], 1, 5, cursor=1))
named('14E2: ... with no club the other panel', case_14e2(r(9), b'SAVE1.95', 1, [], None, 2, 0))
named('16B7: the round of the kinds 3 and 4 is the number plus two', case_16b7(r(10), 2, 3, 1, False, strings=False))
named('16B7: ... of the kind 6 the table DS:00C7, of the others DS:00BD', case_16b7(r(11), 1, 6, 1, False, strings=False))
named('16B7: ... the final of an own club that is the winner is the string 10', case_16b7(r(12), 6, 3, 1, True, same=True, human=1, strings=False))
named('16B7: ... of another club, the string 8', case_16b7(r(13), 6, 3, 1, True, same=False, human=1, strings=False))
named('175A: the own club in white, else the colour given', case_175a(r(14), 5, 0xE, 4, 0x3B, 1, 5, 7, 1))
named('175A: ... another club', case_175a(r(15), 6, 0xE, 4, 0x3B, 1, 5, 7, 1))
named('17DC: a full record: the year, five cups, five leagues, the own-club block', case_17dc(r(16), 1, human=1, year=1996, own_club=5, level=1, place=2, rounds=2, hit=False))
named('17DC: ... no own club: no block', case_17dc(r(17), 1, human=1, year=2003, own_club=0))
named('17DC: ... the year 2000 shows 1997/98, the last two digits padded with a 0', case_17dc(r(18), 1, human=1, year=2000, own_club=0))
named('7A5D: the file loads at once: the name goes to DS:D731 during the load, the record and the path are put back', case_7a5d(r(19), b'SAVE1.95', b'C:\\', b'C:\\SAVE1.1-0', [(1, {})], [], False))
named('7A5D: ... a failed load is tried again while the retry answers yes', case_7a5d(r(20), b'SAVE1.95', b'C:\\', b'C:\\SAVE1.1-0', [(0, {}), (0, {}), (1, {})], [1, 1], False))
named('7A5D: ... and given up when it answers no', case_7a5d(r(21), b'SAVE1.95', b'C:\\', b'C:\\SAVE1.1-0', [(0, {0xD6EC: 9})], [0], False))
named('7A5D: ... the name read from DS:D731 itself (the viewer\'s second load)', case_7a5d(r(22), b'SAVE1.1-0', b'C:\\', b'C:\\SAVE1.95', [(1, {})], [], True))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for row, typed in itertools.product((0, 1, 0x17, 0x100), (None, b'\x00ab', b'\x01a b', b'\x02 b', b'\x02a ', b'\x0cabcdefghijkl', b'\x0ca bcdefghijk')):
        cases.append(case_0002(rng, 3, row, typed=typed, entry=b'zed', source=b'q r'))
    for n in (0, 1, 9, 10, 11, 12, 13):
        cases.append(case_0002(rng, 2, 0, source=b'x' * n, entry=b'', nation=1))
        cases.append(case_0002(rng, 2, 0, source=b'x ' * n, entry=b'e' * n, nation=0))
    for first in (0x60, 0x61, 0x7A, 0x7B, 0x41, 0xE1, 0x00):
        cases.append(case_0002(rng, 4, 0x17, typed=b'\x00', entry=bytes([first]) + b'x'))
    for n in (250, 252, 253, 254, 255):
        cases.append(case_0002(rng, 4, 0, entry=b'p' * n, source=b'A B'))
        cases.append(case_0002(rng, 4, 0x17, entry=b'p' * n, typed=None))
    for opens, human, club in itertools.product((0, 1, 2), (0, 1, 2), (0, 1)):
        cases.append(case_14e2(rng, b'N.95', opens, [], None, human, club))
    for row, key in itertools.product((0, 1, 2, 3, 4, 5, 6, 7, 8, 0x80), (1, 2, 0xD, 0, 3)):
        cases.append(case_14e2(rng, b'N.95', 1, [(row, key)], None, 1, 3))
    for n in (0, 11, 12, 13, 30):
        cases.append(case_14e2(rng, b'n' * n, 1, [], None, 1, 3))
    for kind, value in itertools.product((0, 2, 3, 4, 5, 6, 7, 8, 9, 0x80, 0x83, 0x103, 0xFF), (0, 1, 6, 8, 0xFF, 0xFFFF)):
        cases.append(case_16b7(rng, value, kind, 1, False))
        if value in (0, 6):
            cases.append(case_16b7(rng, value, kind, 2, True, same=True))
            cases.append(case_16b7(rng, value, kind, 2, True, same=False))
    for human, kind in itertools.product((0, 1, 2, 0x80), (3, 4, 6, 7, 8)):
        cases.append(case_16b7(rng, 1, kind, 3, True, same=True, human=human))
    for club, own in itertools.product((0, 1, 5, 255, 256, 261), (0, 1, 5, 255)):
        cases.append(case_175a(rng, club, cursor=2, own=own, human=1))
    for colour, answer in itertools.product((0, 0xE, 0x100), (False, 0, 0x1234)):
        cases.append(case_175a(rng, 7, colour, cursor=1, own=8, answer=answer))
    for year in (0, 1, 2, 3, 4, 101, 102, 1999, 2000, 2001, 2002, 2003, 2008, 2009, 2010, 0x8000, 0xFFFF):
        cases.append(case_17dc(rng, 1, year=year, own_club=0))
    for level, place in itertools.product((0, 1, 4, 5, 0x7F, 0x80, 0xFF), (0, 9, 100, 255)):
        cases.append(case_17dc(rng, 1, level=level, place=place, own_club=3, human=1))
    for rounds in (0, 1, 2, 6, 8, 0xFF):
        cases.append(case_17dc(rng, 2, rounds=rounds, own_club=3, human=2, hit=False))
    for i in range(40):
        cases.append(case_17dc(rng, 1, human=1, own_club=9, hit=True))
    for dirs, path in itertools.product((b'', b'C:\\', b'd' * 68, b'd' * 80, b'd' * 255), (b'', b'p' * 80, b'p' * 81, b'p' * 255)):
        cases.append(case_7a5d(rng, b'SAVE1.95', dirs, path, [(1, {})], [], False))
    for n, from_ds in itertools.product((0, 11, 12, 13, 25), (False, True)):
        cases.append(case_7a5d(rng, b'n' * n, b'C:\\', b'x', [(1, {})], [], from_ds))
    for al, again in itertools.product((0, 1, 0x80), (0, 1, 0x80)):
        cases.append(case_7a5d(rng, b'G', b'C:\\', b'x', [(0, {}), (al, {})], [again, 0], False))
    cases.append(case_7a5d(rng, b'G', b'C:\\', b'x', [(0, {})], [], False))          # a failed load and no answer to the retry: the stub's 0 gives it up
    for case in (case_0002(rng, 1, 0x17, typed=b'\x01z'), case_14e2(rng, b'S', 1, []), case_175a(rng, 5), case_17dc(rng, 1, own_club=4, human=1), case_7a5d(rng)):
        name, args, spec = case
        cases.append((name, args, {**spec, 'script': {}}))          # no answers: each stub's default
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
    return {'task': 'T560', 'what': 'BP and DS at the return, the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, regions, the watched stack) by '
                                    '0006:0002, 14E2, 16B7, 175A, 17DC and 1B55:7A5D run as machine code from the listing bytes',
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
    print(f'T560 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
