#!/usr/bin/env python3
"""T306: the draw-list routines `06E8:0926`, `09AE` and `0A44`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T306/check.py --check       the listing (digests of the three routines and `Move`, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T306/check.py --record      write draws-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't306_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'draws-r0001.json'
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
LIST_AT = 0xD4FB                                     # the list of clubs: the byte i at `D4FB + i`
ANSWERS = [0, 0, 1, 2, 0x100, 0xFF, 0x80, 0x7F00]    # the low byte is tested, the high byte is stale


def screen_ds(rng):
    """The 176 places' clubs, the list's stale bytes."""
    ds = {0xD7D5 + i: rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 0xFF]) for i in range(1, 0xB1)}
    ds.update({LIST_AT + i: rng.randrange(256) for i in range(0, 0x50)})
    ds[0], ds[1] = rng.randrange(1, 256), rng.randrange(1, 256)          # the first bytes of the segment: a wrong index into it shows
    return ds


def random_case(rng, name):
    ds = screen_ds(rng)
    ax = rng.choice([0xBEEF, 0, 0x1234])
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    frame[6] = rng.choice([3, 3, 0, 1, 2, 0xFF])
    frame[8] = rng.choice([0x25, 0x33, 0x24, 0x26, 0x32, 0x34, 0, 0xFF, rng.randrange(256)])
    if name == '0926':
        return call(name, (), ds=ds, frame=frame, ax=ax, script={'1B8E': [rng.choice(ANSWERS) for _ in range(rng.choice([0, 5, 70, 176, 200]))]})
    if name == '09AE':
        frame.update(fword(-4, rng.choice([0, 1, 2, 2, 3, 0x40, 0x45, rng.randrange(0x46)])))
        return call(name, (), ds=ds, frame=frame, ax=ax, table={off('table') + 0xF + j: rng.randrange(256) for j in range(0x6)})
    week, w8 = rng.choice([0, 1, 5, 57, rng.randrange(58)]), rng.choice([0, 1, 2, 2, 3, 0x40, rng.randrange(0x46)])
    cal = {}
    for i in range(1, 0xB1):
        club = ds[0xD7D5 + i]
        at = off('cal') + club * 0xAE + 3 * week - 0xB1
        cal[at] = rng.choice([frame[6], frame[6], 0, 1, rng.randrange(256)])
        cal[at + 1] = rng.choice([0, 1, 5, rng.randrange(256)])
    return call(name, (w8, week), ds=ds, frame=frame, ax=ax, cal=cal, script={'1735': [rng.choice(ANSWERS) for _ in range(rng.choice([0, 3, 60, 176]))]},
                table={off('table') + 0xF + j: rng.randrange(256) for j in range(0x6)})


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def clubs(ids):
    return {0xD7D5 + i: c for i, c in enumerate(ids, start=1)}


named('0926: the word at f - 4 is 0x40; the byte at f + 6 = 3: the places 17 ... 80 go to the list positions 1 ... 64', *call('0926', (), ds=clubs(list(range(100, 200)) + [3] * 76), frame=fword(6, 3)))
named('0926: another mode: the clubs that 1B8E accepts (the low byte of its answer) are listed in order', *call('0926', (), ds=clubs([5, 6, 7, 8, 9]), frame=fword(6, 0), script={'1B8E': [1, 0, 0x100, 2, 0xFF]}))
named('0926: the listing stops when it holds the word at f - 4 = 0x40 clubs (the later places are not asked)', *call('0926', (), ds=clubs(list(range(1, 177))), frame=fword(6, 0), script={'1B8E': [1] * 176}))
named('09AE: 4B1C(the club, 1) for each of the word at f - 4 clubs of the list (2 for the kinds 0x25 and 0x33)', *call('09AE', (), ds={LIST_AT + 1: 7, LIST_AT + 2: 8, LIST_AT + 3: 9}, frame={**fword(-4, 3), 8: 0x25}))
named('09AE: with 2 clubs the first two go to the game record: at +0xF in the mode 3, at +0x11 in the others', *call('09AE', (), ds={LIST_AT + 1: 7, LIST_AT + 2: 8}, frame={**fword(-4, 2), 6: 3, 8: 0x25}))
named('09AE: the mode other than 3 writes +0x11', *call('09AE', (), ds={LIST_AT + 1: 7, LIST_AT + 2: 8}, frame={**fword(-4, 2), 6: 1, 8: 0x24}))
named('0A44: the word at f - 4 := the first argument; the clubs whose calendar entry of the week has an opponent (byte +1), its byte +0 equal to the byte at f + 6 and 1735 true are listed; then 09AE', *call(
    '0A44', (2, 4), ds=clubs([1, 2, 3]), frame=fword(6, 1), cal={off('cal') + 1 * 0xAE + 12 - 0xB1: 1, off('cal') + 1 * 0xAE + 12 - 0xB1 + 1: 9, off('cal') + 3 * 0xAE + 12 - 0xB1: 1, off('cal') + 3 * 0xAE + 12 - 0xB1 + 1: 9},
    script={'1735': [1, 1]}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(250)]
    for count in range(0, 6):
        for kind in (0x25, 0x33, 0x24, 0x32, 0x34, 0x26):
            for mode in (3, 1):
                cases.append(call('09AE', (), ds={LIST_AT + 1: 7, LIST_AT + 2: 8, LIST_AT + 3: 9}, frame={**fword(-4, count), 6: mode, 8: kind}))
    for stop in (0x3E, 0x3F, 0x40, 0x41):
        cases.append(call('0926', (), ds=clubs([1 + i % 7 for i in range(176)]), frame=fword(6, 0), script={'1B8E': [1] * stop + [0] * 176}))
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
    return {'task': 'T306', 'what': 'the calls to the stubs and the bytes written by the routines 06E8:0926, 09AE and 0A44 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T306 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
