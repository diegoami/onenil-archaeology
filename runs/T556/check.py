#!/usr/bin/env python3
"""T556: the offer for a human club's player (`06E8:36EA`), the season end's contract question (`30CB`), the club's history screen (`1E98`), the funds and debt test (`1B55:3673`, `36B5`) and the fixtures screen of a
game week (`42D7`): the listing they are run from, the rules the finding states (`model.py`) and the routines' machine code (the screens, printers, keys, draws, list builders and the other findings'
routines stubbed with scripted answers; the helpers and the runtime run as machine code).

    python3 runs/T556/check.py --check       the listing (digests of the routines and of the helpers run, every instruction of the six, the returns of the stubbed callees), the rules against the machine code on the
                                             named calls, on seeded random states and on the boundary calls (the calls, the data segment, the regions, the caller's frame, the value), the instructions the cases
                                             execute and the record
    python3 runs/T556/check.py --record      write offers-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't556_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'offers-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
NAMES = list(ORACLE.ENTRIES)
FUZZ = {'36EA': [(1, 320)], '30CB': [(1, 80)], '1E98': [(1, 100)], '3673': [(1, 80)], '36B5': [(1, 200)], '42D7': [(1, 120)]}       # {routine: [(seed, calls)]}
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
    """A call: `ds` {address: byte}, `ss` {address: byte} of the stack segment, regions by name {offset: byte} (the offsets are absolute in the region), `offsets` {region or screen: the offset its far pointer
    holds}, `script` {stub: [answers]}, `junk` the seed of the regions' and the stack's junk."""
    spec = {'ds': dict(ds or {}), 'ss': dict(ss or {}), 'junk': junk, 'script': {k: list(v) for k, v in (script or {}).items()}, 'offsets': dict(offsets or {})}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def place_args(ss, name, args):
    """Push the words `args` (in the order pushed) under the return address's place (the probe memoizes the oracle's own function, which would then not write into a copy)."""
    sp = START
    for word in args:
        sp -= 2
        ss[sp:sp + 2] = (word & 0xFFFF).to_bytes(2, 'little')


def build_state(name, args, spec):
    ds = base_ds()
    for at, v in spec['ds'].items():
        ds[at] = v
    used = ORACLE.ENTRIES[name][6]
    for key, at in ORACLE.POINTERS.items():
        ds[at:at + 4] = spec['offsets'].get(key, 0).to_bytes(2, 'little') + ORACLE.REGIONS[key].to_bytes(2, 'little')
    for key, at in ORACLE.SCREENS.items():
        ds[at:at + 4] = spec['offsets'].get(key, 0).to_bytes(2, 'little') + ORACLE.REGIONS['scr'].to_bytes(2, 'little')
    regions = {}
    for i, key in enumerate(used):
        b = bytearray(ORACLE.junk_stack(spec['junk'] + 7 * i))          # (a copy: the probe memoizes the oracle's functions and the case writes into it)
        for where, v in spec.get(key, {}).items():
            b[where & 0xFFFF] = v
        regions[key] = bytes(b)
    ss = bytearray(ORACLE.junk_stack(spec['junk']))
    for where, v in spec['ss'].items():
        ss[where & 0xFFFF] = v
    place_args(ss, name, args)
    return {'ds': bytes(ds), 'regions': regions, 'ss': bytes(ss), 'segments': ORACLE.REGIONS}


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('frame', old['ss'], new['ss'])] + [(k, old['regions'][k], new['regions'][k]) for k in old['regions']]
    for key, a, b in pairs:
        x = (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', x)]
        if d:
            out[key] = d
    return out


HELPERS = []
CACHE = {}


def frame_of(ss):
    return ss[FRAME - 0x10:FRAME]


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is DX:AX for `3673`, AL for `36B5`, else [BP, DS]."""
    key = repr((name, args, spec))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(name, args, spec)
    out = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['ss'], spec['script'])
    if 'error' in out:
        got = {'error': out['error']}
    else:
        value = {'3673': (out['dx'] << 16) | out['ax'], '36B5': out['ax'] & 0xFF}.get(name, [out['bp'], out['dsreg']])
        new = {'ds': out['ds'], 'ss': out['ss'], 'regions': out['regions']}
        old = {**st, 'ss': frame_of(st['ss'])}
        got = {'value': value, 'calls': out['calls'], 'balanced': out['balanced'], 'diff': diff_state(old, new)}
    CACHE[key] = got
    return got


