#!/usr/bin/env python3
"""T364: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T364/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T364/check.py --record      write value-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't364_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'value-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 200), (2, 200), (3, 200)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
BYTE_VALUE = ('4E0C',)
LONG_VALUE = ('04C0',)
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
    return {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else got['ax'] & 0xFF if name in BYTE_VALUE else got['dx'] << 16 | got['ax'] if name in LONG_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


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
WORDS = [0, 1, 2, 0x7FFF, 0x8000, 0xFFFF, 0xFFFE, 5, 3]


def player_world(rng, word, **fixed):
    """The player `word`'s two records: the age (+1), the byte +3, the byte +5 of the 8-byte one; the form (+6) and the byte +8 of the 15-byte one."""
    players = {off('players') + 8 * word + k: rng.choice([0, 1, 5, 0x10, 0x11, 0x12, 0x13, 0x30, 0x80, 0xFF, rng.randrange(256)]) for k in range(8)}
    extra = {off('extra') + 0xF * word + k: rng.choice([0, 1, 5, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF, rng.randrange(256)]) for k in range(0xF)}
    for k, v in fixed.items():
        (players if k[0] == 'p' else extra)[off('players' if k[0] == 'p' else 'extra') + (8 if k[0] == 'p' else 0xF) * word + int(k[1:])] = v
    return players, extra


def random_case(rng, name):
    ax = rng.choice([0xBEEF, 0, 0x1234])
    if name == '04C0':
        return call(name, tuple(rng.choice(WORDS) for _ in range(4)), ax=ax)
    if name == '4E0C':
        word = rng.randrange(0, 12)
        players, _ = player_world(rng, word)
        return call(name, (word,), ax=ax, players=players)
    m = rng.choice([1, 2, 3])
    club = rng.choice([0, 1, 2, 5])
    week = rng.randrange(0, 6)
    ds = {0xDCB9 + m: club, 0xD74: rng.randrange(0, 40), 0xD75: rng.randrange(0, 40)}
    table = {off('table'): week}
    players, extra = {}, {}
    for k in range(0, 0x16):
        word = rng.choice([0, 0, 3, 4, 5, 6, 7, 8, 9])
        table[off('table') + m * 0x28 + 2 * k + 0x2E], table[off('table') + m * 0x28 + 2 * k + 0x2F] = word, 0
        if word:
            p, e = player_world(rng, word)
            players.update(p)
            extra.update(e)
    cal = {(off('cal') + club * 0xAE + 3 * w - 0xB0) & 0xFFFF: rng.choice([0, 1, 5]) for w in range(0, 6)}
    script = {'232A:076D': [rng.randrange(0, 0x30) for _ in range(rng.choice([0, 3, 60, 60]))]}
    return call(name, (m,), ax=ax, ds=ds, table=table, players=players, extra=extra, cal=cal, script=script)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


nm('04C0: the signed long maximum of (hi, lo) pairs: 5 against -65533', '04C0', (0, 5, 0xFFFF, 3))
nm('04C0: equal highs compare the low words unsigned', '04C0', (0, 0xFFFF, 0, 1))
nm('04C0: a negative high is below a positive one', '04C0', (0xFFFF, 0xFFFB, 0, 0))
nm('4E0C: a player under 18: the byte +5 less 1 less three times the years to 18, not below 0', '4E0C', (4,), players={off('players') + 32 + 1: 15, off('players') + 32 + 5: 20})
nm('4E0C: a player of 18 or more: the byte +5 less the low bit of the byte +3', '4E0C', (4,), players={off('players') + 32 + 1: 25, off('players') + 32 + 3: 7, off('players') + 32 + 5: 40})
nm('4E0C: a young player whose value would be negative gives 0', '4E0C', (4,), players={off('players') + 32 + 1: 5, off('players') + 32 + 5: 3})


def manager(m, club, week, words, **kw):
    table = {off('table'): week}
    players, extra = {}, {}
    for k, w in enumerate(words, start=1):
        table[off('table') + m * 0x28 + 2 * k + 0x2E], table[off('table') + m * 0x28 + 2 * k + 0x2F] = w, 0
        players.update({off('players') + 8 * w + 1: kw.get('age', 20)})
        extra.update({off('extra') + 0xF * w + 6: kw.get('form', 10), off('extra') + 0xF * w + 8: kw.get('c8', 1)})
    return dict(ds={0xDCB9 + m: club, 0xD74: 12, 0xD75: 9}, table=table, players=players, extra=extra, cal={(off('cal') + club * 0xAE + 3 * week - 0xB0) & 0xFFFF: kw.get('opp', 0)},
                script={'232A:076D': [3, 1] * 20})


nm('16B1: a manager without a club: nothing', '16B1', (1,), **{**manager(1, 2, 3, [3]), 'ds': {0xDCB9 + 1: 0}})
nm('16B1: no match this week (no opponent): each squad slot with a player: the form step and 14A5(player, 1 for 18 or over), no 154E', '16B1', (1,), **manager(1, 2, 3, [3, 4]))
nm('16B1: a match this week (an opponent): 14A5(player, 1) for the young, 154E and 12BE', '16B1', (1,), **manager(1, 2, 3, [3, 4], opp=5, age=15))
nm('16B1: a player whose 15-byte byte +8 is 0: the form falls by 1 (no draw)', '16B1', (1,), **manager(1, 2, 3, [3], c8=0))


def boundary_cases():
    """Structured calls: the thresholds of each routine."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(120)]
    for hi1 in (0, 1, 0xFFFF, 0x7FFF, 0x8000):
        for hi2 in (0, 1, 0xFFFF, 0x7FFF, 0x8000):
            for lo1, lo2 in ((0, 0), (1, 0), (0, 1), (0xFFFF, 0), (0, 0xFFFF), (0x8000, 0x7FFF)):
                cases.append(call('04C0', (hi1, lo1, hi2, lo2)))
    for age in range(0, 0x20):
        for five in (0, 1, 2, 3, 0x20, 0xFF):
            for three in (0, 1):
                cases.append(call('4E0C', (4,), players={off('players') + 33: age, off('players') + 35: three, off('players') + 37: five}))
    for form in (0, 1, 2, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF):
        for c8 in (0, 1):
            for age in (0x11, 0x12):
                for opp in (0, 1):
                    cases.append(call('16B1', (1,), **manager(1, 2, 3, [3], form=form, c8=c8, age=age, opp=opp)))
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
    return {'task': 'T364', 'what': 'the values, the calls to the stubs and the bytes written by the seasonal value 1B55:4E0C, the long maximum 24BC:04C0 and the squad step 1998:16B1 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T364 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
