#!/usr/bin/env python3
"""T288: the routine `0AB9:B0F5`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T288/check.py --check       the listing (digests of the routine, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T288/check.py --record      write step-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't288_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'step-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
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
CLUBS = [0, 1, 2, 3, 0x20, 0xFF]
ANSWERS = [0, 0, 1, 0x100, 0xFF, 0x7F00, 0x0001, 0x80]          # the low byte is tested, the high byte is stale
ENTRY0 = 0xCCEF


def entry_at(idx, k=0):
    """The data segment's address of the byte `k` of the 25-byte entry `idx`."""
    return (idx * 0x19 + ENTRY0 + k) & 0xFFFF


def squad_at(club, count):
    """The index in the teams region of the word `count` of the squad list of `club`."""
    return off('teams') + club * 0x3E + 2 * count - 0x40


def random_case(rng, name):
    side_a, side_b = rng.choice(CLUBS), rng.choice(CLUBS + [0x100])
    p = rng.choice([0, 1, 2, 7, 0x1111, 0xFFFF, rng.randrange(0x10000)])
    b = rng.random() < 0.5
    ds = {}
    put_word(ds, 0xD6E4, side_a)
    put_word(ds, 0xD6E6, side_b)
    base = [rng.choice([0, 1, 2, 3, 0xFF]), rng.choice([0, 1, 2, 3, 0xFF])]
    ds[0x0D56], ds[0x0D57] = base
    f4 = rng.choice([0, 1, 2, 3, 0xFFFF, rng.randrange(0x10000)])
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    frame.update(fword(4, f4))
    p8 = {(off('p8') + (p << 3 & 0xFFFF)) & 0xFFFF: (side_b & 0xFF) if b and side_b < 0x100 else rng.choice([0, 1, 5, rng.randrange(256)])}
    p8[(off('p8') + (p << 3 & 0xFFFF) + 6) & 0xFFFF] = rng.choice([0, 1, 2, 2, 3, 255])
    players = {(off('players') + (p * 15 & 0xFFFF) + 0xB) & 0xFFFF: rng.randrange(256)}
    side = int(p8[(off('p8') + (p << 3 & 0xFFFF)) & 0xFFFF] == side_b)
    other = 1 - side
    club = (side_a, side_b)[other]
    teams = {}
    words = [rng.choice([0, 1, 2, 3, 0x105, 0xFFFF]) for _ in range(12)]
    for c in range(1, 12):
        teams.update(put_words(squad_at(club, c), [words[c]]))
    entry = (base[side] + f4) & 0xFFFF
    pick = rng.choice([2, 3, 5, 10, 11, 1, 0, None])
    ds.update(put_words_ds(entry_at(entry, 0x14), [words[pick] if pick is not None and pick >= 1 else rng.choice([0, 1, 2, 3, 0x105, 0xFFFF])]))
    for c in range(0, 12):
        ds.update(put_words_ds(entry_at((base[other] + c) & 0xFFFF, 0xE), [rng.randrange(0x10000)]))
    script = {'0259': [rng.choice(ANSWERS)], '4F89': [rng.choice(ANSWERS) for _ in range(rng.choice([0, 1, 2, 5, 12]))]}
    return call(name, (p,), ds=ds, frame=frame, script=script, p8=p8, players=players, teams=teams)


def put_words(at, words):
    return {at + 2 * i + j: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


def put_words_ds(at, words):
    return {(at + 2 * i + j) & 0xFFFF: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def scene(p=5, side_b=2, mine=True, kind=2, byte_b=9, base=(1, 2), f4=0, pick=None, club_other=1, count_words=None, other_entries=None):
    """A call: the player `p` of the club `side_b` (when `mine`) or another, his byte +6 `kind` and +0xB `byte_b`; the entry of his side holds `pick` (the word +0x14), the other side's club has the squad `count_words` (the words 1 ... 11)."""
    side_a = 1
    ds = {}
    put_word(ds, 0xD6E4, side_a)
    put_word(ds, 0xD6E6, side_b)
    ds[0x0D56], ds[0x0D57] = base
    p8 = {off('p8') + (p << 3): side_b if mine else 0xEE, off('p8') + (p << 3) + 6: kind}
    players = {off('players') + p * 15 + 0xB: byte_b}
    side = 1 if mine else 0
    club = (side_a, side_b)[1 - side]
    teams = {}
    for c, w in enumerate(count_words or [], start=1):
        teams.update(put_words(squad_at(club, c), [w]))
    entry = base[side] + f4
    ds.update(put_words_ds(entry_at(entry, 0x14), [pick or 0]))
    return dict(ds=ds, frame=fword(4, f4), p8=p8, players=players, teams=teams)


WORDS = [0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x1B]          # the squad words 1 ... 11
named('B0F5: a byte +6 below 2: 00F8(7, the record + 0xB) and the redraw 10B9, nothing else', *call('B0F5', (5,), **scene(kind=1, count_words=WORDS)))
named('B0F5: no match for 0259 (answer 0): the position is 0 + 1 = 1: the selection is cleared (the word +0x14 := 0) and 00D5 is asked for', *call('B0F5', (5,), **scene(pick=0x13, count_words=WORDS), script={'0259': [0]}))
named('B0F5: 0259 true: the position of the selection in the other club\'s squad (counted down from 11) plus one: the word +0x14 is the next squad word, 4F89 is asked for the entry of the next place', *call('B0F5', (5,), **scene(pick=0x14, count_words=WORDS), script={'0259': [1], '4F89': [0]}))
named('B0F5: 4F89 true skips a place and asks again; at a count above 11 the position is 0: 00F8', *call('B0F5', (5,), **scene(pick=0x1A, count_words=WORDS), script={'0259': [1], '4F89': [1, 1, 1]}))
named('B0F5: the selection is not in the squad: the search ends at 1, the position is 2', *call('B0F5', (5,), **scene(pick=0x99, count_words=WORDS), script={'0259': [1]}))
named('B0F5: a player of the other side reads the other entry and the other club', *call('B0F5', (5,), **scene(mine=False, pick=0x15, count_words=WORDS), script={'0259': [1]}))
named('B0F5: the answers are tested by their low byte (0x100 is false, 0x1 is true)', *call('B0F5', (5,), **scene(pick=0x12, count_words=WORDS), script={'0259': [0x100], '4F89': [0x100]}))


def boundary_cases():
    """Structured calls, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng, 'B0F5') for _ in range(600)]
    for kind in (0, 1, 2, 3):
        for mine in (True, False):
            cases.append(call('B0F5', (5,), **scene(kind=kind, mine=mine, count_words=WORDS)))
    for k in range(0, 13):                                                # the selection is the word k of the squad: the position follows it
        for mine in (True, False):
            for skips in range(0, 4):
                pick = WORDS[k - 1] if 1 <= k <= 11 else 0x99
                cases.append(call('B0F5', (5,), **scene(mine=mine, pick=pick, count_words=WORDS), script={'0259': [1], '4F89': [1] * skips + [0]}))
    for skips in range(0, 13):                                            # 4F89 true again and again: the position wraps from 11 to 0
        for first in (0, 1):
            cases.append(call('B0F5', (5,), **scene(pick=0x13, count_words=WORDS), script={'0259': [first], '4F89': [1] * skips}))
    for f4 in (0, 1, 0xFFFF, 0x7FFF):
        cases.append(call('B0F5', (5,), **scene(f4=f4, pick=0x14, count_words=WORDS), script={'0259': [1]}))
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
    return {'task': 'T288', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:B0F5 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T288 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
