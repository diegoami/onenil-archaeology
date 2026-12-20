#!/usr/bin/env python3
"""T332: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T332/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T332/check.py --record      write end-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't332_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'end-r0001.json'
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
    return {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else got['ax'] & 0xFF if name in BYTE_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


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

CLUBS = [1, 2, 3, 7]
WEEKS = [1, 5, 8, 0x25, 0x33, 0x3A]


def world(rng, club=None, week=None, flags=None):
    """A match's end: the two teams, the result and calendar bytes of the club and its opponent, the switches `DS:0D2A` (the tie is a knockout), `D074`, the goals `D0C4` and `D0C5`."""
    club = rng.choice(CLUBS) if club is None else club
    week = rng.choice(WEEKS) if week is None else week
    opponent = rng.choice([c for c in CLUBS if c != club] + [0])
    ds = {0xD6E4: club, 0xD6E5: 0, 0xD6E6: opponent or 1, 0xD6E7: 0}
    ds[0xD2A] = rng.choice([0, 1, 1, 2])
    ds[0xD074] = rng.choice([0, 0, 0, 1])
    ds[0xD0C4], ds[0xD0C5] = rng.randrange(0, 6), rng.randrange(0, 6)
    ds[0xD0B6] = rng.randrange(256)
    ds[0xD086], ds[0xD087] = rng.randrange(256), rng.randrange(256)
    teams = {}
    for c in CLUBS:
        for i in range(22):
            teams[off('teams') + c * 0x3E - 0x3E + i] = rng.randrange(256)
    cal = {}
    for c in (club, opponent or 1):
        for w in WEEKS:
            cal[(off('cal') + c * 0xAE + 3 * w - 0xAF) & 0xFFFF] = rng.choice([0x00, 0x10, 0x11, 0x41, 0x81, 0x01, 0x1F, 0xF1, rng.randrange(256)])
            cal[(off('cal') + c * 0xAE + 3 * w - 0xB0) & 0xFFFF] = rng.choice([club, opponent, 0, 5])
    cal[(off('cal') + club * 0xAE + 3 * week - 0xB0) & 0xFFFF] = opponent
    return dict(ds=ds, teams=teams, cal=cal, frame={**fword(4, week), **fword(6, club)}), club, week


def script(rng):
    n = rng.randrange(0, 5)
    return {'0AB9:D904': [rng.choice([0, 1, 1, 0x100, 0x101, 0x80]) for _ in range(3)], '0AB9:8434': [rng.choice([0, 1, 2, 3, 4, 0x103, 0x1FF, 0x100]) for _ in range(rng.choice([0, 2, 2, 4]))],
            '232A:099B': [rng.choice([1, 2, 3]) for _ in range(n)], '26C9:1986': [rng.choice([0x50, 0x20, 2, 0x50, 0, 7, 0x151, 0x1FF, 0x150, 0x120, 0x102]) for _ in range(n + 1)]}


def random_case(rng, name):
    w, club, week = world(rng)
    return call(name, (), ax=rng.choice([0xBEEF, 0, 0x1234]), script=script(rng), **w)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, scripted, **kw):
    w, club, week = world(random.Random(5), club=2, week=0x25)
    w['ds'].update({0xD2A: 1, 0xD074: 1, 0xD0C4: 1, 0xD0C5: 2, **kw.get('ds', {})})
    named(claim, *call('E008', (), script=scripted, **w))


nm('E008: a knockout tie (DS:0D2A set, D904 true twice) goes to the penalty shoot-out: the club wins it (D0C5 above D0C4): its own calendar entry gets the high nibble 8', {'0AB9:D904': [1, 1], '0AB9:8434': [1, 3]})
nm('E008: the club loses the shoot-out: its opponent\'s entry in the same week gets the high nibble 8', {'0AB9:D904': [1, 1], '0AB9:8434': [3, 1]})
nm('E008: a level shoot-out score also goes to the opponent', {'0AB9:D904': [1, 1], '0AB9:8434': [2, 2]})
nm('E008: the first D904 false: no shoot-out, no flag', {'0AB9:D904': [0], '0AB9:8434': [1, 3]})
nm('E008: the second D904 false (after 7E73, 7EBE): no shoot-out', {'0AB9:D904': [1, 0], '0AB9:8434': [1, 3]})
nm('E008: DS:0D2A zero: only the result is stored', {'0AB9:D904': [1, 1]}, ds={0xD2A: 0})
nm('E008: DS:D074 zero: the result screen\'s key loop: 0x50, 0x20 and 2 go on, any other action ends it', {'232A:099B': [3, 3, 3, 3], '26C9:1986': [0x50, 0x20, 2, 7]}, ds={0xD074: 0})


def boundary_cases():
    """Structured calls: each shoot-out score, each venue low nibble, the clubs and weeks, the keys."""
    cases = []
    rng = random.Random(99)
    for _ in range(300):
        cases.append(random_case(rng, 'E008'))
    for d0c4 in range(0, 4):
        for d0c5 in range(0, 4):
            for venue in (0x00, 0x11, 0x4F, 0x8F, 0xF0):
                w, club, week = world(rng)
                w['ds'].update({0xD2A: 1, 0xD0C4: 0, 0xD0C5: 0})
                w['cal'][(off('cal') + club * 0xAE + 3 * week - 0xAF) & 0xFFFF] = venue
                cases.append(call('E008', (), script={'0AB9:D904': [1, 1], '0AB9:8434': [d0c4, d0c5]}, **w))
    for key in (0, 1, 2, 0x20, 0x4F, 0x50, 0x51, 0xFF):
        w, club, week = world(rng)
        w['ds'].update({0xD074: 0, 0xD0C4: 1, 0xD0C5: 1})
        cases.append(call('E008', (), script={'232A:099B': [3, 3], '26C9:1986': [key, 0]}, **w))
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
    return {'task': 'T332', 'what': 'the calls to the stubs and the bytes written by the match end 0AB9:E008 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T332 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
