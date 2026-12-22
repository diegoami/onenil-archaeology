#!/usr/bin/env python3
"""T552: six transfer routines of the segment `01EF` read as machine code: the club's answer to a bid (`07CC`), the scout's result page (`0DB2`), the scout's conditions screen (`1569`) and the staff's sack
(`2DDA`), hire (`2E1C`) and pool draw (`2E68`): the listing they are run from, the rules the finding states (`model.py`) and the routines' machine code (the screens, the keys, the navigators, the contract
screen and the bookkeeping stubbed with scripted answers; the small helpers, the runtime and, inside `1569`, `0DB2` run as machine code).

    python3 runs/T552/check.py --check       the listing (digests of the routines and of the helpers run, every instruction of the six, the returns of the stubbed callees), the rules against the machine code on the
                                             named calls, on seeded random states and on the boundary calls (the calls, the data segment, the regions, the watched stack), the instructions executed and the record
    python3 runs/T552/check.py --record      write transfers01ef-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't552_{name}', HERE / f'{name}.py')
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
FUZZ = {'07CC': [(1, 500)], '0DB2': [(1, 200)], '1569': [(1, 250)], '2DDA': [(1, 100)], '2E1C': [(1, 100)], '2E68': [(1, 150)]}       # {routine: [(seed, calls)]}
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
    return {'ds': bytes(ds), 'regions': regions, 'ss': bytes(ss), 'segments': ORACLE.REGIONS, 'frame': ORACLE.START - 6}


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


def answer_of(name, ax):
    """What a routine returns in AX (`07CC` a Boolean in AL, `2E68` a word), None for the procedures."""
    return {'07CC': ax & 0xFF, '2E68': ax}.get(name)


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is [the answer, BP, DS]."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'])
    if 'error' not in got:
        got = {'value': [answer_of(name, got['ax']), got['bp'], got['dsreg']], 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, got, spec['watch'])}
    CACHE[key] = got
    return got


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    calls, out, value = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'ss': bytes(out['ss']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    return {'value': [value, ORACLE.INIT['bp'], DS_SEG], 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(st, new, spec['watch'])}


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


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def pick_byte(rng):
    return rng.choice(BYTES + [rng.randrange(256)])


def pick_word(rng):
    return rng.choice([0, 1, 2, 100, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF, rng.randrange(65536)])


def offset(rng):
    """A far pointer's offset. (A word at offset 0xFFFF of a segment does not wrap under Unicorn, so no offset makes one: the random ones are even.)"""
    return rng.choice([0, 0, 1, 2, 0x100, 0x1234, 0x7FFF, 0x8000, 0xF000, 0xFF00, 0xFFF0, rng.randrange(0, 65536, 2)])


def low_offset(rng):
    """An even offset low enough that no record of the case straddles the end of its segment."""
    return rng.choice([0, 0, 2, 0x100, 0x1234, 0x2000, rng.randrange(0, 0x2000, 2)])


def pstr_cells(rng, cells, at, length=None):
    n = rng.randrange(0, 12) if length is None else length
    put(cells, at, n)
    for i in range(n):
        put(cells, at + 1 + i, rng.randrange(32, 127))


def colours(rng, addresses):
    return {a: rng.randrange(256) for a in addresses}


# ---- 07CC

PRICES = [0, 1, 99999, 100000, 0xFFFF, 0x10000, 0x1FFFF, 370000, 0x7FFF0000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, -1, -100000]
FRAME_WINDOW = [(FRAME - 16, FRAME + 8)]