def rule(name, args, spec, model):
    st = build_state(name, args, spec)
    calls, out, value = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'ss': frame_of(bytes(out['ss'])), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
    old = {**st, 'ss': frame_of(st['ss'])}
    if value is None:
        value = [ORACLE.INIT['bp'], DS_SEG]
    return {'value': value, 'calls': [list(c) for c in calls], 'balanced': True, 'diff': diff_state(old, new)}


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
        return (f'{name}{args}: the routine answers {want["value"]} {len(want["calls"])} calls (first difference at {i}: {want["calls"][i:i + 2]}) changed {str(want["diff"])[:300]}, '
                f'the rule answers {got["value"]} {len(got["calls"])} calls ({got["calls"][i:i + 2]}) changed {str(got["diff"])[:300]}')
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

M32 = 0xFFFFFFFF
SET_AT = 0xA2CA


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def pick_byte(rng):
    return rng.choice([0, 1, 2, 3, 5, 14, 15, 0x7F, 0x80, 0xFE, 0xFF, rng.randrange(256)])


def pick_word(rng):
    return rng.choice([0, 1, 2, 100, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF, rng.randrange(65536)])


def long_value(rng):
    return rng.choice([0, 1, 3, 10, 999, 1000000, 0x7FFFFFFF, 0x80000000, M32, -1, -1000, -100000, rng.randrange(-2000000000, 2000000000), rng.randrange(-200000, 200000)]) & M32


def offset(rng, top=0x3000):
    return rng.choice([0, 0, 1, 2, 0x100, 0x1234, top, rng.randrange(top)])


def screen_offsets(rng):
    return {'dd5c': offset(rng), 'dd60': 0x5000 + offset(rng, 0x2000), 'dd58': 0xA000 + offset(rng, 0x2000)}


def text(rng):
    return bytes(rng.randrange(32, 127) for _ in range(rng.randrange(0, 12)))


def pstr_cells(rng, cells, at, length=None):
    n = rng.randrange(0, 12) if length is None else length
    put(cells, at, n)
    for i in range(n):
        put(cells, at + 1 + i, rng.randrange(32, 127))


def colours(rng, addresses):
    return {a: rng.randrange(256) for a in addresses}


def offs_for(rng, *names):
    return {name: offset(rng) for name in names}


# -- 36EA

KEYS = [0x0D, 0x59, 0x79, 0x4E, 0x6E, 1, 2, 3, 5, 0x20, 0x41, 0x61, 0x7A, 0x7B, 0x60]


