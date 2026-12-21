#!/usr/bin/env python3
"""T348: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T348/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T348/check.py --record      write store-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't348_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'store-r0001.json'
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

CLUBS = [1, 2, 3, 4]
ENTRY_BYTES = [0x00, 0x10, 0x11, 0x41, 0x81, 0x01, 0x80, 0x88, 0x8F, 0xF1]


def world(rng, club=None, opponent=None, week=None, kind=None):
    """A result to store: the list position's club, its calendar entry (kind, opponent, venue) and the opponent's, the goals `DS:D086`, `D087`, the caller's frame."""
    club = rng.choice(CLUBS) if club is None else club
    opponent = rng.choice([c for c in CLUBS if c != club] + [club, 0]) if opponent is None else opponent
    week = rng.choice([1, 5, 0x25, 0x33, 0x3A]) if week is None else week
    kind = rng.choice([0, 1, 3, 6, 6, 7]) if kind is None else kind
    index = rng.randrange(1, 9)
    ds = {0xD4FB + index: club, 0xD086: rng.randrange(8), 0xD087: rng.randrange(8)}
    cal = {}
    for c in {club, opponent}:
        base = (off('cal') + c * 0xAE + 3 * week - 0xB1) & 0xFFFF
        cal[base] = rng.choice([0, 1, 3, 6])
        cal[(base + 1) & 0xFFFF] = rng.choice(CLUBS + [0])
        cal[(base + 2) & 0xFFFF] = rng.choice(ENTRY_BYTES)
    base = (off('cal') + club * 0xAE + 3 * week - 0xB1) & 0xFFFF
    cal[base], cal[(base + 1) & 0xFFFF] = kind, opponent
    res = {(off('res') + c * 0x3A + week - 0x3B) & 0xFFFF: rng.randrange(256) for c in CLUBS + [0]}
    frame = {**fword(6, week), **fword(-2, index), -7: rng.choice([0, 0, 1, 0x80]), -6: rng.randrange(256), -5: rng.randrange(256)}
    return dict(ds=ds, cal=cal, res=res, frame=frame)


def script(rng):
    return {'1B55:1798': [rng.choice([0, 1, 0x100, 0x101, 0x80])]}


def random_case(rng, name):
    return call(name, (), ax=rng.choice([0xBEEF, 0, 0x1234]), script=script(rng), **world(rng))


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, scripted=None, venue=0x01, venue2=0x00, **kw):
    w = world(random.Random(5), club=2, opponent=3, week=5, **kw)
    for c, v in ((2, venue), (3, venue2)):
        w['cal'][(off('cal') + c * 0xAE + 3 * 5 - 0xAF) & 0xFFFF] = v
    named(claim, *call('E679', (), script=scripted or {}, **w))


nm('E679: a result is stored: both clubs\' results (232A:01C5) with the goals swapped for the opponent, both calendar entries marked played (high nibble 4), E532 and 1998:1126 and 1897 called', kind=1)
nm('E679: an entry that holds the tie-break flag (high nibble 8) is kept', venue=0x81, venue2=0x80, kind=1)
nm('E679: a league match (kind 0): 1B55:2301(club, week)', kind=0)
nm('E679: a kind 6 match asks 1B55:1798(week); a non-zero answer asks 1B55:24C3', {'1B55:1798': [1]}, kind=6)
nm('E679: a kind 6 match with the answer 0', {'1B55:1798': [0]}, kind=6)


def boundary_cases():
    """Structured calls: every venue pair, every kind, the flag byte."""
    cases = []
    rng = random.Random(99)
    for _ in range(300):
        cases.append(random_case(rng, 'E679'))
    for v1 in (0x00, 0x01, 0x41, 0x7F, 0x80, 0x81, 0x8F, 0x90, 0xF0):
        for v2 in (0x00, 0x01, 0x41, 0x7F, 0x80, 0x81, 0x8F, 0x90, 0xF0):
            w = world(rng, club=2, opponent=3, week=5, kind=1)
            for c, v in ((2, v1), (3, v2)):
                w['cal'][(off('cal') + c * 0xAE + 3 * 5 - 0xAF) & 0xFFFF] = v
            cases.append(call('E679', (), script=script(rng), **w))
    for kind in range(0, 9):
        for answer in (0, 1, 0x100):
            w = world(rng, kind=kind)
            cases.append(call('E679', (), script={'1B55:1798': [answer]}, **w))
    cases.append(call('E679', (), **world(rng, kind=6)))                                 # no answer scripted: 1798 answers 0
    for flag in (0, 1, 0x80):
        w = world(rng)
        w['frame'][-7] = flag
        cases.append(call('E679', (), script=script(rng), **w))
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
    return {'task': 'T348', 'what': 'the calls to the stubs and the bytes written by the result store 0AB9:E679 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T348 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