def case_07cc(rng, human=None, ask=None, bid=None, price=None, contract=None, mine=None, theirs=None, where=None, same=None, other=None):
    offs = {key: low_offset(rng) for key in ORACLE.ENTRIES['07CC'][4]}
    human = rng.choice([1, 1, 2, 2, 0, 3]) if human is None else human
    other = rng.choice([1, 2, 0, 3]) if other is None else other
    pid = rng.choice([1, 2, 100, 0x0A2E, 3000, rng.randrange(1, 3000)])
    clubs = rng.sample([1, 2, 5, 80, 130, 176, 200], 3)
    my_club, his_club, seller = clubs
    same = rng.random() < 0.3 if same is None else same
    if same:
        seller = his_club
    ds = {0x11F + human: other, **colours(rng, (0xDD64, 0xDD65, 0xDE88, 0xDE89))}
    ds[0xDCB9 + other] = his_club
    ds[0xDCB9 + human] = my_club
    game, players, clubs_cells, pool, ss = {}, {}, {}, {}, {}
    put(game, offs['game'] + 4, human)
    name_index = rng.choice([0, 1, 2, 500, 0x1000])
    put(game, offs['game'] + 3 + 2 * other, name_index, 2)
    pstr_cells(rng, pool, offs['pool'] + 0xB * name_index, rng.choice([0, 1, 10, rng.randrange(0, 11)]))
    put(players, offs['players'] + 8 * pid, seller)
    bid = (rng.choice(PRICES + [rng.randrange(-2000000000, 2000000000)]) if bid is None else bid) & 0xFFFFFFFF
    price = (rng.choice(PRICES + [bid, bid + 1, bid - 1, rng.randrange(-2000000000, 2000000000)]) if price is None else price) & 0xFFFFFFFF
    put(ss, FRAME + 4, pid, 2)
    put(ss, FRAME - 4, price, 4)
    put(ss, FRAME - 8, bid, 4)
    put(ss, FRAME - 9, pick_byte(rng))

    def squad(at, free, holds=None):
        """A list of 20 words at `at`: `free` the slots that are 0, `holds` the slot that names the player."""
        yield (at + 40) & 0xFFFF, rng.choice([0, pid])          # the word after the list's twentieth: no search reaches it
        for slot in range(1, 21):
            word = 0 if slot in free else rng.choice([pid + 1, 0xFFFF, W(pid + 0x100), rng.randrange(1, 65536) | 1])
            yield (at + 2 * slot - 2) & 0xFFFF, pid if slot == holds else word

    def free_set():
        return set(rng.choice([[], [1], [20], [7, 9], list(range(1, 21)), rng.sample(range(1, 21), rng.randrange(1, 4))]))

    mine_at = (offs['clubs'] + 0x3E * my_club - 0x3E) & 0xFFFF
    theirs_at = (offs['clubs'] + 0x3E * his_club - 0x3E) & 0xFFFF
    own_at = (offs['game'] + 0x28 * human + 0x30) & 0xFFFF
    mine = free_set() if mine is None else set(mine)
    second = free_set()
    where = rng.choice(['club', 'second', 'none', 'none']) if where is None else where
    holder = rng.randrange(1, 21)
    for at, v in squad(mine_at, mine):
        put(clubs_cells, at, v, 2)
    for at, v in squad(own_at, second, holder if where == 'second' else None):
        put(game, at, v, 2)
    if theirs is None:
        theirs = free_set()
    for at, v in squad(theirs_at, set(theirs), holder if where == 'club' else None):
        put(clubs_cells, at, v, 2)
    for at in (mine_at, theirs_at):
        put(clubs_cells, at + 0x32, rng.choice([0, 1, 18, 255, rng.randrange(256)]))
    ask = rng.choice([0, 1, 1, 2, 0xFF]) if ask is None else ask
    contract = rng.choice([0, 1, 1, 2, 0x80]) if contract is None else contract
    script = {'232A:06E5': [ask], '0AB9:C0A3': [contract]}
    fin, log, values = {}, {}, {}
    for k in (human, other):
        for d in (0x2C, 0x34):
            put(fin, offs['fin'] + 0x5E * k - d, rng.choice([0, 1, 0xFFFF, 0xFFFFFFFF, 0x7FFFFFFF, rng.randrange(1 << 32)]), 4)
    return call('07CC', (FRAME,), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), ss=ss, watch=FRAME_WINDOW, game=game, players=players, clubs=clubs_cells, pool=pool, fin=fin)


# ---- 0DB2

KEYS = [1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 0x20, 0]