def case_36ea(rng, has=None, mark=None, keys=None, keeper=None, seller_human=None, balance=None, place=None, row=None, count=None, buyer=None, in_first=None, in_second=None, random_bit=None,
              draw=None, value=None, set_bytes=None, club_byte=None, records=None, squad=None, beyond=False):
    offs = {**offs_for(rng, 'p8', 'p15', 'clubs', 'game', 'fin', 'rec', 'region', 'nat'), 'log': offset(rng, 0x6000), **screen_offsets(rng)}
    pid = rng.choice([1, 2, 7, 299, 1000, 2999])
    seller = rng.choice([1, 2, 5, 80, 176])
    buyer = rng.choice([b for b in (3, 4, 9, 100, 175) if b != seller]) if buyer is None else buyer
    seller_human = rng.choice([1, 1, 1, 2]) if seller_human is None else seller_human
    other = rng.choice([c for c in (0, 6, 7, 11) if c != seller]) if club_byte is None else club_byte
    ds = {0xDCBA: seller if seller_human == 1 else other, 0xDCBB: seller if seller_human == 2 else other, 0x9A2A: rng.choice([0, 1, 7]), **colours(rng, (0xDD64, 0xDD65, 0xDE88, 0xDE89))}
    if set_bytes is not None:
        for i, b in enumerate(set_bytes):
            ds[SET_AT + i] = b
    for r_, v in ((1, 11), (2, 10), (3, 9)):
        ds[0x379 + r_] = v if rng.random() < 0.7 else rng.randrange(256)
    has = rng.choice([0, 1, 1, 5, 0x80, 0xFF]) if has is None else has
    mark = rng.choice([0, 0, 1, 2, 3, 0xFF]) if mark is None else mark
    keeper = rng.choice([0, 1, 2, 5]) if keeper is None else keeper
    p8, p15, clubs, game, fin, log, rec, region, nat = {}, {}, {}, {}, {}, {}, {}, {}, {}
    my8, my15 = offs['p8'] + 8 * pid, offs['p15'] + 15 * pid
    put(p8, my8, seller)
    for k in (1, 4, 6):
        put(p8, my8 + k, pick_byte(rng))
    put(p8, my8 + 7, keeper)
    for k in range(15):
        put(p15, my15 + k, pick_byte(rng))
    put(p15, my15 + 0xC, has)
    put(p15, my15 + 0xD, mark)
    put(nat, offs['nat'] + pid, rng.randrange(256))
    s_rec, b_rec = offs['clubs'] + 0x3E * seller - 0x3E, offs['clubs'] + 0x3E * buyer - 0x3E
    in_first = rng.choice([True, True, True, False]) if in_first is None else in_first
    in_second = rng.choice([True, False]) if in_second is None else in_second
    for i in range(20):
        put(clubs, s_rec + 2 * i, rng.choice([0, 3001 + i]), 2)
    if in_first:
        put(clubs, s_rec + 2 * rng.randrange(20), pid, 2)
    put(clubs, s_rec + 0x32, rng.choice([0, 1, 11, 20, 0xFF]))
    put(clubs, s_rec + 0x30, rng.randrange(0, 8), 2)
    put(game, offs['game'], rng.randrange(256))
    put(game, offs['game'] + 1, rng.randrange(256))
    m = 1 if ds[0xDCBA] == seller else 2
    second = offs['game'] + 0x28 * m + 0x30
    for i in range(20):
        put(game, second + 2 * i, rng.choice([0, 4001 + i]), 2)
    if in_second:
        put(game, second + 2 * rng.randrange(20), pid, 2)
    if beyond:           # the word after each list of twenty is the player's too: the search does not look there
        put(clubs, s_rec + 40, pid, 2)
        put(game, second + 40, pid, 2)
    count = rng.choice([0, 1, 2, 5, 11, 19, 25]) if count is None else count
    put(clubs, b_rec + 0x32, count)
    mates = [rng.choice([0, pid, 5001 + i]) for i in range(max(count, 0) + 1)]
    for i, w in enumerate(mates):
        put(clubs, b_rec + 2 * i, w, 2)
        if w and w != pid:
            put(p8, offs['p8'] + 8 * w + 7, rng.choice([keeper, keeper, keeper + 1]) if squad is None else keeper)
    # the best-player records of the seller: each value below, equal to or above the player's
    r_at = offs['rec'] + 0x2E * seller - 0x2E
    values = {0x2A: p15.get((my15) & 0xFFFF, 0) | p15.get((my15 + 1) & 0xFFFF, 0) << 8, 0x1E: p15.get((my15 + 5) & 0xFFFF, 0), 0x24: p15.get((my15 + 2) & 0xFFFF, 0) | p15.get((my15 + 3) & 0xFFFF, 0) << 8}
    for at, v in values.items():
        put(rec, r_at + at, (rng.choice([v - 1, v, v + 1, pick_word(rng)]) if records is None else v + records) & 0xFFFF, 2)
    # the finance of the manager and the debt test's inputs
    f_at = offs['fin'] + 0x5E * m - 0x5E
    club = ds[0xDCBA] if m == 1 else ds[0xDCBB]
    d_rec = offs['clubs'] + 0x3E * club - 0x3E
    row = rng.randrange(0, 8) if row is None else row
    if club != seller:
        put(clubs, d_rec + 0x30, row, 2)
    else:
        put(clubs, s_rec + 0x30, row, 2)
    b_value = rng.randrange(0, 256)
    put(region, offs['region'] + 4 * row + 2, b_value)
    place = rng.choice([0, 1, 2, 5, 20, 0xFFFF, rng.randrange(0, 300)]) if place is None else place
    limit = overdraft_of(b_value, place)
    balance = rng.choice([0, 1, -1, -limit, -limit - 1, -limit + 1, long_value(rng), 100000]) if balance is None else balance
    for at, v in ((0x32, long_value(rng)), (0x3A, long_value(rng)), (0x2A, long_value(rng))):
        put(fin, f_at + at, v, 4)
    others = [get_long(fin, f_at + at) for at in (0x32, 0x3A, 0x2A)]
    put(fin, f_at + 0x52, (balance + others[0] + others[1] - others[2]) & M32, 4)
    frame = {}
    put(frame, FRAME - 6, buyer, 2)
    put(frame, FRAME - 0xE, rng.choice([0, 0, 0, 1, 2, 0xFF, 0x100, 0x1234, 0xFFFF]), 2)
    put(frame, FRAME - 2, rng.choice([2, 13, 14, 15, 0xFFFF]), 2)
    keys = [rng.choice(KEYS) for _ in range(rng.choice([0, 1, 1, 2, 3, 6]))] if keys is None else keys
    value = long_value(rng) if value is None else value
    script = {'1B55:49D7': [pick_byte(rng)], '1B55:485D': [value], '232A:076D': [rng.choice([1, 2, 3]) if draw is None else draw],
              '1B55:724A': [rng.randrange(256) for _ in range(20)], '1B55:44DC': [text(rng) for _ in range(12)], '1B55:0EE3': [rng.randrange(65536) for _ in range(60)],
              '0AB9:95B3': [(rng.randrange(0xFA0), rng.randrange(256)) for _ in range(12)],
              '232A:099B': keys, '1B55:265B': [place], '24BC:0D3F': [rng.choice([0, 1, 2]) if random_bit is None else random_bit]}
    return call('36EA', (pid, FRAME), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), ss=frame, p8=p8, p15=p15, clubs=clubs, game=game, fin=fin, log=log, rec=rec, region=region,
                nat=nat)


