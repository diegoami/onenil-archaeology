#!/usr/bin/env python3
"""T324: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T324/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T324/check.py --record      write browser-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't324_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'browser-r0001.json'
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
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little'))]      # the bytes that differ (the xor is zero elsewhere)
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

CLUBS = [1, 2, 3, 4, 5, 6]
ACTIONS = [0xB, 0xC, 5, 6, 7, 8, 9, 0xA, 2, 0xD, 4, 0x20, 0x53, 0x4D, 0x59, 0, 3, 0x1F, 0xE, 0x21, 1]


def world(rng, manager=None):
    """A browser's state: the clubs of the 176 places, the sort keys of the clubs (few values: ties), the manager and his club, the calendar and the bytes the browser reads."""
    ds = {0xD7D5 + i: (rng.choice(CLUBS) if rng.random() < 0.7 else rng.choice([0, 7, 200, 0xFF, i % 256])) for i in range(1, 0xB1)}
    ds[0xDCB9 + 1], ds[0xDCB9 + 2], ds[0xDCB9 + 3] = (rng.choice(CLUBS + [0]) for _ in range(3))
    ds[0xDCBA], ds[0xDCBB] = rng.choice(CLUBS + [0]), rng.choice(CLUBS + [0])
    ds[0x8606] = rng.choice([0, 0, 1])
    ds[2], ds[3] = rng.choice([0, 0x11, 0x21, 0x31, 0x41, 0x51, 0x61, 0xA1]), rng.choice([0, 1, 0x11, 0x21, 0x51, 0xA1])
    ds[0xE2] = rng.choice([0x01, 0x11, 0x21, 0x31, 0x41, 0])
    ds[0xDD5C], ds[0xDD5D], ds[0xDD5E], ds[0xDD5F] = rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(256)
    ds[0xDD58], ds[0xDD59], ds[0xDD5A], ds[0xDD5B] = rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(256)
    m = rng.choice([1, 2, 3]) if manager is None else manager
    week = rng.randrange(0, 60)
    table = {off('table') + 4: m, off('table'): rng.choice([week, 0x05, 0x0F, 0x10, 0x1F, 0x20, 0x2F, 0x30])}
    keys = {off('keys') + c - 1: rng.randrange(0, 4) for c in range(1, 256)}
    cal = {}
    for c in CLUBS + [0]:
        for w in range(0, 64):
            cal[off('cal') + c * 0xAE + 3 * (w + 1) - 0xB0] = rng.choice(CLUBS + [0, 0])
    return dict(ds=ds, table=table, keys=keys, cal=cal)


def script(rng):
    n = rng.randrange(1, 6)
    return {'232A:099B': [rng.choice([1, 2, 2, 3, 4, 7, 0xB]) for _ in range(n - 1)] + [1],
            '26C9:1986': [rng.choice(ACTIONS) for _ in range(n)], '232A:0EC4': [rng.choice([0, 1, 5, 0x10, 0xFF]) for _ in range(3)],
            '1B55:1B8E': [rng.choice([0, 0, 1, 5, 0x100]) for _ in range(rng.randrange(0, 6))], '1B55:0E7A': [rng.choice([0, 1, 0x80, 0x100, 0x1FF, 0x300]) for _ in range(n)],
            '0006:01D0': [rng.choice([0, 1, 0x80, 0x100]) for _ in range(n)], '232A:0098': [rng.choice([0, 0, 1, 0x80, 0x100]) for _ in range(n)]}


def random_case(rng, name):
    return call(name, (rng.choice([0, 0, 0, 1, 2, 3, 4, 5, 5, 6, 7, 0x100]),), ax=rng.choice([0xBEEF, 0, 0x1234]), script=script(rng), **world(rng))


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def fixed(manager=1):
    """A browser's state: the places hold the clubs 1 ... 6 in turn, one club's keys, the manager's club is 3."""
    ds = {0xD7D5 + i: 1 + (i - 1) % 6 for i in range(1, 0xB1)}
    ds[0xDCB9 + manager] = 3
    ds[2], ds[3] = 0x31, 0x21
    table = {off('table') + 4: manager}
    keys = {off('keys') + c - 1: 7 - c for c in range(1, 7)}
    return dict(ds=ds, table=table, keys=keys)


def brow(keys, actions, **extra):
    return {'232A:099B': list(keys), '26C9:1986': list(actions), **extra}