def case_0db2(rng, top=None, row=None, kind=None, count=None, key=None, toggle=None, done=None):
    offs = {'scr': offset(rng), 'shown': offset(rng)}
    top = rng.choice([1, 2, 21, 0x7FFF, 0xFFFF, rng.randrange(65536)]) if top is None else top
    row = rng.choice([1, 2, 20, 0, 0x100, 0xFFFF, rng.randrange(1, 21)]) if row is None else row
    kind = rng.choice([1, 2, 2, 0, 3, 0x102, rng.randrange(65536)]) if kind is None else kind
    count = rng.choice([0, 0, 1, 20, 400, 0x100, 0xFFFF]) if count is None else count
    key = rng.choice(KEYS + [1, 2, 13, 13]) if key is None else key
    done = rng.choice([0x6000, 0x6001, 0x7FFE, 0x0100]) if done is None else done
    ds = {0xD686: count & 0xFF, 0xD687: count >> 8, 0x9A2A: rng.choice([0, 1, 0x80, 0xFF]) if toggle is None else toggle, **colours(rng, (0xDD64, 0xDD65, 0xDE88, 0xDE89))}
    for d in (0, 1, 2, 3):
        ds[W(0xD1DA + 2 * (top + row - 1) + d)] = pick_byte(rng)
    return call('0DB2', (top, row, kind, ORACLE.SS_SEG, done), ds=ds, offsets=offs, script={'232A:099B': [key]}, junk=rng.randrange(1000), watch=[(done - 2, done + 2)])


# ---- 1569

def screen_tables(rng, simple):
    """The data segment's tables of the conditions screen: random bytes (`simple`: the flag values' marks and the cursor graph in the range of the cells)."""
    ds = {}
    for a in range(0x122 - 0x80, 0x1E3):
        ds[a] = rng.randrange(256)
    for a in range(0x14B, 0x14B + 0x26):
        ds[a] = rng.randrange(1, 0x26) if simple else rng.randrange(256)
    for a in range(0x171, 0x171 + 0x26):
        ds[a] = rng.randrange(1, 0x26) if simple else rng.randrange(256)
    for i in range(14):
        ds[0x8708 + i] = rng.randrange(256)
        pstr_cells(rng, ds, 0x8724 + 0x13 * i, rng.randrange(0, 8))
    ds[0xA338], ds[0xA339] = (0xFF, 0x01) if simple else (rng.choice([0, 0xFF, 1, 0x80]), rng.choice([0, 0xFF, 1, 2]))
    return ds


def case_1569(rng, keys=None, moves=None, finds=None, pages=None, bids=None, club=None, scout=None, flags=None, human=None, simple=True, cursor_clicks=None, pair=None):
    offs = {key: low_offset(rng) for key in ('scr', 'game', 'clubs', 'players', 'shown')}
    human = rng.choice([1, 2, 1, 0]) if human is None else human
    club = rng.choice([0, 1, 2, 130, 176, 200, 5]) if club is None else club
    scout = rng.choice([0, 1, 5, 0x100, 0x8000]) if scout is None else scout
    ds = {**screen_tables(rng, simple), **colours(rng, (0xDD64, 0xDD65, 0xDE88, 0xDE89))}
    ds[0xDCB9 + human] = club
    game, clubs, players = {}, {}, {}
    put(game, offs['game'] + 4, human)
    rec = offs['game'] + 0x25 * human + 0x83
    for i in range(0x25):
        put(game, rec + i, rng.choice([0, 1, 0, 1, 0x80, 2]) if flags is None else flags)
    put(clubs, offs['clubs'] + 0x3E * club - 0x10, scout, 2)
    if keys is None:
        keys = [rng.choice([2, 2, 2, 7, 8, 5, 6, 9, 13, 1, 3]) for _ in range(rng.randrange(0, 14))]
    if moves is None:
        moves = [] if rng.random() < 0.3 else [rng.choice([None, rng.randrange(0x1E, 0x26), rng.randrange(1, 0x26), 0x1D]) for _ in range(10)]
    pids = [rng.randrange(1, 4000) for _ in range(30)]
    if finds is None:
        finds = [(rng.choice([0, 1, 2, len(pids)]), None) for _ in range(5)]
    finds = [(n, pids[:n] if p is None else p) for n, p in finds]
    pages = [rng.choice([None, (rng.randrange(1, 21), rng.randrange(1, 30))]) for _ in range(8)] if pages is None else pages
    bids = [rng.choice([None, club, rng.randrange(256)]) for _ in range(6)] if bids is None else bids
    for pid in pids:
        put(players, offs['players'] + 8 * pid, rng.choice([club, rng.randrange(256)]))
    # the list beyond the walk's (a page word that points past it): junk, so the data segment's words
    for i in range(1, 64):
        ds.setdefault(0xD1DA + 2 * i, rng.randrange(256))
        ds.setdefault(0xD1DA + 2 * i + 1, rng.choice([0, 0, rng.randrange(16)]))
    script = {'232A:099B': keys, '232A:0EC4': moves, '01EF:13BD': finds, '232A:0FD7': pages, '01EF:0D49': bids}
    return call('1569', (), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), game=game, clubs=clubs, players=players)