def overdraft_of(byte, place):
    """The overdraft the generator expects `364E` to give (to set the balance around it)."""
    total = (byte + place) & 0xFFFF
    total -= (total & 0x8000) << 1
    half = abs(total) // 2 * (1 if total >= 0 else -1)
    return half * 10000 * 2


def get_long(d, at):
    return sum(d[(at + k) & 0xFFFF] << 8 * k for k in range(4))


# -- 30CB

def case_30cb(rng, notice=None, renew=None):
    offs = offs_for(rng, 'p15', 'clubs')
    club, pid = rng.choice([1, 2, 80, 176]), rng.choice([1, 100, 2999])
    notice = rng.choice([0, 0, 1, 0x80, 0xFF]) if notice is None else notice
    renew = rng.choice([0, 0, 1, 2]) if renew is None else renew
    clubs, p15 = {}, {}
    put(clubs, offs['clubs'] + 0x3E * club - 0xC, pick_byte(rng))
    put(p15, offs['p15'] + 15 * pid + 0xD, pick_byte(rng))
    args = (club, pid, pick_word(rng), pick_word(rng), rng.randrange(1, 21))
    return call('30CB', args, offsets=offs, script={'06E8:3082': [notice], '0AB9:C0A3': [renew]}, junk=rng.randrange(1000), clubs=clubs, p15=p15)


# -- 1E98

