#!/usr/bin/env python3
"""T320: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T320/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T320/check.py --record      write newgame-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't320_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'newgame-r0001.json'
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

CLUBS = [1, 2, 3, 4, 5, 6]


def world(rng, count=None, managers=None):
    """A new game's state before the builder: the clubs of the 176 places, the two tables `3CDA` reads, the managers' clubs, the game record's count and the staff words of the clubs."""
    ds = {0xD7D5 + i: (i if rng.random() < 0.5 else rng.choice(CLUBS)) for i in range(1, 0xB1)}      # the clubs of the places: the place's own number, or few clubs
    if rng.random() < 0.4:
        ds[0xD7D5 + 1] = 200                                                # the first place's club is on no other place
    for c in CLUBS + [0, 0xFF, 200]:
        ds[0xD885 + c] = rng.randrange(0, 0x20)
    for i in range(0, 0x40):
        ds[0x93F7 + i] = rng.randrange(256)
    for i in range(0x11, 0x15):
        ds[0x2A1 + i] = rng.randrange(256)
    count = rng.choice([1, 2, 2, 3]) if count is None else count
    for m in range(1, 5):
        ds[0xDCB9 + m] = rng.choice([0, 1, 2, 0xFF])
    ds[0xDCBA], ds[0xDCBB] = rng.randrange(256), rng.randrange(256)
    table = {off('table') + 3: count, off('table') + 4: rng.randrange(256), off('table') + 2: rng.randrange(256)}
    table.update({off('table') + 0xA8 + k: rng.randrange(256) for k in range(0x4A)})            # the block and its copy: stale bytes
    teams = {off('teams') + c * 0x3E - 0x3E + k: rng.randrange(256) for c in CLUBS + [0xFF, 200] for k in (0x28, 0x29, 0x38, 0x39, 0x3A)}
    return dict(ds=ds, table=table, teams=teams)


def random_case(rng, name):
    ax = rng.choice([0xBEEF, 0, 0x1234])
    w = world(rng)
    brow = [rng.choice([1, 2, 3, 0xFF, 0x100 + 1, 0, 5]) for _ in range(4)]
    if name == 'ENTRY':
        return call(name, (), ax=ax, script=sc(brow, {'1B55:0CF2': [rng.choice([0, 0, 0, 1, 0x100, 0xFF, 2])]}), **w)
    return call(name, (), ax=ax, script=sc(brow), **w)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def fixed(count=1, managers=(1,), staff=0x1234):
    """A new game of `count` managers with the clubs `managers`; the staff word of the club c is `staff + c`."""
    ds = {0xD7D5 + i: 1 + (i - 1) % 3 for i in range(1, 0xB1)}
    for c in (1, 2, 3):
        ds[0xD885 + c] = c
    for m, c in enumerate(managers, start=1):
        ds[0xDCB9 + m] = c
    teams = {}
    for c in (1, 2, 3):
        for j in range(2):
            teams[off('teams') + c * 0x3E - 0x3E + 0x28 + j] = ((staff + c) >> (8 * j)) & 0xFF
    return dict(ds=ds, table={off('table') + 3: count}, teams=teams)


def sc(managers, extra=None):
    """The script: the club the browser gives each manager (0: none, the program halts) and the other answers."""
    return {'0006:07A1': list(managers), **(extra or {})}


named('ENTRY: a new game: the program starts the runtime (9 calls), asks the opening question 1B55:0CF2, and its answer 0 draws 232A:0085, runs the builder 3CDA (25FD, 3CB1, 2CD1) and the manager loop 0B57 (07A1(0) for each manager), then the weekly loop 1B52 and the halt',
      *call('ENTRY', (), script=sc((1, 2), {'1B55:0CF2': [0]}), **fixed(count=2)))
named('ENTRY: a saved game (the answer 1): the weekly loop 1B52 at once and the halt', *call('ENTRY', (), script=sc((1,), {'1B55:0CF2': [1]}), **fixed()))
named('ENTRY: only the low byte of the answer is tested (0x100 is a new game)', *call('ENTRY', (), script=sc((1,), {'1B55:0CF2': [0x100]}), **fixed()))
named('3CDA: the managers\' club bytes DCBA and DCBB are cleared, the game record\'s byte +4 is 1 and +2 is 7; the clubs of the places 17 ... 20 get the byte +0x38 from DS:02A1 + i, every club the byte +0x39; the block at game + 0xA8 is filled and copied to game + 0xCD', *call('3CDA', (), **{**fixed(), 'ds': {**fixed()['ds'], 0xDCBA: 5, 0xDCBB: 6}}))
named('0B57: one manager: 07A1(0), the club\'s staff word +0x28 goes to game + 3 + 2 m, 0AA0(that word), the club\'s byte +0x3A is 1, 27E1(m); then the manager is 1', *call('0B57', (), script=sc((2,)), **fixed(count=1)))
named('0B57: two managers: the loop goes on until the manager equals the count at game + 3', *call('0B57', (), script=sc((1, 3)), **fixed(count=2)))
named('0B57: a manager without a club (07A1 gave none): the runtime halts', *call('0B57', (), script=sc((1, 0)), **fixed(count=2)))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(120)]
    for count in range(1, 5):
        for stop in range(0, 5):
            clubs = [1 + m % 3 for m in range(count)]
            if stop < count:
                clubs[stop] = 0
            cases.append(call('0B57', (), script=sc(clubs), **fixed(count=count)))
    cases.append(call('ENTRY', (), script=sc((1,)), **fixed(count=1)))                 # no answer to the question: the stub's 0, a new game
    cases.append(call('0B57', (), **fixed(count=2)))                                    # no club from the browser: the program halts at the first manager
    cases.append(call('0B57', (), script=sc((1,)), **fixed(count=2)))                   # the second manager has none
    for answer in range(0, 258, 17):
        cases.append(call('ENTRY', (), script=sc((1,), {'1B55:0CF2': [answer]}), **fixed(count=1)))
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
    return {'task': 'T320', 'what': 'the calls to the stubs and the bytes written by the new game\'s entry 0000:0000, the builder 01EF:3CDA and the manager loop 0006:0B57 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T320 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
