#!/usr/bin/env python3
"""T300: the small screens `0006:0645`, `0006:0685`, `0006:144B` and `01EF:1FF2`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T300/check.py --check       the listing (digests of the four routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T300/check.py --record      write screens-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't300_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'screens-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 200), (2, 200), (3, 200)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
BYTE_VALUE = ()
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


def fword(k, value):
    """The two bytes of the word at bp + k of the caller's frame."""
    return {k: value & 0xFF, k + 1: (value >> 8) & 0xFF}


def call(name, args=(), ds=None, frame=None, ax=0xBEEF, script=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), `frame` {k: byte} (the byte at bp + k of the caller's frame), regions by name {index: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'ax': ax, 'script': {k: list(v) for k, v in (script or {}).items()}}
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
        frame[32 + k] = v
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'frame': bytes(frame), 'ax': spec['ax']}      # the harness writes the far pointers last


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
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['frame'], st['ax'])
    if got.get('error') == 'did not return':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    if 'error' in got:
        return got
    new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'frame': got['frame']}
    return {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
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

REGION_SEG = {k: v[0] for k, v in ORACLE.REGIONS.items()}
KEYS = [0xD, 0xD, 0xD, 2, 0xC, 0xB, 0xE, 0xF, 0x10, 0xA, 0, 1, 6, 5, 0xFF]
CLUBS = [0, 1, 2, 3, 4, 5, 6]


def screen_ds(rng):
    ds = {}
    for at in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E):
        put_word(ds, at, rng.choice([rng.randrange(0x10000), 0, 0xFFFF, 0xFFF0]))
    return ds


def club_level(club, level):
    return {off('teams') + club * 0x3E - 0x3E + 0x37: level}


def random_case(rng, name):
    ds = screen_ds(rng)
    ax = rng.choice([0xBEEF, 0, 0x1234])
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    m = rng.choice([0, 1, 2, 3, 0xFF, rng.randrange(256)])
    table = {off('table') + 4: m}
    if name == '0645':
        return call(name, (rng.choice([0, 1, 0xFFFF, rng.randrange(0x10000)]),), ds=ds, frame=frame, ax=ax, table=table)
    if name == '144B':
        flag = rng.choice([0, 0, 1, 2, 5, 0xFF, rng.randrange(256)])
        table[off('table') + m + 0x18] = flag
        return call(name, (), ds=ds, frame=frame, ax=ax, table=table, teams=club_level(flag, rng.choice([0, 1, 4, 0xFF, rng.randrange(256)])))
    if name == '0685':
        club = rng.choice([0, 1, 2, 3, 5, 6, 0xFF])
        ds[0xDCB9 + m] = club
        week = rng.choice([0, 1, 5, 57, 58, 0xFF, rng.randrange(256)])
        table[off('table')] = week
        frame[6] = rng.choice([4, 4, 0, 1, 5, 0xFF])
        for i in range(1, 0xB1):
            ds[0xD7D5 + i] = rng.choice(CLUBS)
        cal = {off('cal') + club * 0xAE + 3 * (week + 1) - 0xB0: rng.choice(CLUBS + [0xFF])}
        return call(name, (), ds=ds, frame=frame, ax=ax, table=table, cal=cal)
    for g in range(5):
        ds[0x214 + g] = rng.randrange(1, 80)
        ds[0xA23C + g] = rng.choice([0x07, 0x0F, 0x70, 0xFF, rng.randrange(256)])
    ds[0x212], ds[0x213] = rng.choice([0, 1, 5, 9, rng.randrange(256)]), rng.choice([0, 1, 5, 12, rng.randrange(256)])
    at = rng.randrange(0, 0xF00)
    grid = {at + i: rng.choice(CLUBS + [0, 0, 0xFF]) for i in range(30)}
    teams = {}
    for club in set(grid.values()):
        teams.update(club_level(club, rng.choice([0, 1, 2, 3, 4, 0xFF])))
    seg = rng.choice([DS_SEG, DS_SEG, 0x5800, 0x9000])
    script = {'099B': [rng.choice(KEYS) for _ in range(rng.choice([0, 1, 2, 4]))]}
    return call(name, ((REGION_SEG['grid'], at), (seg, rng.choice([0x5A76, 0x10, rng.randrange(0x10000)]))), ds=ds, frame=frame, ax=ax, script=script, grid=grid, teams=teams)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def browser(week=3, m=1, club=3, mode=4, cal=5, places=None, ids=None):
    """The state `0685` reads: the club of the manager m, the week's calendar byte for `club` (mode 4), the clubs of the places."""
    ds = {0xDCB9 + m: club}
    for i, c in enumerate(ids or [], start=1):
        ds[0xD7D5 + i] = c
    return dict(ds=ds, table={off('table'): week, off('table') + 4: m}, cal={off('cal') + club * 0xAE + 3 * (week + 1) - 0xB0: cal}, frame=fword(6, mode))