def case_1e98(rng, club=None, human=None, cups=None, lines=None, squad=None, same=None):
    offs = {**offs_for(rng, 'p8', 'p15', 'clubs', 'game', 'rec', 'nat', 'names'), **screen_offsets(rng)}
    club = rng.choice([1, 2, 5, 80, 176]) if club is None else club
    human = rng.choice([0, 1, 2, 3]) if human is None else human          # 1: DCBA is the club, 2: DCBB, 3: both, 0: neither
    ds = {0xDCBA: club if human in (1, 3) else 7 if club != 7 else 8, 0xDCBB: club if human in (2, 3) else 9 if club != 9 else 10, **colours(rng, (0xDD64, 0xDD65))}
    for i in range(5):
        ds[0xA23C + i] = rng.randrange(256)
        pstr_cells(rng, ds, 0xDCE6 + 16 * i)
    for i in range(2):
        ds[0x356 + i] = rng.randrange(256)
        ds[0x358 + i] = rng.randrange(256)
    rec, p8, p15, clubs, game, nat, names = {}, {}, {}, {}, {}, {}, {}
    r_at = offs['rec'] + 0x2E * club - 0x2E
    for k in range(0x2E):
        put(rec, r_at + k, pick_byte(rng))
    cups = rng.choice([(0, 0), (1, 0), (0, 1), (1, 1)]) if cups is None else cups
    for n, at in enumerate((0x14, 0x18)):
        cup_club = rng.choice([1, 2, 80, 176, 255]) if cups[n] else 0
        put(rec, r_at + at, cup_club)
        venue = rng.choice([0, 1, 2, 3, 0x80, 0xFF])
        put(rec, r_at + at + 1, venue)
        ds[(0xA23C + venue - ((venue & 0x80) << 1)) & 0xFFFF] = rng.randrange(256)
        pstr_cells(rng, names, offs['names'] + 16 * cup_club - 16)
    lines = rng.choice([(0, 0, 0), (1, 1, 1), (1, 0, 1), (0, 1, 0)]) if lines is None else lines
    for n, at in enumerate((0x1C, 0x22, 0x28)):
        put(rec, r_at + at, rng.choice([1, 2, 3, 10]), 2)
        put(rec, r_at + at + 2, rng.choice([1, 100, 0xFFFF, 0x100]) if lines[n] else 0, 2)
        kind = rng.randrange(256)
        put(rec, r_at + at + 5, kind)
        ds[(0x8708 + kind) & 0xFFFF] = rng.randrange(256)
    values = {at: rec[(r_at + at) & 0xFFFF] | rec[(r_at + at + 1) & 0xFFFF] << 8 for at in (0x1E, 0x24, 0x2A)}
    second = [offs['game'] + 0x28 * m + 0x30 for m in (1, 2)]
    squad_at = offs['clubs'] + 0x3E * club - 0x3E
    squad = rng.choice([0, 1, 3, 20]) if squad is None else squad
    pids = []
    base = rng.choice([100, 300, 1000])          # ids above 255 as well: both bytes of a kept id change
    for i in range(20):
        pid = base + i if i < squad else 0
        put(clubs, squad_at + 2 * i, pid, 2)
        pids.append(pid)
    for s, at in enumerate(second):
        for i in range(20):
            pid = base + 20 + 20 * s + i if i < rng.choice([0, 2, 20]) else 0
            put(game, at + 2 * i, pid, 2)
            pids.append(pid)
    for pid in pids:
        if pid:
            my8, my15 = offs['p8'] + 8 * pid, offs['p15'] + 15 * pid
            put(p8, my8 + 7, rng.choice([0, 1, 5]))
            put(p15, my15, (values[0x2A] + rng.randrange(-2, 3)) & 0xFFFF, 2)
            put(p15, my15 + 2, (values[0x24] + rng.randrange(-2, 3)) & 0xFFFF, 2)
            put(p15, my15 + 5, (values[0x1E] + rng.randrange(-2, 3)) & 0xFF)
            put(nat, offs['nat'] + pid, rng.randrange(256))
    script = {'1B55:44DC': [text(rng) for _ in range(3)], '1B55:0EE3': [rng.randrange(65536) for _ in range(4)], '1B55:1542': [rng.randrange(65536) for _ in range(3)]}
    return call('1E98', (club,), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), rec=rec, p8=p8, p15=p15, clubs=clubs, game=game, nat=nat, names=names)


# -- 3673, 36B5

def case_money(rng, name, manager=None, balance=None, club=None, byte=None, place=None):
    offs = offs_for(rng, 'fin', 'clubs', 'region')
    manager = rng.choice([1, 2]) if manager is None else manager
    club = rng.choice([0, 1, 2, 80, 176]) if club is None else club
    ds = {0xDCB9 + manager: club}
    clubs, region, fin = {}, {}, {}
    row = rng.randrange(0, 40)
    put(clubs, offs['clubs'] + 0x3E * club - 0xE, row, 2)
    byte = pick_byte(rng) if byte is None else byte
    put(region, offs['region'] + 4 * row + 2, byte)
    place = rng.choice([0, 1, 2, 5, 20, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0, 300)]) if place is None else place
    limit = overdraft_of(byte, place)
    balance = rng.choice([0, 1, -1, -limit, -limit - 1, -limit + 1, -(1 << 31), long_value(rng)]) if balance is None else balance
    f_at = offs['fin'] + 0x5E * manager - 0x5E
    others = [long_value(rng), long_value(rng), long_value(rng)]
    for at, v in zip((0x32, 0x3A, 0x2A), others):
        put(fin, f_at + at, v, 4)
    put(fin, f_at + 0x52, (balance + others[0] + others[1] - others[2]) & M32, 4)
    regions = {'fin': fin} if name == '3673' else {'fin': fin, 'clubs': clubs, 'region': region}
    return call(name, (manager,), ds=ds, offsets=offs, script={'1B55:265B': [place]}, junk=rng.randrange(1000), **regions)


