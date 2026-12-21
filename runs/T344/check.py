#!/usr/bin/env python3
"""T344: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T344/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T344/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't344_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'screen-r0001.json'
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

LISTS = ORACLE.REGIONS['lists'][0]
KEYS = [1, 2, 2, 0xD, 0x72, 0x61, 0x12, 3, 0x20]
ACTIONS = [0x52, 0x43, 0x53, 0x55, 0x54, 0x4E, 0x46, 0x51, 0, 0x152, 0x43]


def world(rng, p=None):
    """The player screen's state: the player's two records, the switches, the tables the screen reads and the caller's frame (the selection lists)."""
    p = rng.randrange(0, 21) if p is None else p
    ds = {0xD18: rng.choice([0, 1]), 0x37E: rng.randrange(1, 6), 0xCD4: rng.randrange(0, 10), 0xDE8A: rng.randrange(256), 0x9A2A: rng.randrange(256), 0xDE88: rng.randrange(256)}
    for i in range(0xCCB, 0xCCB + 12):
        ds[i] = rng.randrange(256)
    for i in range(0xA2EA, 0xA2EA + 4):
        ds[i] = rng.randrange(256)
    players = {off('players') + 8 * p + k: rng.choice([0, 1, 5, 0x11, 0x12, 0x13, rng.randrange(256)]) for k in range(8)}
    extra = {off('extra') + 0xF * p + 0xD: rng.choice([0, 1, 2, 3, 4]), off('extra') + 0xF * p + 0xA: rng.randrange(256)}
    names = {off('names') + p: rng.randrange(256)}
    frame = {-9: rng.choice([1, 2]), **fword(-8, off('lists')), **fword(-6, LISTS), **fword(-4, off('lists') + 0x40), **fword(-2, LISTS)}
    return dict(ds=ds, players=players, extra=extra, names=names, frame=frame), p


def script(rng):
    n = rng.randrange(1, 6)
    menu = []
    for _ in range(n):
        menu += [rng.choice(KEYS), rng.randrange(0, 10)]
    return {'232A:0F8B': menu + [1, rng.randrange(0, 10)], '26C9:1986': [rng.choice(ACTIONS) for _ in range(n + 1)], '1B55:724A': [rng.choice([0, 7, 0x1234])]}


def random_case(rng, name):
    w, p = world(rng)
    return call(name, (p,), ax=rng.choice([0xBEEF, 0, 0x1234]), script=script(rng), **w)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, scripted, p=3, **kw):
    w, _ = world(random.Random(5), p=p)
    w['ds'].update(kw.pop('ds', {}))
    w['players'].update({off('players') + 8 * p + k: v for k, v in kw.pop('rec', {}).items()})
    w['extra'].update({off('extra') + 0xF * p + k: v for k, v in kw.pop('other', {}).items()})
    named(claim, *call('C4CD', (p,), script=scripted, **w))


nm('C4CD: a screen drawn and left at once: the menu answers the key 1', {'232A:0F8B': [1, 1]}, ds={0xD18: 0}, rec={1: 0x20, 7: 1})
nm('C4CD: the hotkey R (action 0x52) selects the item 1 and the choice runs it: ABD9(player, 1 when the key was r)', {'232A:0F8B': [0x72, 1, 1, 1], '26C9:1986': []}, ds={0xD18: 0}, rec={1: 0x20, 7: 1})
nm('C4CD: the hotkey C selects the item 2: AC52', {'232A:0F8B': [0x61, 0, 1, 1], '26C9:1986': [0x43]}, ds={0xD18: 0}, rec={1: 0x20, 7: 1})
nm('C4CD: the key 2 (Return) on the item 3: 1B55:66EE', {'232A:0F8B': [2, 3, 1, 1]}, ds={0xD18: 0}, rec={1: 0x20, 7: 1})
nm('C4CD: the item 5 asks B271(player, DS:037E)', {'232A:0F8B': [2, 5, 1, 1]}, ds={0xD18: 0}, rec={1: 0x20, 7: 1})
nm('C4CD: the item 7 asks A0A4 with the caller\'s list pointer and ends the screen', {'232A:0F8B': [2, 7, 2, 1]}, ds={0xD18: 0}, rec={1: 0x20, 7: 1}, other={0xD: 0})
nm('C4CD: the item 8 ends the screen', {'232A:0F8B': [2, 8, 2, 1]}, ds={0xD18: 0}, rec={1: 0x20, 7: 1})
nm('C4CD: the key 0xD toggles DS:9A2A', {'232A:0F8B': [0xD, 1, 1, 1]}, ds={0xD18: 0})
nm('C4CD: an item whose flag is cleared (a player under 0x12 cannot be item 2 ... 4) does nothing', {'232A:0F8B': [2, 2, 1, 1]}, rec={1: 5})


def boundary_cases():
    """Structured calls: each item with each flag situation, the hotkeys, the keys."""
    cases = []
    rng = random.Random(99)
    for _ in range(200):
        cases.append(random_case(rng, 'C4CD'))
    for item in range(0, 10):
        for d18 in (0, 1):
            for level in (5, 0x12, 0x13):
                for kind in (0, 2, 3):
                    for saved in (0, 1):
                        w, p = world(rng, p=3)
                        w['ds'].update({0xD18: d18})
                        w['players'].update({off('players') + 8 * 3 + 1: level, off('players') + 8 * 3 + 7: saved})
                        w['extra'].update({off('extra') + 0xF * 3 + 0xD: kind})
                        cases.append(call('C4CD', (p,), script={'232A:0F8B': [2, item, 1, 1], '26C9:1986': []}, **w))
    for key in (0, 1, 2, 3, 0xC, 0xD, 0xE, 0x72, 0x71, 0x73, 0xFF):
        for action in (0x52, 0x43, 0x53, 0x55, 0x54, 0x4E, 0x46, 0x47, 0x51, 0):
            for item in (0, 1, 2):
                w, p = world(rng, p=3)
                w['ds'].update({0xD18: 0})
                w['players'].update({off('players') + 8 * 3 + 1: 0x20, off('players') + 8 * 3 + 7: 1})
                cases.append(call('C4CD', (p,), script={'232A:0F8B': [key, item, 1, 1], '26C9:1986': [action, 0, 0]}, **w))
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
    return {'task': 'T344', 'what': 'the calls to the stubs and the bytes written by the player screen 0AB9:C4CD run as machine code from the listing bytes', 'cases': out}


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
    print(f'T344 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
