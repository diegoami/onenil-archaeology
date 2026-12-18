#!/usr/bin/env python3
"""T276: the career routines `01EF:3622`, `3930`, `39F7`, `3A21`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T276/check.py --check       the listing (digests of the routines and of the runtime's two callees, every instruction of the four), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T276/check.py --record      write career-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't276_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'career-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 120), (2, 120), (3, 120), (4, 120)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
BYTE_VALUE = ('3A21',)                                # a byte result (the high byte of AX is stale)
DS_SEG = ORACLE.DS_SEG
MSG_SPECIAL, MSG_PROMPT = (DS_SEG, 0x2B28), (DS_SEG, 0x1468)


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


def call(name, args=(), ds=None, script=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), regions by name {index: byte}, `script` {stub: [answers]}."""
    spec = {'ds': dict(ds or {}), 'script': {k: list(v) for k, v in (script or {}).items()}}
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
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions}      # the harness writes the far pointers last (the entry byte at DS:D7D5 is the pointer's high byte)


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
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
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'])
    if got.get('error') == 'did not return':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    if 'error' in got:
        return got
    new = {'ds': bytes(got['ds']), 'regions': got['regions']}
    return {'value': got['ax'] & 0xFF if name in BYTE_VALUE else (got['ax'] if name == '3622' else None), 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    if value == 'loops':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}}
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

STALE = [0, 0, 1, 0x100, 0x5501, 0xFF00, 0x7F, 0x80, 0xFF, 0x1FF, 0x7F80]          # answers of a byte function: the high byte is stale (the routines test the low byte)
KEYS = [0x41, 0x4E, 0x59, 0x6E, 0x79, 0x1B, 0x0D, 0x60, 0x7B, 0x40, 0x5B, 0x20]


def window_ds(rng):
    """The data the routines read around: the 80 entry bytes at DS:D7D6 ..., the screen pointers."""
    ds = {0xD7D5 + i: rng.choice([0, 1, 2, 7, 0x20, 0x80, 0xFF]) for i in range(0, 0x52)}
    for at in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E):
        put_word(ds, at, rng.randrange(0x10000))
    for at in range(0xDD60, 0xDD69):                                      # the word `DD64` the window writes and its neighbours
        ds[at] = rng.randrange(256)
    return ds


def window_regions(rng):
    table = {off('table') + i: rng.randrange(256) for i in range(0, 0x150)}
    teams = {off('teams') + 0x3E * b - 0xE + j: rng.randrange(256) for b in range(0, 256) for j in range(2)}
    return table, teams


def random_case(rng, name):
    ds = window_ds(rng)
    table, teams = window_regions(rng)
    w = rng.choice([0, 1, 2, 7, 0x20, 0x40])
    if name == '3622':
        start = rng.choice([0, 1, 2, 0x4F, 0x50, 0x51, rng.randrange(1, 0x50)])
        script = {'0D01': [start], '6C6B': [rng.choice(STALE) if rng.random() < 0.4 else 0 for _ in range(rng.choice([1, 5, 90, 200]))]}
        return call(name, (w,), ds=ds, script=script, table=table)
    script = {'0EA2': [rng.choice(STALE)], '1EF4': [], '099B': [rng.choice(KEYS) for _ in range(rng.choice([0, 1, 2, 4]))]}
    if name == '3930':
        msg = rng.choice([MSG_SPECIAL, MSG_SPECIAL, MSG_PROMPT, (DS_SEG, 0x2B29), (DS_SEG + 1, 0x2B28), (0x5800, 0x10)])
        return call(name, (w, msg, rng.randrange(0x10000), rng.randrange(0x10000)), ds=ds, script=script, table=table, teams=teams)
    if name == '39F7':
        return call(name, (w, rng.randrange(0x10000)), ds=ds, script=script, table=table, teams=teams)
    return call(name, (w, rng.randrange(0x10000)), ds=ds, script=script, table=table, teams=teams)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


NAMED_TABLE = {off('table') + 2 * 3 + 3: 0x34, off('table') + 2 * 3 + 4: 0x12}
named('3622: the draw gives the first entry tried: the first entry the test 6C6B accepts is the result (the byte at DS:D7D5 + the entry)', *call('3622', (3,), ds={0xD7D5 + 7: 0x55, 0xD7D5 + 8: 0x66}, script={'0D01': [7], '6C6B': [0, 1]}, table=NAMED_TABLE))
named('3622: no entry is accepted: the loop wraps from 0x50 to 1 and ends at the entry it started from: 0', *call('3622', (3,), script={'0D01': [0x4F], '6C6B': [0] * 200}, table=NAMED_TABLE))
named('3622: a draw of 0 that finds nothing never returns (the loop wraps to 1 and never meets 0)', *call('3622', (3,), script={'0D01': [0], '6C6B': [0] * 200}, table=NAMED_TABLE))
named('3930: a message other than DS:2B28: the string copy 052F, 1EF4(table word, 0x19, 4), 0EE3(table byte, 0x19, w + 4) and the screen call 0A12, DD64 = 0xF', *call('3930', (2, MSG_PROMPT, 0x10, 0x20), ds={0xDD5C: 0x40, 0xDD5E: 0x50, 0xDD58: 0x60, 0xDD5A: 0x70}, table={off('table') + 2 * 2 + 3: 0x99, off('table') + 2 + 0x18: 0x07}))
named('3930: the message DS:2B28: 0EA2 + 0x80 goes to DD64 and the second window call 1EF4(team record word, 0x19, 0x13) follows', *call('3930', (2, MSG_SPECIAL, 0x10, 0x20), table={off('table') + 2 + 0x18: 0x03}, teams={off('teams') + 0x3E * 3 - 0xE: 0x34, off('teams') + 0x3E * 3 - 0xD: 0x12}, script={'0EA2': [0x105]}))
named('39F7: the window with DS:2B28 and 0x30, then 0D94(2) and 0795', *call('39F7', (2, 0x10)))
named('3A21: a lower-case y ends the loop with 1', *call('3A21', (2, 0x10), script={'099B': [0x79]}))
named('3A21: n gives 0', *call('3A21', (2, 0x10), script={'099B': [0x6E]}))
named('3A21: other keys are asked again (099B each time) until y or n', *call('3A21', (2, 0x10), script={'099B': [0x41, 0x1B, 0x4E]}))
named('3A21: no y or n ever: the loop never ends', *call('3A21', (2, 0x10), script={'099B': [0x41]}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(300)]
    for start in (0, 1, 2, 0x4E, 0x4F, 0x50, 0x51):                      # `3622`: the wrap and where the accepted entry lies
        for hit in range(0, 6):
            for w in (0, 5):
                cases.append(call('3622', (w,), ds={0xD7D5 + i: i + 1 for i in range(0, 0x52)}, script={'0D01': [start], '6C6B': [0] * hit + [0x100 + 1] + [0] * 100}))
    for key in range(0x40, 0x80):                                        # `3A21`: the upper-casing at its two ends
        cases.append(call('3A21', (1, 2), script={'099B': [key]}))
    for key in (0x59, 0x79, 0x4E, 0x6E, 0x5F, 0x60, 0x7A, 0x7B):
        cases.append(call('3A21', (1, 2), script={'099B': [0x41, key]}))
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
    return {'task': 'T276', 'what': 'the values, the calls to the stubs and the bytes written by the routines 01EF:3622, 3930, 39F7 and 3A21 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T276 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