def case_3673(rng, **kw):
    return case_money(rng, '3673', **kw)


def case_36b5(rng, **kw):
    return case_money(rng, '36B5', **kw)


# -- 42D7

def case_42d7(rng, week=None, listed=None, keys=None, pages=None, flags=None):
    offs = {**offs_for(rng, 'cal', 'clubs', 'game'), **screen_offsets(rng)}
    week = rng.choice([0, 1, 8, 23, 38, 56, 57, 58, 59, 0xFFFF]) if week is None else week
    listed = rng.choice([0, 1, 2, 16, 17, 33, 40]) if listed is None else listed
    clubs_list = [rng.randrange(1, 177) for _ in range(listed)]
    ds = colours(rng, (0xDD64, 0xDD65, 0xDE88))
    ds[(0xA26A + week) & 0xFFFF] = rng.choice([0, 0, 1, 5])
    cal, clubs = {}, {}
    for c in clubs_list:
        put(cal, offs['cal'] + 0xAE * c + 3 * week - 0xB1, pick_byte(rng))
        put(clubs, offs['clubs'] + 0x3E * c - 4, rng.choice([0, 0, 1, 0xFF]) if flags is None else flags)
    keys = [rng.choice([1, 2, 2, 5, 6, 3, 0x20, 9]) for _ in range(rng.randrange(0, 6))] if keys is None else keys
    pages = [(rng.choice([1, 2, 5, 16]), rng.choice([1, 2, 17, 25, 0xFFF0, 0xFFF8])) for _ in range(6)] if pages is None else pages
    name = '1B55:421A' if ds[(0xA26A + week) & 0xFFFF] else '1B55:791E'
    script = {name: [clubs_list], '232A:099B': keys, '232A:0FD7': pages, '1B55:142B': [text(rng) for _ in range(120)]}
    return call('42D7', (week,), ds=ds, offsets=offs, script=script, junk=rng.randrange(1000), cal=cal, clubs=clubs)


CASES = {'36EA': case_36ea, '30CB': case_30cb, '1E98': case_1e98, '3673': case_3673, '36B5': case_36b5, '42D7': case_42d7}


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


