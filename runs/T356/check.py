#!/usr/bin/env python3
"""T356: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T356/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T356/check.py --record      write pairs-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't356_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'pairs-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 15), (2, 15), (3, 15)]       # (seed, calls of each routine)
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

DS_SEG = ORACLE.DS_SEG
PLAYERS_OFFSET = ORACLE.REGIONS['players'][2]


def pointers(rng):
    """The far pointers the loader reads from the data segment (all but the player records', which the harness sets): distinct values, the segment away from the player records'."""
    ds = {}
    for at in (0xD7B2, 0xD7B6, 0xDCD4, 0xDCCC, 0xDCD0, 0xD7A2, 0xD7A6, 0xD7AA, 0xD7AE):
        for k, v in enumerate((rng.randrange(256), rng.randrange(256), rng.randrange(256), 0x70 + rng.randrange(0x40))):
            ds[at + k] = v
    return ds


def stream(rng, count=7840):
    return [rng.randrange(256) for _ in range(count)]


def random_case(rng, name):
    ds = {**pointers(rng), 0xD790: rng.choice([0, 1, 0x20, 0x100, 0x65BA, 0xFFFF]) & 0xFF, 0xD791: rng.choice([0, 0, 1, 0x65])}
    return call(name, (rng.choice([0, 1, 1, 0x100, 0xFF]),), ax=rng.choice([0xBEEF, 0, 0x1234]), script={'R20': stream(rng, rng.choice([7840, 7840, 100, 0]))}, ds=ds)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), ds=None, **kw):
    named(claim, *call(name, args, ds={**pointers(random.Random(11)), **(ds or {})}, **kw))


R20 = list(range(1, 256)) * 31 + list(range(1, 100))      # 7840 values
nm('0730: the league file loader: 20 reads in the order R01 ... R19 (sizes 1, 2, 1, 2, 0x70, 0xB00, 0xB0, 0xB0, 0x3E9, 0x2B03, 0x3E9, N+1, 0x1EA4, 0xF51, 0xF51, 0xB0, 0xB0, 0x210, 0xB0), then 3920 pairs of one-byte reads: player k\'s byte +1 and byte +3 of its 8-byte record', '0730', (0,),
   script={'R20': R20}, ds={0xD790: 0x10, 0xD791: 0x00})
nm('0730: a non-zero mode first calls 1B55:05D8(bp)', '0730', (1,), script={'R20': R20}, ds={0xD790: 0x10})
nm('0730: the pool size N + 1 is allocated and read: N = 0x65BA', '0730', (0,), script={'R20': R20}, ds={0xD790: 0xBA, 0xD791: 0x65})
nm('0730: a file that ends early: the missing bytes are 0', '0730', (0,), script={'R20': R20[:50]})


def boundary_cases():
    """Structured calls: the modes, the sizes of the pool, the stream."""
    cases = []
    rng = random.Random(99)
    for mode in (0, 1, 0xFF, 0x100):
        for n in (0, 1, 0xFFFF):
            cases.append(call('0730', (mode,), script={'R20': stream(rng)}, ds={**pointers(rng), 0xD790: n & 0xFF, 0xD791: n >> 8}))
    for _ in range(10):
        cases.append(random_case(rng, '0730'))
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
        calls = want['calls']
        if len(calls) > 200:                       # a long run: the first 40 and the last 5 calls, the count and the digest of all of them
            calls = {'count': len(calls), 'first': calls[:40], 'last': calls[-5:], 'sha256': hashlib.sha256(json.dumps(calls).encode()).hexdigest()}
        diff = want['diff']
        if diff and sum(len(v) for v in diff.values() if isinstance(v, list)) > 200:   # many changed bytes: their count and digest
            diff = {k: {'count': len(v), 'sha256': hashlib.sha256(json.dumps(v).encode()).hexdigest()} for k, v in diff.items()}
        out.append({'claim': claim, 'routine': routine, 'args': [list(a) if isinstance(a, tuple) else a for a in args], 'value': want['value'], 'calls': calls, 'balanced': want['balanced'], 'changed': diff})
    return {'task': 'T356', 'what': 'the reads and the bytes written by the league file loader 1B55:0730 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T356 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