# ---- the staff

def staff_cells(rng, offs, entry, kind, team):
    staff, clubs = {}, {}
    at = offs['staff'] + 4 * entry
    put(staff, at, team)
    put(staff, at + 1, pick_byte(rng))
    put(staff, at + 3, kind)
    return staff, clubs


def case_2dda(rng, entry=None, club=None, kind=None, team=None, name='2DDA'):
    offs = {key: offset(rng) for key in ('clubs', 'staff')}
    entry = rng.choice([0, 1, 2, 200, 1000, 0x3FFF, 0x4000, rng.randrange(1, 1001)]) if entry is None else entry
    club = rng.choice([0, 1, 5, 176, 255, 0x105, 0xFF01]) if club is None else club
    kind = rng.choice([0, 1, 2, 3, 4, 0x7F, 0x80, 0xFF]) if kind is None else kind
    team = rng.choice([0, 0, 1, 130, 255]) if team is None else team
    staff, clubs = staff_cells(rng, offs, entry, kind, team)
    return call(name, (entry, club), offsets=offs, junk=rng.randrange(1000), staff=staff, clubs=clubs)


def case_2e1c(rng, entry=None, club=None, kind=None, team=None):
    return case_2dda(rng, entry, club, kind, team, name='2E1C')


def case_2e68(rng, kind=None, draw=None, base=None, free=None, skips=None):
    """The window of the kind (200 entries from `base`) is all taken but `free` (entries, default: a few random ones); `skips` the two human managers' entries."""
    offs = {key: offset(rng) for key in ('game', 'staff')}
    kind = rng.choice([0, 1, 2, 3, 4, 0x80, 0xFF, 0x100 + 2]) if kind is None else kind
    k = (kind & 0xFF) - 0x100 if kind & 0x80 else kind & 0xFF
    base = rng.choice([1, 201, 401, 601, 801, 0, 0xFF00]) if base is None else base
    draw = rng.choice([1, 2, 100, 198, 199, rng.randrange(1, 200)]) if draw is None else draw
    ds = {W(0x272 + 2 * k): base & 0xFF, W(0x273 + 2 * k): base >> 8}
    window = [W(base + i) for i in range(200)]
    if free is None:
        free = rng.sample(window, rng.randrange(1, 5))
    if skips is None:
        skips = [rng.choice(free[:1] + window[:3] + [0, 5000]), rng.choice(window[-3:] + [0])]
        free = free + [e for e in rng.sample(window, 2) if e not in skips]
    staff, game = {}, {}
    for e in free:
        put(staff, offs['staff'] + 4 * e, 0)
    put(game, offs['game'] + 5, skips[0], 2)
    put(game, offs['game'] + 7, skips[1], 2)
    return call('2E68', (kind,), ds=ds, offsets=offs, script={'232A:076D': [draw]}, junk=rng.randrange(1000), game=game, staff=staff)


CASES = {'07CC': case_07cc, '0DB2': case_0db2, '1569': case_1569, '2DDA': case_2dda, '2E1C': case_2e1c, '2E68': case_2e68}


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