named('36EA: a contract left, Y (0x59): sold at the offer', case_36ea(r(1), has=3, mark=1, keys=[0x59], seller_human=1))
named('36EA: ... lower case y is upper-cased first: sold', case_36ea(r(2), has=3, mark=0, keys=[0x79]))
named('36EA: ... the mark 0 makes the offer four thirds of the value', case_36ea(r(3), has=3, mark=0, keys=[0x59], value=300000))
named('36EA: ... N with no debt over the limit: not sold, nothing posted', case_36ea(r(4), has=3, keys=[0x4E], balance=0))
named('36EA: ... N with a debt over the limit: the chairman overrules, sold', case_36ea(r(5), has=3, keys=[0x4E], balance=-100000000))
named('36EA: ... Escape (1) is a refusal like N', case_36ea(r(6), has=3, keys=[1], balance=0))
named('36EA: ... Escape with the debt: overruled and sold', case_36ea(r(7), has=3, keys=[1], balance=-100000000))
named('36EA: ... Return (2) does nothing with a contract left: the screen is drawn again, then Y sells', case_36ea(r(8), has=3, keys=[2, 0x59]))
named('36EA: ... 0x0D only toggles DS:9A2A and redraws', case_36ea(r(9), has=3, keys=[0x0D, 0x4E], balance=0))
named('36EA: no contract left: Return ends the screen and the tribunal\'s fee is posted', case_36ea(r(10), has=0, keys=[2], draw=1, value=1000000))
named('36EA: ... N sells too: there is no question', case_36ea(r(11), has=0, keys=[0x4E], balance=-100000000))
named('36EA: ... Escape sells too', case_36ea(r(12), has=0, keys=[1], draw=2))
named('36EA: ... 0x0D toggles and redraws, the next key sells', case_36ea(r(13), has=0, keys=[0x0D, 0x41], draw=3))
named('36EA: a goalkeeper sold: the buyer\'s other goalkeeper is marked for sale', case_36ea(r(14), has=3, keys=[0x59], keeper=0, count=5, squad=True))
named('36EA: ... an outfield player with the draw 1: a teammate is marked', case_36ea(r(15), has=3, keys=[0x59], keeper=5, count=5, squad=True, random_bit=1))
named('36EA: ... with the draw 0 none is', case_36ea(r(16), has=3, keys=[0x59], keeper=5, count=5, squad=True, random_bit=0))
named('36EA: the player in the second squad list only', case_36ea(r(17), has=3, keys=[0x59], in_first=False, in_second=True))
named('36EA: ... in neither list: the word before the second list is zeroed', case_36ea(r(18), has=3, keys=[0x59], in_first=False, in_second=False))
named('36EA: the second manager\'s club is the seller: the offer is posted to the second account', case_36ea(r(19), has=3, keys=[0x59], seller_human=2))
named('30CB: the notice answered no: released (67BD), the count less one', case_30cb(r(20), notice=0))
named('30CB: ... yes and the renewal agreed: nothing more', case_30cb(r(21), notice=1, renew=1))
named('30CB: ... yes and the renewal refused: marked for sale', case_30cb(r(22), notice=1, renew=0))
named('1E98: a human club: the squad and the second list are offered to the records, three lines drawn, records restored', case_1e98(r(23), human=1, lines=(1, 1, 1), cups=(1, 1), squad=20))
named('1E98: ... the second human club uses the second block', case_1e98(r(24), human=2, lines=(1, 1, 1), squad=3))
named('1E98: ... a computer club: the squad only', case_1e98(r(25), human=0, lines=(0, 0, 0), cups=(0, 0), squad=3))
named('3673: the funds of the first manager', case_3673(r(26), manager=1, balance=-5))
named('36B5: no club: 0', case_36b5(r(27), club=0, balance=-100000000))
named('36B5: a debt equal to the limit is not over it', case_36b5(r(28), club=2, byte=10, place=2, balance=-120000))
named('36B5: ... one more is', case_36b5(r(29), club=2, byte=10, place=2, balance=-120001))
named('42D7: the week 0x3A: nothing', case_42d7(r(30), week=58, listed=5))
named('42D7: ... an empty list: the list is built and the routine ends', case_42d7(r(31), week=8, listed=0))
named('42D7: ... a page of 16 rows, Return toggles the watched club of the cursor row', case_42d7(r(32), week=23, listed=40, keys=[2, 1]))


