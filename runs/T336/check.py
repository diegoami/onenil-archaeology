#!/usr/bin/env python3
"""T336: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T336/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T336/check.py --record      write squad-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't336_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'squad-r0001.json'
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

CLUBS = [1, 2, 3]
WORDS = [0x100, 0x101, 0x1FF, 0x203, 0x2AA]


def world(rng, m=None, nplayers=None):
    """A manager's squad set-up: the manager's club, the staff words of the game record, the club's list, the player records and the tables of positions."""
    m = rng.choice([1, 2, 3]) if m is None else m
    club = rng.choice(CLUBS)
    ds = {0xDCB9 + m: club, 0xD885 + club: rng.randrange(0, 4)}
    for i in range(0x93F7, 0x93F7 + 8):
        ds[i] = rng.randrange(256)
    for i in range(0x9404, 0x9404 + 0xE * 4 + 0x20):
        ds[i] = rng.randrange(0, 20)
    for i in range(0xA262 - 0x100, 0xA262 + 0x20):
        ds[i] = rng.choice([0, 5, 0xD, 0xE, 0xF, 0x10, 0x12, 0x14])
    for i in range(0xD84, 0xD84 + 0x20):
        ds[i] = rng.randrange(0, 14)
    table = {}
    base = off('table') + m * 0x28
    for i in range(1, 0x15):
        w = rng.choice([0, 0, 0, rng.randrange(1, 40), rng.choice(WORDS)])
        table[base + 0x2E + 2 * i], table[base + 0x2F + 2 * i] = w & 0xFF, w >> 8
    teams = {}
    tb = off('teams') + club * 0x3E - 0x3E
    nplayers = rng.randrange(0, 21) if nplayers is None else nplayers
    for i in range(1, 0x15):
        w = rng.choice([0, rng.randrange(1, 40), rng.choice(WORDS)]) if i > nplayers else rng.choice([rng.randrange(1, 40), rng.choice(WORDS)])
        teams[tb + 2 * i - 2], teams[tb + 2 * i - 1] = w & 0xFF, w >> 8
    teams[tb + 0x32] = nplayers
    teams[tb + 0x37] = rng.choice([0, 1, 2, 3, 0x7F, 0x80, 0x81, 0xFF, 0xFE])
    players = {off('players') + 8 * w + k: rng.choice([0, 0, 1, 0x11, 0x12, 0x13, rng.randrange(256)]) for w in list(range(0, 40)) + WORDS for k in range(8)}
    extra = {off('extra') + 0xF * w + k: rng.choice([0, 0, 1, 2, 2, rng.randrange(256)]) for w in list(range(0, 40)) + WORDS for k in range(0xF)}
    return dict(ds=ds, table=table, teams=teams, players=players, extra=extra), m


def script(rng):
    return {'1B55:5CA9': [rng.choice([1, 2, 5, 0x14, 0x15, 0, 0x100, 0x101]) for _ in range(40)]}


def random_case(rng, name):
    w, m = world(rng)
    return call(name, (m,), ax=rng.choice([0xBEEF, 0, 0x1234]), script=script(rng), **w)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, scripted, m=1, nplayers=4, **kw):
    w, _ = world(random.Random(5), m=m, nplayers=nplayers)
    named(claim, *call('68EB', (m,), script=scripted, **w))


nm('68EB: the manager\'s staff words go to the club\'s list at the index 5CA9 gives and are cleared; zeros go to the end', {'1B55:5CA9': [1, 3, 1, 4]})
nm('68EB: a club with no player', {}, nplayers=0)
nm('68EB: a club with 20 players', {}, nplayers=20)
nm('68EB: the second manager', {'1B55:5CA9': [1, 2, 0]}, m=2)


def boundary_cases():
    """Structured calls: each count of players, the managers, the answers of 5CA9."""
    cases = []
    rng = random.Random(99)
    for _ in range(250):
        cases.append(random_case(rng, '68EB'))
    # a list with one zero (or two) at every position:
    for z in range(1, 21):
        w, m = world(rng, m=1, nplayers=20)
        club = w['ds'][0xDCB9 + 1]
        tb = off('teams') + club * 0x3E - 0x3E
        for k in (z, (z % 20) + 1 if z % 3 == 0 else z):
            w['teams'][tb + 2 * k - 2] = w['teams'][tb + 2 * k - 1] = 0
        cases.append(call('68EB', (m,), script=script(rng), **w))
    for k in range(0, 21):                                                          # exactly k players listed, the staff words moved or not
        w, m = world(rng, m=2, nplayers=k)
        club = w['ds'][0xDCB9 + 2]
        tb = off('teams') + club * 0x3E - 0x3E
        for i in range(k + 1, 0x15):
            w['teams'][tb + 2 * i - 2] = w['teams'][tb + 2 * i - 1] = 0
        cases.append(call('68EB', (m,), script={'1B55:5CA9': [0] * 40}, **w))
        cases.append(call('68EB', (m,), script=script(rng), **w))
    for slot in (0, 1, 2, 0x13, 0x14, 0x15):                                                 # only one staff word, at the slot, with a high byte
        for answers in ([1, 5], [0], [0x100]):
            w, m = world(rng, m=1, nplayers=rng.randrange(0, 12))
            base = off('table') + 1 * 0x28
            for i in range(1, 0x15):
                w['table'][base + 0x2E + 2 * i] = w['table'][base + 0x2F + 2 * i] = 0
            w['table'][base + 0x2E + 2 * slot], w['table'][base + 0x2F + 2 * slot] = 9, 1
            cases.append(call('68EB', (m,), script={'1B55:5CA9': answers}, **w))
    for n in range(0, 21):
        for m in (1, 2, 3):
            w, _ = world(rng, m=m, nplayers=n)
            cases.append(call('68EB', (m,), script=script(rng), **w))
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
    return {'task': 'T336', 'what': 'the calls to the stubs and the bytes written by the manager\'s squad set-up 1B55:68EB run as machine code from the listing bytes', 'cases': out}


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
    print(f'T336 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
