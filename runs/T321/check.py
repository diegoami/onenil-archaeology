#!/usr/bin/env python3
"""T321: the weekly job offers to human managers `01EF:3A66` (with its callees `3622`, `39F7`, `3A21`, `3930` of F271): the listing they are run from, the rule the finding states (`model.py`) and the routine's machine code.

    python3 runs/T321/check.py --check       the listing (digests of the routines and the callees, every instruction of 3A66), the rule against the machine code on the named calls, on seeded random states and on the
                                             boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T321/check.py --record      write jobs-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't321_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'jobs-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 120), (2, 120), (3, 120), (4, 120)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
BYTE_VALUE = ()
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
    return {'value': got['ax'] & 0xFF if name in BYTE_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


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
            cases += [random_case(rng) for _ in range(count)]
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
YN = [0x4E, 0x59, 0x6E, 0x79]
TB = off('table')                                  # DS:D7D2 holds this offset: byte 0 the limit, byte 3 the count, words at 2 i + 3, bytes at 0x18 + i
CB = off('cls')


def window_ds(rng):
    """The data the callees read around: the 80 entry bytes at DS:D7D6 ..., the screen pointers."""
    ds = {0xD7D5 + i: rng.choice([0, 1, 2, 7, 0x20, 0x80, 0xFF]) for i in range(0, 0x52)}
    for at in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E):
        put_word(ds, at, rng.randrange(0x10000))
    for at in range(0xDD60, 0xDD69):
        ds[at] = rng.randrange(256)
    return ds


def job_state(rng, n, limit, offers, clubs, held):
    """The job table with `n` managers: the limit (byte 0), the count, the offers (bytes 0x18 + i) and the clubs (words 2 i + 3: below 0x3E0), the held bytes DS:DCB9 + i, the class records, the team records."""
    ds = window_ds(rng)
    for i in range(1, n + 1):
        ds[0xDCB9 + i] = held[i - 1]
    table = {TB + k: rng.randrange(256) for k in range(0, 0x120)}
    table[TB], table[TB + 3] = limit, n
    for i in range(1, n + 1):
        table[TB + 0x18 + i] = offers[i - 1]
    for i in range(1, n + 1):
        put_word(table, TB + 2 * i + 3, clubs[i - 1])
    teams = {off('teams') + 0x3E * b - 0xE + j: rng.randrange(256) for b in range(0, 256) for j in range(2)}
    cls = {CB + 4 * c + 2: rng.randrange(256) for c in range(0, 0x3E1)}
    table[TB + 3] = n
    return ds, table, teams, cls


def answers(rng, count):
    return [rng.choice(STALE) if rng.random() < 0.5 else 0 for _ in range(count)]


def keys_for(rng, n, loop):
    keys = []
    for _ in range(n):
        keys += [rng.choice(KEYS) for _ in range(rng.choice([0, 1, 2]))] + [rng.choice(YN)]
    if loop and keys:
        keys = keys[:-1] + [0x41]
    return keys


def random_case(rng, name=None):
    n = rng.choice([0, 1, 2, 3, 4, 5, 6, 8])
    limit = rng.choice([0, 3, 6, 7, 0x20, 0x36, 0x37, 0x38, 0xFF])
    offers = [rng.choice([0, 0, 0, 5, 0x1F, 0xFF]) for _ in range(n)]
    clubs = [rng.choice([0, 1, 2, 7, 0x40, 0x3E0, rng.randrange(0x3E1)]) for _ in range(n)]
    held = [rng.choice([0, 1, 0xFF]) for _ in range(n)]
    ds, table, teams, cls = job_state(rng, n, limit, offers, clubs, held)
    script = {'0D1C': answers(rng, rng.choice([0, 3, 2 * n + 2, 40])), '0D01': [rng.choice([0, 1, 2, 0x4E, 0x4F, 0x50, 0x51, rng.randrange(1, 0x50)]) for _ in range(2 * n + 1)],
              '6C6B': [rng.choice(STALE) if rng.random() < 0.3 else 0 for _ in range(rng.choice([2, 40, 400]))], '0EA2': answers(rng, 4),
              '099B': keys_for(rng, n, rng.random() < 0.1)}
    return call('3A66', (), ds=ds, script=script, table=table, teams=teams, cls=cls)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def fixed(n, limit, offers, clubs, held, script, seed=7):
    ds, table, teams, cls = job_state(random.Random(seed), n, limit, offers, clubs, held)
    return call('3A66', (), ds=ds, script=script, table=table, teams=teams, cls=cls)


named('3A66: no managers (the count byte 0): nothing is called', *fixed(0, 0x10, [], [], [], {}))
named('3A66: an offer pending (the byte 0x18 + i): the question 3A21 is asked; yes: 38C0(i, club) and the byte is cleared', *fixed(2, 0x10, [5, 0], [3, 4], [1, 1], {'099B': [0x59], '0D1C': [0, 0]}))
named('3A66: an offer pending and the answer no: 38C0 is not called, the byte is cleared', *fixed(1, 0x10, [5], [3], [1], {'099B': [0x6E]}))
named('3A66: the limit 0x37 or more: no draw for a manager without an offer', *fixed(2, 0x37, [0, 0], [3, 4], [0, 0], {'0D1C': [1, 1]}))
named('3A66: the first draw 0D1C(5) comes up: 3622 picks the club offered, 39F7 announces it', *fixed(1, 0x10, [0], [3], [0], {'0D1C': [1], '0D01': [4], '6C6B': [1]}))
named('3A66: the held byte is set: no first draw; the limit 6 or less: no second draw either', *fixed(1, 6, [0], [3], [1], {'0D1C': [1]}))
named('3A66: the held byte is set and the limit above 6: the second draw 0D1C(0xB0 - class + 0x20) of the club\'s class', *fixed(1, 7, [0], [3], [1], {'0D1C': [1], '0D01': [4], '6C6B': [1]}))
named('3A66: the draws fail: nothing changes', *fixed(2, 0x20, [0, 0], [3, 4], [0, 1], {'0D1C': [0, 0, 0]}))
named('3A66: 3622 finds no club (6C6B refuses all): the byte stays 0 and 39F7 is not called', *fixed(1, 0x10, [0], [3], [0], {'0D1C': [1], '0D01': [0x4F], '6C6B': [0] * 200}))
named('3A66: the question never gets y or n: the routine never returns', *fixed(1, 0x10, [5], [3], [1], {'099B': [0x41]}))


def boundary_cases():
    """Structured calls: the two limits and the draws' thresholds, the count at a byte."""
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(500)]
    for limit in (0, 5, 6, 7, 0x36, 0x37, 0x38):
        for held in (0, 1):
            for first in (0, 1):
                cases.append(fixed(2, limit, [0, 0], [5, 9], [held, held], {'0D1C': [first, 1, 1, 1], '0D01': [3, 5], '6C6B': [0, 1, 1]}, seed=limit))
    for n in (13, 40, 255):
        cases.append(fixed(n, 0x37, [0] * n, [1] * n, [0] * n, {'0D1C': [1] * 5}, seed=n))      # every manager skipped by the limit
        cases.append(fixed(n, 0x10, [0] * n, [1] * n, [1] * n, {'0D1C': [0] * (n + 1)}, seed=n))   # no draw comes up
    for cls in (0, 0x40, 0xB0, 0xB1, 0xFF):                                  # the class byte through 0xB0 - class + 0x20 (a negative word wraps)
        for club in (0, 1):
            ds, table, teams, c = job_state(random.Random(5), 1, 0x10, [0], [club], [1])
            c[CB + 4 * club + 2] = cls
            cases.append(call('3A66', (), ds=ds, script={'0D1C': [0], '0D01': [1], '6C6B': [1]}, table=table, teams=teams, cls=c))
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
    return {'task': 'T321', 'what': 'the calls to the stubs and the bytes written by the routine 01EF:3A66 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T321 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