def boundary_cases():
    """Structured calls."""
    cases = []
    rng = random.Random(99)
    for has, key in itertools.product((0, 1, 0x80), (0x0D, 0x59, 0x79, 0x4E, 0x6E, 1, 2, 0x41, 0x7A, 0x60, 0x7B)):
        cases.append(case_36ea(rng, has=has, keys=[key, 1]))
    for has, mark, draw in itertools.product((0, 3), (0, 1, 2), (1, 2, 3)):
        cases.append(case_36ea(rng, has=has, mark=mark, keys=[0x59], draw=draw, value=rng.choice([0x7FFFFFFF, 0x80000000, M32, 3, 1000001, 0x20000000])))
    for balance in (0, -1, 1, -(1 << 31)):
        cases.append(case_36ea(rng, has=3, keys=[0x4E, 0x59], balance=balance))
    for keeper, bit, count in itertools.product((0, 1), (0, 1, 2), (0, 1, 2)):
        cases.append(case_36ea(rng, has=1, keys=[0x59], keeper=keeper, random_bit=bit, count=count, squad=True))
    for first, second, human in itertools.product((True, False), (True, False), (1, 2)):
        cases.append(case_36ea(rng, has=1, keys=[0x59], in_first=first, in_second=second, seller_human=human))
    for records in (-1, 0, 1):
        for keeper in (0, 1):
            cases.append(case_36ea(rng, has=1, keys=[0x59], records=records, keeper=keeper))
    for n in range(32):         # the set of keys is read from DS: any byte of it
        data = [rng.randrange(256) for _ in range(32)]
        data[0] |= 2            # Escape (the answer when the keys run out) stays in the set, else the screen never ends
        cases.append(case_36ea(rng, has=1, keys=[rng.randrange(256), rng.randrange(256), 1], set_bytes=data))
    for notice, renew in itertools.product((0, 1, 2), (0, 1)):
        cases.append(case_30cb(rng, notice, renew))
    for human, lines, cups in itertools.product((0, 1, 2, 3), ((0, 0, 0), (1, 1, 1)), ((0, 0), (1, 1))):
        cases.append(case_1e98(rng, human=human, lines=lines, cups=cups))
    for manager in (1, 2):
        for balance in (0, 1, -1, -(1 << 31), 0x7FFFFFFF):
            cases.append(case_3673(rng, manager=manager, balance=balance))
    for byte, place in itertools.product((0, 1, 2, 0xFF), (0, 1, 0x7FFF, 0x8000, 0xFFFF)):
        limit = overdraft_of(byte, place)
        for balance in (-limit - 1, -limit, -limit + 1, -(1 << 31)):
            cases.append(case_36b5(rng, club=5, byte=byte, place=place, balance=balance))
    for week, listed in itertools.product((0, 56, 57, 58, 59, 0xFFFF), (0, 1, 17)):
        cases.append(case_42d7(rng, week=week, listed=listed))
    for top in (1, 25, 0xFFEF, 0xFFF0, 0xFFF1, 0xFFFF):
        cases.append(case_42d7(rng, week=8, listed=40, keys=[5, 5, 1], pages=[(1, top), (16, top)]))
    for key in (1, 2, 5, 0):
        cases.append(case_42d7(rng, week=8, listed=3, keys=[key, 1]))
    for name, args, spec in (case_36ea(rng, has=1), case_30cb(rng), case_1e98(rng, human=1, lines=(1, 1, 1), cups=(1, 1)), case_42d7(rng, week=8, listed=20), case_36b5(rng, club=5, balance=-10000000)):
        cases.append((name, args, {**spec, 'script': {k: v for k, v in spec['script'].items() if k in ('232A:099B', '1B55:421A', '1B55:791E')}}))          # no answers: each stub's default
    for first, second in itertools.product((True, False), (True, False)):
        cases.append(case_36ea(rng, has=1, keys=[0x59], in_first=first, in_second=second, beyond=True))
    cases.append(case_36b5(rng, manager=1, club=5, byte=0, place=0x8000, balance=-1))        # a facility of exactly -32768 before the halving
    name, args, spec = case_36ea(rng, has=0, mark=0, value=1000000)
    cases.append((name, args, {**spec, 'script': {'1B55:485D': [1000000], '232A:099B': [2]}}))        # the draw of the factor is not answered
    # one answer only: the default of every other stub (a place of 1, a renewal refused, the factor's draw 1, no rival drawn)
    name, args, spec = case_36b5(rng, club=5, byte=2, place=1, balance=-30000)
    cases.append((name, args, {**spec, 'script': {}}))
    name, args, spec = case_30cb(rng, notice=1)
    cases.append((name, args, {**spec, 'script': {'06E8:3082': [1]}}))
    for has, keeper, seed in ((0, 1, 3), (1, 1, 4), (0, 0, 5)):
        name, args, spec = case_36ea(r(seed), has=has, mark=0, keeper=keeper, count=5, squad=True)
        cases.append((name, args, {**spec, 'script': {'232A:099B': [0x59]}}))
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
    """The addresses of the instructions of the routine."""
    lo, hi = ORACLE.ENTRIES[name][1], ORACLE.ENTRIES[name][5]
    return [int(address, 16) for part, address, _ in CITED if part.startswith(f'seg_{ORACLE.ENTRIES[name][0]:04X}') and lo <= int(address, 16) <= hi]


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


def compact(changes):
    """The bytes a call changed; more than 64 (the log's shift, a screen) as their number and the digest of (offset, byte)."""
    if len(changes) <= 64:
        return [list(p) for p in changes]
    return {'bytes': len(changes), 'sha256': hashlib.sha256(json.dumps([list(p) for p in changes]).encode()).hexdigest()}


def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': [[plain(w) for w in c] for c in want['calls']],
                    'balanced': want['balanced'], 'changed': {k: compact(v) for k, v in want['diff'].items()}})
    return {'task': 'T556', 'what': 'the value returned, the calls to the stubbed callees (names and what each reads; a string in hex) and the bytes written (data segment, regions, the caller\'s frame) by 06E8:36EA, '
                                    '30CB, 1E98, 1B55:3673, 36B5 and 42D7 run as machine code from the listing bytes',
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
    print(f'T556 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CALLEES)} stub returns, {c["named"]} named calls, {c["random"]} random calls, {c["boundary"]} boundary calls, '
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