named('0645: the manager number (the byte [DS:D7D2] + 4, as a long) is converted (07C9) and written at row 25, column 78 in the attribute 0x4F', *call('0645', (0,), table={off('table') + 4: 7}))
named('144B: a manager without a seasonal flag (the byte [DS:D7D2] + m + 0x18 is 0) gets the screen 516E', *call('144B', (), table={off('table') + 4: 1}))
named('144B: with a flag the screen 55D6 and the club colour 0EE3(the flag, 14, 29)', *call('144B', (), table={off('table') + 4: 1, off('table') + 1 + 0x18: 4}, teams=club_level(4, 9)))
named('0685: mode 4: the club is the calendar byte of the next week (the third byte of the calendar entry + 0xB0 back); the page and cursor are those of its place in the 176 clubs: place 19 is page 17, cursor 3', *call(
    '0685', (), **browser(mode=4, cal=5, ids=[0] * 18 + [5]), ))
named('0685: another mode: the club is the manager\'s own', *call('0685', (), **browser(mode=2, club=6, ids=[0] * 2 + [6])))
named('0685: a club of 0 gives the page 0x11 and the cursor 1', *call('0685', (), **browser(mode=4, cal=0, ids=[5])))
named('0685: a club that is not among the places gives the page 1 and the cursor 1', *call('0685', (), **browser(mode=2, club=6, ids=[1, 2])))
named('0685: a club in two places: the last one counts', *call('0685', (), **browser(mode=2, club=6, ids=[6] + [0] * 20 + [6])))
named('1FF2: 5 divisions in two columns: the title of each (041B with the attribute DS:A23C[g], the name DS:DCE6 + 16 g, the row - 1, the column DS:0214[g]), its clubs from the grid (0EE3 with the byte +0x37 of the record set to g), then the screen is copied and a key read; any key but 0xD ends it',
      *call('1FF2', ((REGION_SEG['grid'], 0x20), (DS_SEG, 0x5A76)), ds={0x212: 4, 0x213: 6, 0x214: 5, 0x215: 20, 0x216: 35, 0x217: 5, 0x218: 20}, grid={0x20 + 6 * 1 + 1: 3, 0x20 + 6 * 4 + 0: 4}, teams={**club_level(3, 9), **club_level(4, 7)}))
named('1FF2: the key 0xD draws the whole screen again; 2 and 0xC become 6, 0xB and 0xE ... 0xF become 5', *call('1FF2', ((REGION_SEG['grid'], 0x20), (DS_SEG, 0x10)), script={'099B': [0xD, 0xD, 2]}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(250)]
    for place in (0, 1, 2, 15, 16, 17, 18, 31, 32, 33, 175, 176):         # `0685`: the page of each place
        for mode in (4, 3):
            ids = [0] * (place - 1) + [5] if place else [1]
            cases.append(call('0685', (), **browser(mode=mode, club=5 if mode == 3 else 2, cal=5, ids=ids)))
    spec = browser(mode=2, club=5, ids=[])
    spec['ds'][0xD7D5 + 0xB1] = 5                                        # the place 177 is not one of the 176
    cases.append(call('0685', (), **spec))
    for week in (0, 1, 0xFE, 0xFF):
        cases.append(call('0685', (), **browser(week=week, mode=4, cal=5, ids=[5])))
    for key in range(0, 0x12):                                           # `1FF2`: the key translator against every key
        cases.append(call('1FF2', ((REGION_SEG['grid'], 0x20), (DS_SEG, 0x10)), script={'099B': [key]}, grid={0x20 + 3: 2}, teams=club_level(2, 3)))
    for row in (0, 1, 2):
        cases.append(call('1FF2', ((REGION_SEG['grid'], 0), (DS_SEG, 0x10)), ds={0x212: row, 0x213: row}, grid={i: 1 + i % 3 for i in range(30)}, teams={**club_level(1, 5), **club_level(2, 5), **club_level(3, 5)}))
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
    return {'task': 'T300', 'what': 'the calls to the stubs and the bytes written by the routines 0006:0645, 0685, 144B and 01EF:1FF2 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T300 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