named('07CC: a computer club accepts a bid equal to its price; the contract screen is run and accepted', case_07cc(r(1), 1, bid=370000, price=370000, contract=1, mine=[3], theirs=[], where='club', same=False))
named('07CC: ... one below the price is refused (the screen 171E), no flag written', case_07cc(r(2), 1, bid=369999, price=370000, same=False))
named('07CC: ... the contract screen run and refused: the answer is 0 but the bid screen\'s done flag is set', case_07cc(r(3), 2, bid=10, price=5, contract=0, same=False))
named('07CC: ... the player of the other human\'s club: the yes/no screen, then the other manager\'s postings', case_07cc(r(4), 1, ask=1, contract=1, mine=[2], theirs=[], where='club', same=True, other=2))
named('07CC: ... his club\'s list does not hold the player: the BUYER\'s second list is searched and zeroed', case_07cc(r(5), 1, ask=1, contract=1, mine=[1], theirs=[], where='second', same=True, other=2))
named('07CC: ... neither holds him: the word before the buyer\'s second list is zeroed', case_07cc(r(6), 2, ask=1, contract=1, mine=[1], theirs=[], where='none', same=True, other=1))
named('07CC: ... a full club list: the arrival goes to the buyer\'s second list', case_07cc(r(7), 1, bid=2, price=1, contract=1, mine=[], theirs=[], same=False))
named('0DB2: an empty list shows the panel of player 0', case_0db2(r(8), 1, 1, 2, 0, 1))
named('0DB2: ... otherwise the player of the list place top + row - 1; Return leaves the done byte 0', case_0db2(r(9), 3, 4, 2, 20, 2))
named('0DB2: ... the kind 1 has no last two screens', case_0db2(r(10), 1, 1, 1, 5, 1))
named('0DB2: ... the key 0x0D toggles DS:9A2A', case_0db2(r(11), 1, 1, 2, 5, 0x0D, 0))
named('1569: no club: nothing is done', case_1569(r(12), club=0))
named('1569: ... no scout: the message, nothing else', case_1569(r(13), club=5, scout=0))
named('1569: ... Escape at once', case_1569(r(14), keys=[1], club=5, scout=1))
named('1569: ... Return on DONE with an empty list: the message and the screen again', case_1569(r(15), keys=[2, 1], moves=[], finds=[(0, None)], club=5, scout=1, flags=0))
named('1569: ... a list of two: Return opens the bid; bought: the walk again; Escape back to the conditions, Escape leaves',
      case_1569(r(16), keys=[2, 2, 1, 1], moves=[], finds=[(2, None), (1, None)], bids=[5], club=5, scout=1, flags=0, human=1))
named('1569: ... Return on the second cell of a pair while the first is off sets the first', case_1569(r(17), keys=[5, 2, 1], moves=[0x1F], club=5, scout=1, flags=0, human=1))
named('1569: ... the walk after a purchase that finds nothing prints no message: the list stays, empty; Return does nothing, Escape leaves it',
      case_1569(r(25), keys=[2, 2, 2, 1, 1], moves=[], finds=[(1, None), (0, None)], bids=[5], club=5, scout=1, flags=0, human=1))
