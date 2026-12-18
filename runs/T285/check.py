#!/usr/bin/env python3
"""T285: the routines `1B55:6835`, `67E6`, `01EF:291E` and `28E1`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T285/check.py --check       the listing (digests of the four routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T285/check.py --record      write trim-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't285_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'trim-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ('28E1',)
BYTE_VALUE = ()                                       # `28E1` returns a word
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


def call(name, args=(), ds=None, frame=None, ax=0xBEEF, **regions):
    """A call: `ds` {address: byte} (whole addresses), `frame` {k: byte} (the byte at bp + k of the caller's frame), regions by name {index: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'ax': ax}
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
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], None, st['frame'], st['ax'])
    if got.get('error') == 'did not return':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    if 'error' in got:
        return got
    new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'frame': got['frame']}
    return {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, {})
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
WORDS = [0, 0, 1, 2, 3, 5, 7, 15, 100, 255, 0x1111, 0x4444, 0xFFFF, 0x1112, 0x1FEF]       # the player numbers a list holds (0 is an empty slot; the large ones wrap the 16-bit products)
AGES = [0x10, 0x12, 0x13, 0x14, 0, 0xFF]
SIZES_AT = 0xA262


def screen_ds(rng):
    """The screen pointers, the names pointer's segment, the colour word's neighbours and the squad sizes."""
    ds = {}
    for at in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E, 0xDCCC):
        put_word(ds, at, rng.choice([rng.randrange(0x10000), 0, 0xFFFF, 0xFFF0, 0xF800]))
    put_word(ds, 0xDCCE, rng.choice([rng.randrange(0x9000), DS_SEG, 0x1234, 0x9000, 0x9001]))
    if rng.random() < 0.7:
        for at in range(SIZES_AT - 128, SIZES_AT + 128):
            ds[at] = rng.choice([0, 1, 14, 15, 16, 17, 18, 19, 20, rng.randrange(256)])
    return ds