named('BROWSER mode 0: the list is sorted from the first place (0x50 on) whose club 1B8E refuses (the clubs there come in order of their keys), the page and cursor of the manager\'s club are read, the legend 0645 and the screen are drawn and the key 1 ends it',
      *call('BROWSER', (0,), script=brow([1], [0]), **fixed()))
named('BROWSER mode 0: the action 2 (choose) asks 232A:0098; its answer 0 ends the browser and gives the manager his club', *call('BROWSER', (0,), script=brow([3, 3], [0xC, 2], **{'232A:0098': [0]}), **{**fixed(), 'ds': {**fixed()['ds'], 0xDCBA: 3}, 'table': {**fixed()['table'], off('table'): 1}}))
named('BROWSER mode 0: the action 2 with an answer other than 0 does not end it', *call('BROWSER', (0,), script=brow([3, 1], [2, 0], **{'232A:0098': [1]}), **fixed()))
named('BROWSER mode 3: the action 2 ends it at once', *call('BROWSER', (3,), script=brow([3], [2]), **fixed()))
named('BROWSER mode 2: the club\'s page is DS:00E2 from the game\'s byte +0; the cursor keys move it by 0x10', *call('BROWSER', (2,), script=brow([3, 3, 1], [0xB, 0xC, 0]), **fixed()))
named('BROWSER mode 5: the cup test 0E7A asks for a place below 0x51 only when DS:8606 is 0', *call('BROWSER', (5,), script=brow([3, 1], [0, 0], **{'1B55:0E7A': [0, 0]}), **fixed()))
named('BROWSER mode 4: the club is read from the calendar', *call('BROWSER', (4,), script=brow([1], [0]), **fixed()))
named('BROWSER: the page keys 7, 8, 9 and 10 move the page by 0x10, wrapping at the limits DS:0002 / DS:0003', *call('BROWSER', (0,), script=brow([3, 3, 3, 3, 3, 1], [7, 8, 9, 0xA, 7, 0]), **fixed()))
named('BROWSER: the cursor keys 5 and 6 let 232A:0EC4 write the cursor byte', *call('BROWSER', (0,), script=brow([3, 1], [5, 6], **{'232A:0EC4': [4, 9]}), **fixed()))
named('BROWSER mode 0: the key 0x20 asks for the club\'s record (0AB9:AD43); another mode asks 01EF:0F98', *call('BROWSER', (0,), script=brow([3, 1], [0x20, 0]), **fixed()))
named('BROWSER mode 1: the key 0x20 asks 01EF:0F98', *call('BROWSER', (1,), script=brow([3, 1], [0x20, 0xD]), **fixed()))


