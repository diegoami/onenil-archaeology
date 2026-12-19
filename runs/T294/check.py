#!/usr/bin/env python3
"""T294: the routines `06E8:0596`, `1B55:53C6` and `1B55:19CD`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T294/check.py --check       the listing (digests of the three routines and the runtime's long multiply, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T294/check.py --record      write finance-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't294_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'finance-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ('19CD',)                                # a word result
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
LEVELS = [0, 1, 2, 3, 5, 6, 7, 8, 0x7F, 0x80, 0xFF]
VALUES_AT = 0x2FE                                    # the byte table indexed by the (signed) level


def screen_ds(rng):
    """The bytes the routines read around the pointers: the level table (signed index), the long multiply's CPU flag."""
    ds = {0xA52A: rng.choice([0, 1, 2, 3])}
    if rng.random() < 0.7:
        for at in range(VALUES_AT - 128, VALUES_AT + 128):
            ds[at] = rng.choice([0, 1, 5, 20, 100, 200, 255, rng.randrange(256)])
    return ds


def random_case(rng, name):
    ds = screen_ds(rng)
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    ax = rng.choice([0xBEEF, 0, 0x1234])
    if name == '53C6':
        return call(name, (rng.choice([0, 1, 2, 7, 0x1111, 0xFFFF, rng.randrange(0x10000)]),), ds=ds, frame=frame, ax=ax)
    if name == '19CD':
        week, club = rng.choice([0, 1, 2, 9, 57, rng.randrange(58)]), rng.choice([0, 1, 5, 175, rng.randrange(176)])
        frame.update(fword(8, week))
        frame.update(fword(0xA, club))
        frame.update(fword(6, rng.choice([0, 1, 0x1234, 0xFFFF, rng.randrange(0x10000)])))
        v = rng.choice([0, 1, 2, 3, 7, 0xF, 0x10, 0x100, 0xFFFF, rng.randrange(16)])
        at = off('cal') + club * 0xAE + 3 * week - 0xB1 + 2
        return call(name, (v,), ds=ds, frame=frame, ax=ax, cal={at: rng.choice([v & 0xF, (v | 0xF0) & 0xFF, (v & 0xF) | 0xA0, 0, rng.randrange(256)])})
    m = rng.choice([0, 1, 2, 3, 7, 20, 100])
    mgr = rng.choice([0, 1, 2, 3])
    club = rng.choice([0, 1, 2, 5, 0xFF, rng.randrange(256)])
    ds[0xDCB9 + mgr] = club
    week = rng.choice([0, 6, 12, 18, 1, 5, 7, 36, 0xFC, 0xFF, 0xFE, rng.randrange(256)])
    rec = off('teams') + club * 0x3E - 0x3E
    stale = {off('fin') + m * 0x5E - 0x5E + 0xC + j: rng.randrange(256) for j in range(8)}      # the dword and the bytes each side of it
    return call(name, (m,), ds=ds, frame=frame, ax=ax, table={off('table'): week, off('table') + 4: mgr},
                teams={rec + 0x37: rng.choice(LEVELS), rec + 0x36: rng.choice([0, 1, 16, 17, 18, 31, 0xFF, rng.randrange(256)])}, fin=stale)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def finance(week=0, mgr=1, club=3, level=2, byte36=10, table_value=7, stale=0x11223344, m=2):
    rec = off('teams') + club * 0x3E - 0x3E
    return dict(ds={0xDCB9 + mgr: club, VALUES_AT + level: table_value}, table={off('table'): week, off('table') + 4: mgr}, teams={rec + 0x37: level, rec + 0x36: byte36},
                fin={off('fin') + m * 0x5E - 0x5E + 0xE + j: (stale >> (8 * j)) & 0xFF for j in range(4)})


named('0596: in a week that is not a multiple of 6 the dword at +0xE of the manager\'s record is cleared', *call('0596', (2,), **finance(week=7)))
named('0596: in a week that is a multiple of 6 the dword is (the byte DS:02FE[level of the manager\'s club] + 17 - the byte +0x36 of the club) x 1000', *call('0596', (2,), **finance(week=12)))
named('0596: the level byte is signed (0x80 reads DS:02FE - 128); week 0 is a multiple of 6', *call('0596', (2,), **finance(week=0, level=0x80, table_value=9)))
named('0596: the second term is a 16-bit product (a byte +0x36 above 17 wraps: 255 gives (17 - 255) x 1000 mod 65536)', *call('0596', (2,), **finance(week=6, byte36=255)))
named('53C6: bit 8 (the value 0x80) of the byte +0xA of the player\'s 15-byte record is set (00D5(8, ...)), then bit 4 (the value 0x08) is cleared (00F8(4, ...))', *call('53C6', (5,)))
named('19CD: the calendar byte +2 of the club\'s week, its low nibble equal to the argument: the week is returned', *call('19CD', (3,), frame={**fword(8, 5), **fword(0xA, 2), **fword(6, 99)}, cal={off('cal') + 2 * 0xAE + 15 - 0xB1 + 2: 0xA3}))
named('19CD: another nibble: the word at bp + 6 is returned', *call('19CD', (3,), frame={**fword(8, 5), **fword(0xA, 2), **fword(6, 99)}, cal={off('cal') + 2 * 0xAE + 15 - 0xB1 + 2: 0xA4}))
named('19CD: the argument is compared as a word (0x103 is not 3)', *call('19CD', (0x103,), frame={**fword(8, 5), **fword(0xA, 2), **fword(6, 99)}, cal={off('cal') + 2 * 0xAE + 15 - 0xB1 + 2: 0xA3}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(300)]
    for week in list(range(0, 14)) + [0xFA, 0xFB, 0xFC, 0xFF]:           # `0596`: the week against 6
        for level in (0, 1, 0x7F, 0x80, 0xFF):
            for b36 in (0, 16, 17, 18, 0xFF):
                for tv in (0, 1, 0xFF):
                    spec = finance(week=week, level=level, byte36=b36, table_value=tv, m=1)
                    spec['ds'][0xA52A] = week % 4                              # both paths of the long multiply
                    cases.append(call('0596', (1,), **spec))
    for v in range(0, 18):                                               # `19CD`: every nibble against every argument
        for nib in range(0, 16):
            cases.append(call('19CD', (v,), frame={**fword(8, 7), **fword(0xA, 3), **fword(6, 0x4242)}, cal={off('cal') + 3 * 0xAE + 21 - 0xB1 + 2: nib | 0x30}))
    for week, club in ((0, 0), (57, 175), (58, 176), (0xFFFF, 0xFFFF)):
        cases.append(call('19CD', (0,), frame={**fword(8, week), **fword(0xA, club), **fword(6, 5)}))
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
    return {'task': 'T294', 'what': 'the values, the calls to the stubs and the bytes written by the routines 06E8:0596, 1B55:53C6 and 1B55:19CD run as machine code from the listing bytes', 'cases': out}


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
    print(f'T294 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