def put_words(at, words):
    return {at + 2 * i + j: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


def list_words(rng):
    return [rng.choice(WORDS) if rng.random() < 0.8 else rng.randrange(0x1000) for _ in range(20)]


def player_bytes(rng, words):
    """The age (`+1` of the 8-byte record) of each word's player and the byte `+0xC` of its 15-byte record."""
    p8, players = {}, {}
    for w in words:
        p8[(off('p8') + (w << 3 & 0xFFFF) + 1) & 0xFFFF] = rng.choice(AGES)
        players[(off('players') + (w * 15 & 0xFFFF) + 0xC) & 0xFFFF] = rng.choice([0, 1, 255])
    return {'p8': p8, 'players': players}


def club_at(c):
    """The index in the teams region of the record of club `c` (1-based)."""
    return off('teams') + 0x3E * c - 0x3E


def random_case(rng, name):
    ds = screen_ds(rng)
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    ax = rng.choice([0xBEEF, 0, 0x1234, 0xFF00, 0x00FF])
    if name == '28E1':
        w = rng.choice([0, 1, 2, 0x3FFF, 0x4000, 0x8000, 0xFFFF, rng.randrange(0x10000)])
        return call(name, (w,), ds=ds, frame=frame, ax=ax, cols={(off('cols') + (w << 2 & 0xFFFF)) & 0xFFFF: rng.choice([0, 0, 1, 255, rng.randrange(256)])})
    if name == '67E6':
        c = rng.choice([0, 1, 2, 5, 0x40, 0xFF, 0x100])
        frame.update(fword(-2, c))
        seg = rng.choice([REGION_SEG['teams'], 0x1234, 0, DS_SEG])
        return call(name, ((seg, rng.randrange(0x10000)), rng.choice([1, 7, 20, rng.randrange(0x10000)])), ds=ds, frame=frame, ax=ax, teams={off('teams') + c * 0x3E - 0xC: rng.choice([0, 1, 2, 255, rng.randrange(256)])})
    if name == '6835':
        c = rng.choice([1, 1, 2, 3, 0x40, 0xFF, 0x100])
        frame.update(fword(-2, c))
        level = rng.choice([0, 1, 5, 6, 7, 8, 0x7F, 0x80, 0xFF])
        size = ds.get(SIZES_AT + level - (256 if level >= 128 else 0), base_ds()[(SIZES_AT + level - (256 if level >= 128 else 0)) & 0xFFFF])
        words = list_words(rng)
        key = rng.choice(['teams', 'table', 'players', 'p8', 'cols'])
        at = rng.randrange(0, ORACLE.REGIONS[key][1] - 0x28)
        regions = player_bytes(rng, words)
        regions[key] = {**regions.get(key, {}), **put_words(at, words)}
        regions.setdefault('teams', {}).update({club_at(c) + 0x37: level, club_at(c) + 0x32: rng.choice([max(size - 1, 0), size, min(size + 1, 255), 0, 255, rng.randrange(256)])}) if key != 'teams' else None
        if key == 'teams':
            regions['teams'].update({club_at(c) + 0x37: level, club_at(c) + 0x32: rng.choice([max(size - 1, 0), size, min(size + 1, 255), 0, 255, rng.randrange(256)])})
        return call(name, ((REGION_SEG[key], at),), ds=ds, frame=frame, ax=ax, **regions)
    m = rng.choice([0, 1, 2, 3, 0x40, 0xA3, 0xA4, rng.randrange(0x200)])
    club = rng.choice([0, 1, 2, 3, 0x20, 255, rng.randrange(256)])
    key = rng.choice([0, 1, 2, 0x105, 0x3FFF, 0xFFFF, rng.randrange(0x10000)])
    ds[0xDCB9 + m] = club
    return call(name, (m,), ds=ds, frame=frame, ax=ax, table=put_words(off('table') + 2 * m + 3, [key]), cols={(off('cols') + (key << 2 & 0xFFFF)) & 0xFFFF: rng.choice([0, 0, 1, 255])},
                teams={club_at(club) + 0x3E - 4: rng.choice([0, 1, 7, 255])})


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def squad(c, level, count):
    return {'teams': {club_at(c) + 0x37: level, club_at(c) + 0x32: count}}


def merged(*parts):
    out = {}
    for part in parts:
        for key, v in part.items():
            out.setdefault(key, {}).update(v)
    return out


def listed(words, ages=None, extra=None):
    """The 8-byte record age and the 15-byte record byte `+0xC` of each word: `ages` {w: age}, `extra` {w: byte}."""
    out = {'p8': {}, 'players': {}}
    for w in words:
        out['p8'][(off('p8') + (w << 3 & 0xFFFF) + 1) & 0xFFFF] = (ages or {}).get(w, 0x14)
        out['players'][(off('players') + (w * 15 & 0xFFFF) + 0xC) & 0xFFFF] = (extra or {}).get(w, 1)
    return out


LIST_AT = off('teams') + 0x3E * 100
named('28E1: a record whose first byte is 0 gives 7', *call('28E1', (5,), cols={off('cols') + 20: 0}))
named('28E1: any other first byte gives the answer of 0EA2 (0 here)', *call('28E1', (5,), cols={off('cols') + 20: 9}))
named('67E6: 67BD(the list pointer, i) and the byte at the record of the club at bp - 2, offset -0xC (the club\'s squad count), is decreased', *call('67E6', ((REGION_SEG['teams'], 0x300), 4), frame=fword(-2, 3), teams={off('teams') + 3 * 0x3E - 0xC: 9}))
named('67E6: the byte wraps from 0 to 255', *call('67E6', ((REGION_SEG['teams'], 0x300), 4), frame=fword(-2, 3)))
named('6835: with the squad at the level\'s size (DS:A262[level]) the players aged under 19 are released, the others only when their byte +0xC is 0; the count falls with each release', *call(
    '6835', ((REGION_SEG['teams'], LIST_AT),), frame=fword(-2, 2), **merged({'teams': put_words(LIST_AT, [5, 0, 6, 7, 8])}, squad(2, 0, 19), listed([5, 6, 7, 8], {5: 0x12, 6: 0x13, 7: 0x13, 8: 0x20}, {5: 1, 6: 0, 7: 1, 8: 0}))))
named('6835: when the level\'s size is above the squad count nothing is released', *call('6835', ((REGION_SEG['teams'], LIST_AT),), frame=fword(-2, 2), **merged({'teams': put_words(LIST_AT, [5])}, squad(2, 0, 18), listed([5], {5: 0x12}))))
named('6835: the count is read again after each release: the releases stop when it falls below the size', *call(
    '6835', ((REGION_SEG['teams'], LIST_AT),), frame=fword(-2, 2), **merged({'teams': put_words(LIST_AT, [5, 6, 7])}, squad(2, 0, 19), listed([5, 6, 7], {5: 0x12, 6: 0x12, 7: 0x12}))))
named('291E: the stored screens 5212 and 4EDA, the buffer to the screen, a key; the manager\'s name line (the colour of 28E1, the name, row 1, column 1); the club\'s byte -4 is cleared, 368A(m), DS:DCB9 + m := 0, 23B9(the club)',
      *call('291E', (2,), ds={0xDCB9 + 2: 5, 0xDCCC: 0x40, 0xDCCD: 0x01, 0xDCCE: 0x34, 0xDCCF: 0x12}, table=put_words(off('table') + 2 * 2 + 3, [0x21]), cols={off('cols') + 4 * 0x21: 0}, teams={club_at(5) + 0x3E - 4: 9}))
named('291E: a manager without a club (DS:DCB9 + m = 0) clears the byte before the first record', *call('291E', (1,), teams={off('teams') - 4: 7}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(300)]
    for level in (0, 1, 6, 7, 0x7F, 0x80, 0xFF):                         # `6835`: the size against the count, one each side
        for count in (17, 18, 19, 20, 0, 255):
            for age in (0x12, 0x13):
                for extra in (0, 1):
                    words = [5, 0, 6, 0x1112, 7]
                    cases.append(call('6835', ((REGION_SEG['teams'], LIST_AT),), frame=fword(-2, 2), **merged({'teams': put_words(LIST_AT, words)}, squad(2, level, count), listed(words, {5: age, 6: age, 0x1112: age, 7: 0x12}, {5: extra, 6: extra, 0x1112: extra, 7: 1}))))
    for place in range(1, 22):                                            # the place of the one listed player: the twentieth is read, a twenty-first is not
        words = [0] * 21
        words[place - 1] = 9
        cases.append(call('6835', ((REGION_SEG['teams'], LIST_AT),), frame=fword(-2, 2), **merged({'teams': put_words(LIST_AT, words)}, squad(2, 0, 25), listed([9], {9: 0x10}))))
    for count in range(0, 25):                                            # a full list of releasable players: the count falls until it is below the size
        words = list(range(1, 21))
        cases.append(call('6835', ((REGION_SEG['teams'], LIST_AT),), frame=fword(-2, 2), **merged({'teams': put_words(LIST_AT, words)}, squad(2, 1, count), listed(words, {}, {w: 0 for w in words}))))
    for w in (0, 1, 0x3FFF, 0x4000, 0x8000, 0xFFFF):
        for b in (0, 1, 255):
            cases.append(call('28E1', (w,), cols={(off('cols') + (w << 2 & 0xFFFF)) & 0xFFFF: b}))
    for m in (0, 1, 2, 0x9F, 0xA3, 0xA4, 0xA7, 0xFF):                     # `291E`: a manager whose byte lies under the screen pointers
        for club in (0, 1, 255):
            cases.append(call('291E', (m,), ds={0xDCB9 + m: club}, teams={club_at(club) + 0x3E - 4: 5}))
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
    return {'task': 'T285', 'what': 'the calls to the stubs and the bytes written by the routines 1B55:6835, 67E6, 01EF:291E and 28E1 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T285 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