named('2DDA: the entry 0 does nothing', case_2dda(r(18), 0, 5, 1))
named('2DDA: ... an entry goes: previous club := club, club := 0, the club\'s word of the entry\'s kind := 0', case_2dda(r(19), 7, 5, 1, 9))
named('2E1C: a hire: the previous club is kept when he had one; the club\'s word := the entry', case_2e1c(r(20), 7, 5, 1, 9))
named('2E1C: ... and not written when he had none', case_2e1c(r(21), 7, 5, 1, 0))
named('2E68: the draw 1 starts at the window\'s first entry', case_2e68(r(22), 0, 1, 1, [1, 2], [0, 0]))
named('2E68: ... the draw 199 starts 198 entries in and wraps to the first', case_2e68(r(23), 1, 199, 201, [201], [0, 0]))
named('2E68: ... the two human managers\' entries are passed over', case_2e68(r(24), 2, 1, 401, [401, 402, 403], [401, 402]))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for bid, price in itertools.product((0, 1, 0xFFFF, 0x10000, 0x10001, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF), (0, 1, 0x10000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)):
        cases.append(case_07cc(rng, 1, bid=bid, price=price, contract=1, same=False))
    for human, ask, contract in itertools.product((1, 2), (0, 1, 2), (0, 1)):
        cases.append(case_07cc(rng, human, ask=ask, contract=contract, same=True))
    for mine, where, same in itertools.product(([], [1], [20], [19, 20]), ('club', 'second', 'none'), (False, True)):
        cases.append(case_07cc(rng, 1, ask=1, bid=5, price=1, contract=1, mine=mine, where=where, same=same))
    for where, same in itertools.product(('club', 'second', 'none'), (False, True)):
        for _ in range(4):
            cases.append(case_07cc(rng, 1, ask=1, bid=5, price=1, contract=1, mine=[], theirs=[], where=where, same=same))
    for count, key in itertools.product((0, 1, 400), (0, 1, 2, 12, 13, 14)):
        cases.append(case_0db2(rng, count=count, key=key))
    for kind, toggle in itertools.product((0, 1, 2, 3, 0x202), (0, 1)):
        cases.append(case_0db2(rng, kind=kind, key=13, toggle=toggle))
    for top, row in itertools.product((0, 1, 0x7FFF, 0x8000, 0xFFFF), (0, 1, 20, 0xFFFF)):
        cases.append(case_0db2(rng, top, row, count=5))
    for club, scout in itertools.product((0, 1, 176), (0, 1, 0x100)):
        cases.append(case_1569(rng, club=club, scout=scout))
    for cursor in range(0x1D, 0x27):
        for dark in (0, 1):
            cases.append(case_1569(rng, keys=[5, 2, 1], moves=[cursor], club=5, scout=1, flags=dark, human=1))
    for key in (0, 1, 2, 3, 5, 6, 7, 8, 9, 13):
        cases.append(case_1569(rng, keys=[key, 1, 1], moves=[5, 6], club=5, scout=1))
        cases.append(case_1569(rng, keys=[2, key, 1, 1], moves=[], finds=[(3, None)], club=5, scout=1, flags=0, human=1))
    for pages in ([None], [(1, 1)], [(20, 9)], [(3, 1)]):
        cases.append(case_1569(rng, keys=[2, 6, 2, 1, 1], moves=[], finds=[(30, None)], pages=pages, bids=[None], club=5, scout=1, flags=0, human=1))
    for bought in (None, 5, 6):
        cases.append(case_1569(rng, keys=[2, 2, 1, 1], moves=[], finds=[(3, None), (0, None)], bids=[bought], club=5, scout=1, flags=0, human=2))
    for i in range(30):
        cases.append(case_1569(rng, simple=False))
    for entry, team, kind in itertools.product((0, 1, 2), (0, 1), (0, 0x80, 0xFF, 1)):
        cases.append(case_2dda(rng, entry, 5, kind, team))
        cases.append(case_2e1c(rng, entry, 5, kind, team))
    for draw, base in itertools.product((1, 2, 199), (0, 1, 801, 0xFF00, 0xFF38)):
        window = [W(base + i) for i in range(200)]
        for free in ([window[0]], [window[-1]], [window[1]]):
            cases.append(case_2e68(rng, 0, draw, base, free, [0x4000, 0x4001]))
    for skip in (0, 1):
        window = [W(401 + i) for i in range(200)]
        cases.append(case_2e68(rng, 2, 1, 401, window[:3], [window[0] if skip else window[1], window[2]]))
    for case in (case_07cc(rng, 1, same=False, bid=5, price=1), case_07cc(rng, 1, same=True, other=2), case_0db2(rng, count=3), case_1569(rng, club=5, scout=1), case_2e68(rng, 0, 1, 1, [1, 2], [0, 0])):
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
    lo, hi = ORACLE.ENTRIES[name][0], ORACLE.ENTRIES[name][3]
    return [int(address, 16) for part, address, _ in CITED if part.startswith('seg_01EF') and lo <= int(address, 16) <= hi]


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
    return {'task': 'T552', 'what': 'the answer (07CC, 2E68), BP and DS at the return, the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, regions, the watched stack) by '
                                    '01EF:07CC, 0DB2, 1569, 2DDA, 2E1C and 2E68 run as machine code from the listing bytes',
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
    print(f'T552 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
