#!/usr/bin/env python3
"""T279: the squad routines `0AB9:BB79`, `BBA8`, `C056` and `1B55:5975`, `59C1`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T279/check.py --check       the listing (digests of the five routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T279/check.py --record      write squad-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't279_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'squad-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
BYTE_VALUE = ('59C1',)                                # a byte result (the high byte of AX is stale)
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


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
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
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes from the initial data and from zero)

REGION_KEYS = list(ORACLE.REGIONS)
BASE = []
FRAME = ORACLE.FRAME_SIZE


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


def off(key):
    return ORACLE.REGIONS[key][2]


def put_word(table, at, value):
    table[at], table[at + 1] = value & 0xFF, value >> 8


def call(name, args=(), ds=None, script=None, frame=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), `frame` {k: byte} (the byte at bp - k of the caller's frame), regions by name {index: byte}, `script` {stub: [answers]}."""
    spec = {'ds': dict(ds or {}), 'script': {k: list(v) for k, v in (script or {}).items()}, 'frame': dict(frame or {})}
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
    frame = bytearray(FRAME)
    for k, v in spec['frame'].items():
        frame[FRAME - k] = v
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'frame': bytes(frame)}      # the harness writes the far pointers last


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('frame', old['frame'], new['frame'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
    for key, a, b in pairs:
        if len(a) != len(b):
            out[key] = ['length', len(b)]
            continue
        d = [(i, b[i]) for i in range(len(b)) if a[i] != b[i]]
        if d:
            out[key] = d
    return out


HELPERS = []


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is 'loops' when it does not return."""
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['frame'])
    if got.get('error') == 'did not return':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    if 'error' in got:
        return got
    new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'frame': got['frame']}
    return {'value': got['ax'] & 0xFF if name in BYTE_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    if value == 'loops':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'frame': bytes(out['frame'])}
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


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng, name) for name in NAMES for _ in range(count)]
        cases += [n[1:4] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

KEYS = [0x41, 0x4E, 0x59, 0x6E, 0x79, 0x1B, 0x0D, 0x00, 0xFF, 0x20]
POOL = [0, 0, 1, 2, 3, 5, 7, 15, 100, 255, 0x1111, 0x4444, 0xFFFF, 0x1112]       # the player numbers a squad list holds (0 is an empty slot; the large ones wrap the 16-bit product with 15)
KINDS = [3, 3, 3, 0, 1, 2, 4, 255]                                             # the byte `+0xD` of a player record (3: the mark the routine counts)
REGION_SEG = {k: v[0] for k, v in ORACLE.REGIONS.items()}


def screen_ds(rng, wide=True):
    """The screen pointers, and the two attribute tables (the listing's initial values or random bytes)."""
    ds = {}
    for at in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E):
        put_word(ds, at, rng.choice([rng.randrange(0x10000), 0, 0xFFFF, 0xFFF0, 0xF800]))
    if rng.random() < 0.6:
        for at in range(0xCAD - 130, 0xCAD + 260):
            ds[at] = rng.randrange(256)
    return ds


def player_bytes(rng, words):
    """The byte +0xD of the player record of each word (the region's index of it)."""
    out = {(off('players') + (w * 15 & 0xFFFF) + 0xD) & 0xFFFF: rng.choice(KINDS) for w in words if w}
    out[off('players') + 0xD] = rng.choice(KINDS) if 0 in words else out.get(off('players') + 0xD, 0)         # the record of the player number 0 (an empty slot is skipped, whatever it holds)
    return out


def list_words(rng, count=20):
    return [rng.choice(POOL) if rng.random() < 0.8 else rng.randrange(0x10000) for _ in range(count)]


def put_words(region, at, words):
    return {at + 2 * i + j: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


def squad_case(rng, name):
    """`5975` (a list of 20 words in a region) or `59C1` (the manager's club's squad and his own list)."""
    count = rng.choice([0, 1, 5, 10, 11, 20, 40])
    counter = rng.choice([0, 0, 1, 10, 0xFFFF, rng.randrange(0x10000)])
    frame = {k: rng.randrange(256) for k in range(1, FRAME + 1)}                    # the caller's frame holds stale bytes: only the word at bp - 6 changes
    frame.update({6: counter & 0xFF, 5: counter >> 8})
    if name == '5975':
        key = rng.choice(['teams', 'table', 'teams', 'table', 'players'])
        size = ORACLE.REGIONS[key][1]
        at = rng.randrange(0, size - 0x28 if key != 'players' else 0xFFD0)
        if key == 'players':
            at = rng.choice([at, 0x30, 0, 0xFFD0])
        words = list_words(rng)
        regions = {'players': player_bytes(rng, words)}
        regions[key] = {**regions.get(key, {}), **put_words(key, at, words)}
        return call(name, ((REGION_SEG[key], at),), ds=screen_ds(rng), frame=frame, **regions)
    m = rng.choice([0, 1, 2, 3, 255, rng.randrange(256)])
    club = rng.choice([0, 1, 2, 3, 0x20, 255, rng.randrange(256)])
    squad_at = off('teams') + club * 0x3E - 0x3E
    list_at = off('table') + m * 0x28 + 0x30
    squad, mine = list_words(rng), list_words(rng)
    ds = {0xDCB9 + m: club}
    table = put_words('table', list_at, mine)
    table[off('table') + 4] = m
    players = {**player_bytes(rng, squad), **player_bytes(rng, mine)}
    return call(name, (), ds=ds, frame=frame, table=table, teams=put_words('teams', squad_at, squad), players=players)


def random_case(rng, name):
    ds = screen_ds(rng)
    if name == 'BB79':
        return call(name, (), ds=ds, frame={0xE: rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 255, rng.randrange(256)]), 0xD: rng.randrange(256), 0xF: rng.randrange(256)})
    if name == 'BBA8':
        return call(name, (), ds=ds, frame={2: rng.choice([0, 1, 2, 5, 6, 0x7F, 0x80, 0x81, 0xFE, 0xFF, rng.randrange(256)]), 1: rng.randrange(256), 3: rng.randrange(256)})
    if name == 'C056':
        seg = rng.choice([DS_SEG, DS_SEG, DS_SEG + 1, 0x5800, rng.randrange(0x10000)])
        return call(name, ((seg, rng.choice([0x4EDA, 0x10, rng.randrange(0x10000)])),), ds=ds, script={'099B': [rng.choice(KEYS)] if rng.random() < 0.7 else []})
    return squad_case(rng, name)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def entries(region_key, at, words, kinds=None):
    """The region bytes of a list of `words` at `at` in the region, and of the players' byte +0xD (`kinds` {word: byte}, else 3 for each)."""
    players = {(off('players') + (w * 15 & 0xFFFF) + 0xD) & 0xFFFF: (kinds or {}).get(w, 3) for w in words if w}
    return {region_key: put_words(region_key, at, words), 'players': players}


TEAM_AT = off('teams') + 0x3E * 4                                              # the squad of the club 5
named('BB79: a cell of one attribute cell: 034B(buffer + 0x3BE + 2 DS[0xCAD + the byte at bp - 0xE], 0x70, 1), the initial tables', *call('BB79', (), frame={0xE: 3}, ds={0xDD5C: 0x00, 0xDD5D: 0x20, 0xDD5E: 0x34, 0xDD5F: 0x12}))
named('BB79: the sum wraps at 16 bits', *call('BB79', (), frame={0xE: 3}, ds={0xDD5C: 0xF0, 0xDD5D: 0xFF}))
named('BBA8: a bar of (the byte at bp - 2) + 2 cells from buffer + 0x77E + 2 DS[0xCB4 + the byte]', *call('BBA8', (), frame={2: 4}, ds={0xDD5C: 0x00, 0xDD5D: 0x20, 0xDD5E: 0x34, 0xDD5F: 0x12}))
named('BBA8: the table index is the signed byte (0x80 reads DS:0xCB4 - 128) and the length the unsigned one (0x82)', *call('BBA8', (), frame={2: 0x80}))
named('C056: the block is decoded into the buffer, then DS:4EDA over it, the buffer goes to the screen (0xFA0 bytes), a key is read', *call('C056', ((DS_SEG, 0x1468),), ds={0xDD5C: 0x40, 0xDD5E: 0x50, 0xDD58: 0x60, 0xDD5A: 0x70}, script={'099B': [0x41]}))
named('C056: a block pointer outside the data segment is passed as it is', *call('C056', ((0x5800, 0x10),)))
named('5975: a list entry of 0 is skipped (not the end): the entries after it are counted, a player whose record byte +0xD is 3 adds one to the word at bp - 6', *call('5975', ((REGION_SEG['teams'], TEAM_AT),), frame={6: 5}, **entries('teams', TEAM_AT, [5, 0, 6, 0, 7])))
named('5975: an entry of 0 is skipped even when the byte +0xD of the record of player 0 is 3', *call('5975', ((REGION_SEG['teams'], TEAM_AT),), teams=put_words('teams', TEAM_AT, [0, 0, 6]), players={off('players') + 0xD: 3, off('players') + 90 + 0xD: 0}))
named('5975: only the byte 3 counts (2 and 4 do not)', *call('5975', ((REGION_SEG['teams'], TEAM_AT),), **entries('teams', TEAM_AT, [5, 6, 7], {5: 2, 6: 4, 7: 3})))
named('5975: the twentieth entry is read, a twenty-first is not', *call('5975', ((REGION_SEG['teams'], TEAM_AT),), **entries('teams', TEAM_AT, [5] * 19 + [6, 7], {7: 0})))
named('5975: the record of a word is at 15 w (16 bits): 0x1112 * 15 wraps to 0xE', *call('5975', ((REGION_SEG['teams'], TEAM_AT),), **entries('teams', TEAM_AT, [0x1112, 2], {2: 0})))
named('59C1: 11 players marked 3 (6 of the club\'s squad, 5 of the manager\'s own list) are enough: the answer is 1', *call(
    '59C1', (), ds={0xDCB9 + 1: 5}, frame={6: 0x77, 5: 0x66}, table={off('table') + 4: 1, **put_words('table', off('table') + 0x28 + 0x30, list(range(10, 15)))}, teams=put_words('teams', TEAM_AT, list(range(1, 7))),
    players={(off('players') + (w * 15) + 0xD): 3 for w in range(1, 15)}))
named('59C1: 10 marked players are not: the answer is 0', *call(
    '59C1', (), ds={0xDCB9 + 1: 5}, table={off('table') + 4: 1, **put_words('table', off('table') + 0x28 + 0x30, list(range(10, 14)))}, teams=put_words('teams', TEAM_AT, list(range(1, 7))),
    players={(off('players') + (w * 15) + 0xD): 3 for w in range(1, 15)}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(300)]
    for b in range(256):
        cases.append(call('BB79', (), frame={0xE: b}))
        cases.append(call('BBA8', (), frame={2: b}))
    for first in range(0, 21):                                            # `59C1`: the count, split between the two lists
        for second in (0, 1, 5, 11):
            mine = [20 + i for i in range(second)] + [0] * (20 - second)
            squad = [1 + i for i in range(first)] + [0] * (20 - first)
            cases.append(call('59C1', (), ds={0xDCB9 + 2: 3}, frame={6: 9, 5: 9}, table={off('table') + 4: 2, **put_words('table', off('table') + 2 * 0x28 + 0x30, mine)},
                              teams=put_words('teams', off('teams') + 2 * 0x3E, squad), players={off('players') + 15 * w + 0xD: 3 for w in range(1, 41)}))
    for place in range(1, 22):                                            # `5975`: where the one marked player lies in the list
        words = [0] * 21
        words[place - 1] = 9
        cases.append(call('5975', ((REGION_SEG['teams'], TEAM_AT),), **entries('teams', TEAM_AT, words)))
    for w in (1, 2, 0x1111, 0x1112, 0x4444, 0x4445, 0xFFFF, 0x8000, 0x1000, 0x1111 + 0x1111):
        cases.append(call('5975', ((REGION_SEG['table'], 0x20),), **entries('table', 0x20, [w])))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, spec in (NAMED if named_ is None else named_):
        p = compare(routine, args, spec, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': [list(a) if isinstance(a, tuple) else a for a in args], 'value': want['value'], 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T279', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:BB79, BBA8, C056 and 1B55:5975, 59C1 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["changed"]}, the routine gives {new["calls"]} {new["changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T279 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