def boundary_cases():
    """Structured calls: each mode with each action, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for mode in range(0, 8):
        for act in ACTIONS:
            cases.append(call('BROWSER', (mode,), script=brow([3, 1], [act, 0], **{'232A:0098': [0], '0006:01D0': [1], '1B55:0E7A': [0, 0x100]}), **world(rng)))
            cases.append(call('BROWSER', (mode,), script=brow([3, 1], [act, 0], **{'232A:0098': [1], '0006:01D0': [0]}), **world(rng)))
    for _ in range(150):
        cases.append(random_case(rng, 'BROWSER'))
    for k in range(0x4F, 0xB2):                                                # where the cup test first refuses a club
        cases.append(call('BROWSER', (0,), script=brow([1], [0], **{'1B55:1B8E': [1] * (k - 0x50) + [0]}), **world(rng)))
    cases.append(call('BROWSER', (0,), script=brow([1], [0], **{'1B55:1B8E': [1] * 0x70}), **world(rng)))
    cases.append(call('BROWSER', (0,), **fixed()))                                  # no key, no action: the key 1 ends it
    for k in range(0x4E, 0x54):                                                     # the manager's club on one place: the page and cursor put the cursor at the place k (the cup test asks below 0x51)
        for mode in (5, 4, 1):
            w = world(rng, manager=1)
            for i in range(1, 0xB1):
                w['ds'][0xD7D5 + i] = 2
            w['ds'][0xD7D5 + k] = 3
            w['ds'][0xDCB9 + 1], w['ds'][0x8606] = 3, 0
            if mode == 4:
                w['cal'] = {off('cal') + 3 * 0xAE + 3 * (w['table'][off('table')] + 1) - 0xB0: 3}
            cases.append(call('BROWSER', (mode,), script=brow([3, 1], [0, 0], **{'1B55:0E7A': [0, 0x100], '1B55:1B8E': [1] * 0x80}), **w))
    for k in (1, 0x80, 0x90, 0xB0):                                                 # a club with the high bit chosen by the manager 2 (his club is DS:DCBB; the first manager's is DS:DCBA)
        for first in (200, 5):
            w = world(rng, manager=2)
            w['ds'][0xD7D5 + k], w['ds'][0xDCBA], w['table'][off('table') + 4], w['ds'][0xDCBB] = 200, first, 2, 200
            cases.append(call('BROWSER', (0,), script=brow([3], [2], **{'232A:0098': [0], '1B55:1B8E': [1] * 0x80}), **w))
    for g0 in (5, 0xF, 0x10, 0x15, 0x1F, 0x20, 0x25, 0x2F, 0x30, 0x35):             # the byte DS:00E2 of the game's week
        for act in (0xB, 0xC):
            for count in (1, 5):
                w = world(rng, manager=1)
                w['table'][off('table')] = g0
                cases.append(call('BROWSER', (2,), script=brow([3] * count + [1], [act] * (count + 1)), **w))
    for mode in range(0, 8):                                                        # the page keys at the first page: the limit is DS:0002 or DS:0003 by the mode
        for act in (7, 8, 0xA):
            w = world(rng, manager=1)
            w['ds'][0xD7D5 + 1], w['ds'][0xDCB9 + 1], w['ds'][2], w['ds'][3] = 3, 3, 0x31, 0x21
            for i in range(2, 0xB1):
                w['ds'][0xD7D5 + i] = 2
            cases.append(call('BROWSER', (mode,), script=brow([3, 1], [act, 0], **{'1B55:1B8E': [1] * 0x80}), **w))
    for club in (0, 99, 7):                                                          # the manager's club is on no place (or none): the page and the cursor keep their first values
        for mode in (0, 1, 5):
            w = world(rng, manager=1)
            w['ds'][0xDCB9 + 1] = club
            cases.append(call('BROWSER', (mode,), script=brow([3, 1], [0xC, 0], **{'1B55:1B8E': [1] * 0x80}), **w))
    for stray, value in ((0xD7D5, 0x54), (0xD7D5 + 0xB1, 99)):                      # a club on no place, equal to the byte before the list (the game record's segment, high byte) or after it
        w = world(rng, manager=1)
        for i in range(1, 0xB1):
            w['ds'][0xD7D5 + i] = 2
        w['ds'][stray], w['ds'][0xDCB9 + 1] = value, value
        cases.append(call('BROWSER', (0,), script=brow([3, 1], [0xC, 0], **{'1B55:1B8E': [1] * 0x80}), **w))
    for answer in (0, 1, 0x80, 0x100, 0x101):                                       # the low byte of an answer is tested
        for mode in (0, 1, 3, 5):
            w = world(rng, manager=1)
            places = {0xD7D5 + i: 2 for i in range(1, 0xB1)}
            places[0xD7D5 + 5] = 3
            cases.append(call('BROWSER', (mode,), script=brow([3, 1], [2, 0], **{'232A:0098': [answer], '0006:01D0': [answer], '1B55:0E7A': [answer, answer], '1B55:1B8E': [1] * 0x80}),
                              **{**w, 'ds': {**w['ds'], **places, 0x8606: 0, 0xDCBA: 3, 0xDCB9 + 1: 3}, 'table': {**w['table'], off('table') + 4: 1}}))
    for mode in (0, 1):                                                             # a page of 0 (the limits 0): the key 7 does not wrap
        w = world(rng, manager=1)
        w['ds'][2] = w['ds'][3] = 0
        cases.append(call('BROWSER', (mode,), script=brow([3, 3, 3, 1], [0xA, 7, 8, 0]), **w))
    for fill in (0xFF, 0x30, 1):                                                    # a cursor above 0xFF with the page: the high byte of the index is pushed
        w = world(rng, manager=1)
        cases.append(call('BROWSER', (5,), script=brow([3, 1], [5, 0], **{'232A:0EC4': [fill], '1B55:0E7A': [0x100, 0x200]}), **{**w, 'ds': {**w['ds'], 0x8606: 0}}))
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
    return {'task': 'T324', 'what': 'the calls to the stubs and the bytes written by the club browser 0006:07A1 (with 060F, 0540, 0685, 075D, 0645 and 0149) run as machine code from the listing bytes', 'cases': out}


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
    print(f'T324 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
