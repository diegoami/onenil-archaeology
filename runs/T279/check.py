#!/usr/bin/env python3
"""T279: the squad routines `0AB9:BB79`, `BBA8`, `C056` and `1B55:5975`, `59C1`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T279/check.py --check       the listing, the rule against the machine code on the named calls, on seeded random states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions, the frame)
    python3 runs/T279/check.py --record      write squad-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings, as rule 14 allows (the loader is T256's).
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
FUZZ = [(1, 200), (2, 200), (3, 200), (4, 200)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
BYTE_VALUE = ('59C1',)                                # a byte result (the high byte of AX is stale)
DS_SEG = ORACLE.DS_SEG
FL, FH = ORACLE.FRAME_LOW, ORACLE.FRAME_HIGH
DS_SEG = ORACLE.DS_SEG
IDS_SEG = ORACLE.REGIONS['ids'][0]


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


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


def off(key):
    return ORACLE.REGIONS[key][2]


def put_word(table, at, value):
    table[at], table[at + 1] = value & 0xFF, value >> 8


def call(name, args=(), ds=None, frame=None, script=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), regions by name {index: byte}, `script` {stub: [answers]}."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'script': {k: list(v) for k, v in (script or {}).items()}}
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
    window = bytearray(FL + FH)
    for i, v in spec['frame'].items():
        window[i] = v
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'frame': bytes(window)}      # the harness writes the far pointers last (the entry byte at DS:D7D5 is the pointer's high byte)


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('frame', old['frame'], new['frame'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
    for key, a, b in pairs:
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
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['frame'], spec['script'])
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
        return f'{name}{args}: the routine gives {want["value"]} calls {want["calls"]}, the rule {got["value"]} calls {got["calls"]}'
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

def fw(frame, k, v):
    """Put the word `v` at `bp + k` of a frame window spec."""
    put_word(frame, FL + k, v)


def table_bytes(rng, base, count, small=0x42):
    return {base + i: (rng.randrange(small) if rng.random() < 0.8 else rng.randrange(256)) for i in range(count)}


def states(rng, ids=range(0, 0xC9)):
    return {off('rows15') + 15 * i + 0xD: rng.choice([0, 1, 2, 3, 3, 3, 4, 0xFF]) for i in ids}


def ids_words(rng, base, pool, zeros=0.2):
    out = {}
    for i in range(20):
        put_word(out, base + 2 * i, 0 if rng.random() < zeros else rng.choice(pool))
    return out


def random_case(rng, name):
    ds = {}
    screen = {rng.randrange(0x1400): rng.choice([0, 0x70, 0x71, 0xFF]) for _ in range(300)}
    if name == 'BB79':
        ds = table_bytes(rng, 0xCAD, 256)
        return call(name, (), ds=ds, frame={FL - 0xE: rng.randrange(256)}, screen=screen)
    if name == 'BBA8':
        ds = table_bytes(rng, 0xCB4 - 0x80, 0x180)
        return call(name, (), ds=ds, frame={FL - 2: rng.choice([0, 1, 2, 5, 0x7F, 0x80, 0xFE, 0xFF, rng.randrange(256)])}, screen=screen)
    if name == 'C056':
        msg = rng.choice([(DS_SEG, 0x4EDA), (DS_SEG, 0x1468), (DS_SEG + 1, 0x4EDA), (0x6000, 0x10)])
        ds = {a: rng.randrange(256) for a in range(0xDD58, 0xDD60)}
        return call(name, (msg, rng.randrange(0x10000)), ds=ds)
    if name == '5975':
        frame = {}
        fw(frame, -6, rng.choice([0, 1, 5, 0xFFFF, 0xFFFE]))
        return call(name, ((IDS_SEG, off('ids')), rng.randrange(0x10000)), frame=frame, ids=ids_words(rng, off('ids'), range(1, 0xC9)), rows15=states(rng))
    club = rng.choice([0, 1, 2, 5, 0xFF, rng.randrange(256)])
    tb = off('table')
    ds = table_bytes(rng, 0xDCB9, 256, 0x3)
    ds[0xDCB9 + club] = rng.choice([1, 2, 3, 4, 0xFF])
    t = ds[0xDCB9 + club]
    teams = ids_words(rng, off('teams') + 0x3E * t - 0x3E, range(1, 0xC9))
    table = {tb + 4: club}
    table.update(ids_words(rng, tb + 0x28 * club + 0x30, range(1, 0xC9)))
    frame = {}
    fw(frame, -6, rng.choice([0, 7, 0xFFFF]))
    return call(name, (), ds=ds, frame=frame, table=table, teams=teams, rows15=states(rng, range(0, 0xC9)))


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def ids_at(ids, off_):
    out = {}
    for i, v in enumerate(ids):
        put_word(out, off_ + 2 * i, v)
    return out


S3 = {off('rows15') + 15 * i + 0xD: 3 for i in range(1, 30)}
named('BB79: the screen byte after the pointer DD5C + 2 DS:(0CAD + the byte at bp - 0xE) + 0x3BE is set to 0x70 (one byte, an attribute byte of a character-and-attribute pair)', *call('BB79', (), ds={0xCAD + 5: 7}, frame={FL - 0xE: 5}))
named('BBA8: the byte at bp - 2 is a signed index into DS:0CB4; the bytes after the pointer DD5C + 2 t + 0x77E, byte + 2 of them, every second byte, are set to 0x70', *call('BBA8', (), ds={0xCB4 + 3: 9}, frame={FL - 2: 3}))
named('BBA8: a negative byte (0xFE) indexes DS:0CB4 - 2 and counts 0x100 bytes (every second one)', *call('BBA8', (), ds={0xCB4 - 2: 4}, frame={FL - 2: 0xFE}))
named('C056: copies the message and DS:4EDA to DS:DD5C (052F twice), calls 0A12(DD5C pointer, DD58 pointer, 0xFA0) and 099B', *call('C056', ((DS_SEG, 0x4EDA), 1), ds={0xDD58: 1, 0xDD59: 2, 0xDD5A: 3, 0xDD5B: 4}))
named('5975: the ids of the list with the state 3 add one each to the word at bp - 6; a zero id is skipped, not a stop', *call('5975', ((IDS_SEG, off('ids')), 0), frame={FL - 6: 5, FL - 5: 0}, ids=ids_at([1, 0, 2, 3, 0, 4], off('ids')), rows15={**S3, off('rows15') + 15 * 3 + 0xD: 2}))
named('5975: only the first 20 words are read', *call('5975', ((IDS_SEG, off('ids')), 0), ids=ids_at([1] * 22, off('ids')), rows15=S3))
named('59C1: eleven players with the state 3 in the two lists give 1 (ten give 0): the club byte at table + 4, the team record DS:(0DCB9 + club), the list at table + 0x28 club + 0x30', *call('59C1', (), ds={0xDCB9 + 2: 1}, table={off('table') + 4: 2, **ids_at(list(range(1, 11)), off('table') + 0x28 * 2 + 0x30)}, teams=ids_at([11], off('teams')), rows15=S3))
named('59C1: ten players give 0', *call('59C1', (), ds={0xDCB9 + 2: 1}, table={off('table') + 4: 2, **ids_at(list(range(1, 11)), off('table') + 0x28 * 2 + 0x30)}, rows15=S3))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(300)]
    for n in range(0, 22):                                                # `59C1`: the count of 11 split between the two lists
        for first in (0, 1, 5, 10, 11):
            a = min(n, first)
            club = 3
            table = {off('table') + 4: club, **ids_at(list(range(1, 1 + max(0, n - a))), off('table') + 0x28 * club + 0x30)}
            teams = ids_at(list(range(100, 100 + a)), off('teams') + 0x3E * 2 - 0x3E)
            cases.append(call('59C1', (), ds={0xDCB9 + club: 2}, table=table, teams=teams, rows15=S3))
    for state in range(0, 6):
        cases.append(call('5975', ((IDS_SEG, off('ids')), 0), ids=ids_at([7], off('ids')), rows15={off('rows15') + 15 * 7 + 0xD: state}))
    for b in range(0, 256):
        cases.append(call('BBA8', (), ds={0xCB4 + ((b ^ 0x80) - 0x80): 5}, frame={FL - 2: b}))
        cases.append(call('BB79', (), ds={0xCAD + b: 5}, frame={FL - 0xE: b}))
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
    return {'task': 'T279', 'what': 'the values, the calls to the stubs and the bytes written by the routines 01EF:3622, 3930, 39F7 and 3A21 run as machine code from the listing bytes', 'cases': out}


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
