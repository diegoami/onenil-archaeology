#!/usr/bin/env python3
"""T325: the board's verdict and counter `01EF:29CE` and the expectation `1B55:26BD`: the listing they are run from, the table `26BD` reads, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T325/check.py --check       the listing (digests of the routines and of the stubbed `291E`, every instruction of `29CE` and `26BD`), the table `DS:0F9C ... 109B`, the rule against the machine
                                             code on the named calls, on seeded random states and on the boundary calls (the value, the calls to the stub, the data segment, the regions)
    python3 runs/T325/check.py --record      write board-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't325_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'board-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 120), (2, 120), (3, 120), (4, 120)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ('26BD',)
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
    return {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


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

TB, CB, TM = off('table'), off('cls'), off('teams')
EXPECT_LOW, EXPECT_HIGH = 0x101C - 128, 0x101C + 128
EXPECT_SHA = '1a27ecc50ac0c423db73efa4e9b58cdf23e7c7482cf35e306b23450d7088182f'


def expectations():
    """The 256 bytes of the table `26BD` reads (the signed index byte -128 ... 127 from DS:101C): the initial data."""
    return ORACLE.T256.data_bytes(EXPECT_LOW, EXPECT_HIGH)


def table_problems(raw=None, model=MODEL):
    raw = expectations() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != EXPECT_SHA:
        problems.append('the table at DS:0F9C ... 109B changed')
    if model.EXPECT != 0x101C:
        problems.append('the model reads the table elsewhere')
    return problems


def board_state(rng, week=None, switch=None, counter=None, entry_week=None, expect=None, held=None, skill=None, spread=None, floor=None, who=None, i=1):
    """The game record (the table), the held byte, the team records of the manager's club and the class records: `None` is drawn at random."""
    pick = lambda v, choices: rng.choice(choices) if v is None else v
    table = {TB + k: rng.randrange(256) for k in range(0, 0x120)}
    table[TB] = pick(week, [0, 1, 0x39, 0x3A, 0x3B, 7, rng.randrange(256)])
    table[TB + 0xF3] = pick(switch, [0, 1, 1, 1, 2])
    at = TB + 3 * i + 0x18
    table[at] = pick(expect, [0, 1, 5, 0x20, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    table[at + 1] = pick(counter, [0, 0x13, 0x14, 0x15, 0xFF, rng.randrange(256)])
    table[at + 2] = pick(entry_week, [table[TB], table[TB], rng.randrange(256)])
    club = pick(held, [0, 1, 2, 5, 40, 255, rng.randrange(256)])
    ds = {0xDCB9 + i: club}
    who_club = pick(who, [0, 1, 2, 7, 255])
    put_word(table, TB + 2 * i + 3, who_club)
    ds[0xDCB9 + who_club] = rng.choice([0, 1, 2, 3, 0xFF])
    teams = {TM + 0x3E * c - 0x3E + k: rng.randrange(256) for c in range(0, 256) for k in (0x36, 0x37)}
    for c in range(0, 256):
        teams[TM + 0x3E * c - 8] = pick(floor, [0, 3, 4, 5, rng.randrange(256)])
        if skill is not None:
            teams[TM + 0x3E * c - 0x3E + 0x36] = skill
        if spread is not None:
            teams[TM + 0x3E * c - 0x3E + 0x37] = spread
    cls = {CB + 4 * c + 2: rng.randrange(256) for c in range(0, 0x100)}
    return ds, table, teams, cls


def board_call(name, i, **kw):
    rng = random.Random(kw.pop('seed', 3))
    ds, table, teams, cls = board_state(rng, i=i, **kw)
    return call(name, (i,), ds=ds, table=table, teams=teams, cls=cls)


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    i = rng.choice([1, 1, 2, 3, 20])
    if name == '26BD':
        club = rng.choice([0, 1, 2, 5, 40, 255, rng.randrange(256)])
        ds, table, teams, cls = board_state(rng, i=i)
        for k in (0x36, 0x37):
            teams[TM + 0x3E * club - 0x3E + k] = rng.choice([0, 1, 0x11, 0x7F, 0x80, 0xFF, rng.randrange(256)])
        return call(name, (club,), ds=ds, table=table, teams=teams, cls=cls)
    ds, table, teams, cls = board_state(rng, i=i)
    return call(name, (i,), ds=ds, table=table, teams=teams, cls=cls)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


named('29CE: the switch byte (table + 0xF3) is 0: nothing', *board_call('29CE', 1, switch=0))
named('29CE: the manager holds no club (DS:DCB9 + i = 0): nothing', *board_call('29CE', 1, held=0))
named('29CE: the counter is below 0x14: it is incremented, nothing else', *board_call('29CE', 2, counter=5, switch=1, held=5))
named('29CE: the counter at 0x14 and the entry week equal to the week: the expectation 26BD(club) goes to the entry byte', *board_call('29CE', 1, counter=0x14, switch=1, held=5, week=7, entry_week=7))
named('29CE: another week than 0x3A: nothing', *board_call('29CE', 1, counter=0x14, switch=1, held=5, week=7, entry_week=8))
named('29CE: the week 0x3A, the entry above the club expectation + 5 and the floor above 3: the manager is dismissed (291E(i)) and the club record\'s class byte becomes (byte >> 1) + 1', *board_call('29CE', 1, counter=0x14, switch=1, held=5, week=0x3A, entry_week=7, expect=0xFF, skill=0x11, spread=4, floor=9))
named('29CE: the week 0x3A, the entry not above the expectation + 5: nothing', *board_call('29CE', 1, counter=0x14, switch=1, held=5, week=0x3A, entry_week=7, expect=0, skill=0x11, spread=4, floor=9))
named('29CE: the week 0x3A, the entry above, the floor 3 or less: nothing', *board_call('29CE', 1, counter=0x14, switch=1, held=5, week=0x3A, entry_week=7, expect=0xFF, skill=0x11, spread=4, floor=3))
named('26BD: the expectation 0x11 - skill + the table byte at DS:101C + the signed index', *board_call('26BD', 5, skill=0x03, spread=0x02))
named('26BD: a negative index byte reads the table below DS:101C', *board_call('26BD', 5, skill=0x03, spread=0xF0))


def boundary_cases():
    """Structured calls: the thresholds of the counter, the expectations and the floor; the signed index byte; the word arguments."""
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(400)]
    for counter in (0, 0x12, 0x13, 0x14, 0x15):
        for week in (0x39, 0x3A, 0x3B):
            for entry_week in (week, 7):
                cases.append(board_call('29CE', 1, counter=counter, week=week, entry_week=entry_week, switch=1, held=5, expect=0x20, skill=0x11, spread=4, floor=9, seed=week))
    for expect in range(0, 0x31):                                       # the entry byte against the expectation + 5 (the expectation 0x11 + the table byte at index 0)
        cases.append(board_call('29CE', 1, counter=0x14, week=0x3A, entry_week=7, switch=1, held=5, expect=expect, skill=0x11, spread=4, floor=9, seed=expect))
    for skill in (0, 0x11, 0x12, 0x80, 0xFF):                           # the word 0x11 - skill + the byte: negative values and the signed comparison
        for expect in (0, 5, 0x7F, 0x80, 0xFF):
            cases.append(board_call('29CE', 1, counter=0x14, week=0x3A, entry_week=7, switch=1, held=5, expect=expect, skill=skill, spread=4, floor=9, seed=skill))
    for floor in (0, 2, 3, 4, 5, 0xFF):
        cases.append(board_call('29CE', 1, counter=0x14, week=0x3A, entry_week=7, switch=1, held=5, expect=0xFF, skill=0x11, spread=4, floor=floor, seed=floor))
    for spread in range(0, 256, 3):                                     # `26BD`: every index byte, signed
        cases.append(board_call('26BD', 5, skill=spread // 2, spread=spread, seed=spread))
    for club in (0, 1, 255):
        ds, table, teams, cls = board_state(random.Random(club), i=1)
        cases.append(call('26BD', (club,), ds=ds, table=table, teams=teams, cls=cls))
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
    return {'task': 'T325', 'what': 'the values, the calls to the stub and the bytes written by the routines 01EF:29CE and 1B55:26BD run as machine code from the listing bytes', 'cases': out}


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
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T325 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
